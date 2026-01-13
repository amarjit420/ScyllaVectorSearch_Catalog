import json
import os
import uuid
from pathlib import Path

import boto3
import numpy as np
from PIL import Image
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from vectorsrch.db import get_session

KEYSPACE = "demo_ecomm"
TABLE = "products"
MODEL_NAME = "sentence-transformers/clip-ViT-B-32"

def main():
    load_dotenv(dotenv_path=".env")

    bucket = os.environ["S3_BUCKET"]
    region = os.environ.get("AWS_REGION", "eu-west-2")

    manifest_path = Path("data/unsplash_manifest.json")
    if not manifest_path.exists():
        raise SystemExit("Missing data/unsplash_manifest.json. Run: python -m scripts.fetch_unsplash")

    items = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not items:
        raise SystemExit("Manifest is empty.")

    s3 = boto3.client("s3", region_name=region)
    session = get_session()

    model = SentenceTransformer(MODEL_NAME)

    # Ground-truth embedding dimension from an actual encode call
    probe = model.encode(["dim probe"], normalize_embeddings=False)
    dim = int(probe.shape[1])
    if dim != 512:
        print(f"WARNING: model dim is {dim}, but schema was created for 512. Fix schema before inserting.")

    # Prepared statement: ? placeholders are correct here
    insert_cql = f"""
    INSERT INTO {KEYSPACE}.{TABLE} (
      product_id, title, description, price,
      image_s3_key, image_url, source, source_id, attribution,
      embedding
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    prepared = session.prepare(insert_cql)

    uploaded = 0
    inserted = 0

    # Make demo price stable-ish per run
    rng = np.random.default_rng(seed=42)

    for it in items:
        local_path = Path(it["local_path"])
        if not local_path.exists():
            print(f"Skipping missing file: {local_path}")
            continue

        unsplash_id = it["unsplash_id"]
        s3_key = f"products/{unsplash_id}.jpg"

        # Upload to S3
        s3.upload_file(str(local_path), bucket, s3_key)
        uploaded += 1

        # Presigned URL for demo display (1 hour)
        presigned = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": s3_key},
            ExpiresIn=3600,
        )

        title = (it.get("alt_description") or it.get("description") or it.get("query_term") or "product").strip()
        description = f"Unsplash product-like photo. Query term: {it.get('query_term')}"
        price = float(rng.integers(10, 200))

        # Image embedding (normalised for cosine similarity)
        img = Image.open(local_path).convert("RGB")
        emb = model.encode(img, normalize_embeddings=True)
        emb_list = [float(x) for x in emb.tolist()]

        product_id = uuid.uuid4()

        session.execute(
            prepared,
            (
                product_id,
                title,
                description,
                price,
                s3_key,
                presigned,
                "unsplash",
                unsplash_id,
                it.get("attribution"),
                emb_list,
            ),
        )

        inserted += 1
        print(f"Inserted {unsplash_id} -> product_id={product_id}")

    print(f"\nDone. Uploaded={uploaded}, Inserted={inserted}, Bucket={bucket}")

if __name__ == "__main__":
    main()
