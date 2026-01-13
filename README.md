# VectorSearch-v1 — E-commerce Visual Search (ScyllaDB Vector + S3)

A small, repeatable demo showing **text → vector embeddings** and **ANN vector search** in **ScyllaDB (Cloud)**, returning product images stored in **Amazon S3**.

- Query: “black hoodie”
- App embeds the text using **CLIP ViT-B/32** (512-dim)
- ScyllaDB returns the nearest product vectors (cosine similarity)
- Streamlit renders the results with **S3 presigned URLs**

---

## What this demo contains

- **ScyllaDB (CQL) vector table + vector index** (schema is committed)
- **Ingestion pipeline**:
  - reads local images from `data/images/*.jpg`
  - uploads to S3 under `products/<id>.jpg`
  - creates CLIP embeddings
  - inserts products into Scylla
- **Streamlit UI** to search and view results

---

## Project structure

- `app/streamlit_app.py` — Streamlit UI
- `vectorsrch/` — core Python package (DB connection, etc.)
- `schema/schema.cql` — schema (keyspace/table/index)
- `scripts/`
  - `reset_db.py` — (Option A) drop/recreate schema
  - `ingest.py` — upload + embed + insert
  - `fetch_images_unsplash.py` — optional: download images from Unsplash into `data/images/`
  - `cli_search.py` — CLI search (prints matches + presigned URLs)
  - `connect_check.py` — optional connectivity check
  - `vector_smoke_test.py` — minimal vector query sanity check
- `assets/scylladb_logo.png` — logo used in the UI

---

## Prerequisites

Installed on the machine running the demo:

- Python 3.11+ (works on macOS with a venv)
- Access to a ScyllaDB Cloud cluster (CQL)
- AWS credentials with access to an S3 bucket

This repo uses a virtual environment in `.venv/`.

---

## Configuration

Copy the example env file and fill it in:

```bash
cp .env.example .env
