import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from vectorsrch.db import get_session

KEYSPACE = "demo_ecomm"
TABLE = "products"
MODEL_NAME = "sentence-transformers/clip-ViT-B-32"

def main():
    load_dotenv(dotenv_path=".env")

    session = get_session()
    model = SentenceTransformer(MODEL_NAME)

    query_text = os.environ.get("DEMO_QUERY", "white sneakers")
    k = int(os.environ.get("DEMO_TOPK", "5"))

    qvec = model.encode([query_text], normalize_embeddings=True)[0]
    qlist = [float(x) for x in qvec.tolist()]

    cql = f"""
    SELECT product_id, title, price, image_s3_key, image_url, source_id
    FROM {KEYSPACE}.{TABLE}
    ORDER BY embedding ANN OF %s
    LIMIT {k}
    """

    rows = session.execute(cql, (qlist,))

    print(f"Query: {query_text}")
    print("-" * 60)
    for i, r in enumerate(rows, 1):
        print(f"{i}. title={r.title!r} price=£{r.price:.2f} s3_key={r.image_s3_key} unsplash_id={r.source_id}")
        print(f"   url={r.image_url}")
    print("-" * 60)

if __name__ == "__main__":
    main()
