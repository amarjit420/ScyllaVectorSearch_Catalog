from sentence_transformers import SentenceTransformer
from pathlib import Path

MODEL_NAME = "sentence-transformers/clip-ViT-B-32"
KEYSPACE = "demo_ecomm"
DC = "AWS_EU_WEST_2"
REPLICATION = 3

TEMPLATE = """\
CREATE KEYSPACE IF NOT EXISTS {keyspace}
WITH replication = {{'class':'NetworkTopologyStrategy','{dc}':{rf}}}
AND tablets = {{'enabled': true}};

CREATE TABLE IF NOT EXISTS {keyspace}.products (
  product_id uuid PRIMARY KEY,
  title text,
  description text,
  price double,
  image_s3_key text,
  image_url text,
  source text,
  source_id text,
  attribution text,
  embedding vector<float, {dim}>
);

CREATE CUSTOM INDEX IF NOT EXISTS products_embedding_idx
ON {keyspace}.products(embedding)
USING 'vector_index'
WITH OPTIONS = {{'similarity_function':'COSINE'}};
"""

def main():
    model = SentenceTransformer(MODEL_NAME)
    # Don't trust "get_sentence_embedding_dimension" for CLIP; derive from actual output
    vec = model.encode(["dimension probe"], normalize_embeddings=False)
    dim = int(vec.shape[1])

    cql = TEMPLATE.format(keyspace=KEYSPACE, dc=DC, rf=REPLICATION, dim=dim)
    Path("schema.cql").write_text(cql, encoding="utf-8")
    print(f"Wrote schema.cql with embedding dim={dim} using model={MODEL_NAME}")

if __name__ == "__main__":
    main()
