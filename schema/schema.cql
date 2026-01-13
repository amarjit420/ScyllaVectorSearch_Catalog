CREATE KEYSPACE IF NOT EXISTS demo_ecomm
WITH replication = {'class':'NetworkTopologyStrategy','AWS_EU_WEST_2':3}
AND tablets = {'enabled': true};

CREATE TABLE IF NOT EXISTS demo_ecomm.products (
  product_id uuid PRIMARY KEY,
  title text,
  description text,
  price double,
  image_s3_key text,
  image_url text,
  source text,
  source_id text,
  attribution text,
  embedding vector<float, 512>
);

CREATE CUSTOM INDEX IF NOT EXISTS products_embedding_idx
ON demo_ecomm.products(embedding)
USING 'vector_index'
WITH OPTIONS = {'similarity_function':'COSINE'};
