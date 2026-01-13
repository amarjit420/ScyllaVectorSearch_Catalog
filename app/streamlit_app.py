import os
import time
import boto3
import streamlit as st
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from vectorsrch.db import get_session

KEYSPACE = "demo_ecomm"
TABLE = "products"
MODEL_NAME = "sentence-transformers/clip-ViT-B-32"
LOGO_PATH = "assets/scylladb_logo.png"


def apply_theme():
    st.markdown(
        """
        <style>
          /* Background */
          .stApp {
            background: radial-gradient(1200px 600px at 20% 10%, #1b2a6b 0%, rgba(27,42,107,0) 60%),
                        radial-gradient(900px 500px at 80% 20%, #0b7aa5 0%, rgba(11,122,165,0) 55%),
                        linear-gradient(180deg, #050a1a 0%, #08122b 50%, #050a1a 100%);
          }

          /* Main content container */
          .block-container {
            background: rgba(0,0,0,0.22);
            border: 1px solid rgba(255,255,255,0.10);
            border-radius: 16px;
            padding: 2rem 2rem 2.5rem 2rem;
            box-shadow: 0 10px 30px rgba(0,0,0,0.35);
          }

          /* Headings + normal text */
          h1, h2, h3, h4, h5, h6 { color: #f2f5ff !important; }
          p, li, label { color: rgba(242,245,255,0.88) !important; }
          .stCaption { color: rgba(242,245,255,0.72) !important; }

          /* Text input: readable */
          .stTextInput input {
            color: #0b1220 !important;
            background: rgba(255,255,255,0.96) !important;
            border-radius: 10px !important;
          }
          .stTextInput label { color: rgba(242,245,255,0.92) !important; }

          /* Button: make it obvious */
          .stButton button {
            background: #0b7aa5 !important;
            color: #ffffff !important;
            border: 1px solid rgba(255,255,255,0.18) !important;
            border-radius: 10px !important;
            padding: 0.55rem 1.0rem !important;
            font-weight: 600 !important;
          }
          .stButton button:hover {
            background: #0f90c2 !important;
            color: #ffffff !important;
            border-color: rgba(255,255,255,0.28) !important;
          }

          /* Slider labels/ticks: force light text */
          .stSlider label { color: rgba(242,245,255,0.92) !important; }
          .stSlider [data-testid="stTickBarMin"], 
          .stSlider [data-testid="stTickBarMax"] {
            color: rgba(242,245,255,0.85) !important;
          }
          .stSlider [data-testid="stTickBarMin"] *,
          .stSlider [data-testid="stTickBarMax"] * {
            color: rgba(242,245,255,0.85) !important;
          }
          /* Tick labels "1 .. 10" */
          .stSlider div[role="slider"] ~ div span,
          .stSlider div[data-testid="stTickBar"] span {
            color: rgba(242,245,255,0.82) !important;
          }
          /* Slider current value */
          .stSlider [data-testid="stMarkdownContainer"] * {
            color: rgba(242,245,255,0.92) !important;
          }

          /* Code blocks */
          pre, code { color: #0b1220 !important; }
          pre {
            background: rgba(255,255,255,0.96) !important;
            border-radius: 12px !important;
            border: 1px solid rgba(0,0,0,0.08) !important;
          }

          /* JSON viewer */
          .stJson, .stJson * { color: #0b1220 !important; }

          /* Expander: clearer divider + header */
          details {
            border: 1px solid rgba(255,255,255,0.14) !important;
            border-radius: 12px !important;
            background: rgba(0,0,0,0.18) !important;
            padding: 0.25rem 0.75rem !important;
          }
          summary {
            color: #f2f5ff !important;
            font-weight: 600 !important;
            padding: 0.35rem 0.15rem !important;
          }
          /* Expander chevron visibility */
          summary::marker { color: rgba(242,245,255,0.85) !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def presign(s3, bucket: str, key: str, expires: int = 3600) -> str:
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": key},
        ExpiresIn=expires,
    )


@st.cache_resource
def load_model():
    return SentenceTransformer(MODEL_NAME)


@st.cache_resource
def get_scylla_session():
    return get_session()


def header():
    left, right = st.columns([1, 4], vertical_alignment="center")
    with left:
        if os.path.exists(LOGO_PATH):
            st.image(LOGO_PATH, width=120)
    with right:
        st.title("E-commerce Visual Search")
        st.caption("Powered by ScyllaDB Vector Search")


def main():
    apply_theme()
    load_dotenv(dotenv_path=".env")

    bucket = os.environ["S3_BUCKET"]
    region = os.environ.get("AWS_REGION", "eu-west-2")

    s3 = boto3.client(
        "s3",
        region_name=region,
        endpoint_url=f"https://s3.{region}.amazonaws.com",
    )

    header()
    st.write(
        "Enter a product description (e.g. *black hoodie*, *running shoes*, *blue jacket*) "
        "and retrieve visually similar products."
    )

    query_text = st.text_input("Search", value="black hoodie")
    topk = st.slider("Top K", min_value=1, max_value=10, value=5)

    if st.button("Search"):
        model = load_model()
        session = get_scylla_session()

        t0 = time.perf_counter()
        qvec = model.encode([query_text], normalize_embeddings=True)[0]
        embed_ms = (time.perf_counter() - t0) * 1000.0
        qlist = [float(x) for x in qvec.tolist()]

        cql = f"""
        SELECT product_id, title, price, image_s3_key, source_id
        FROM {KEYSPACE}.{TABLE}
        ORDER BY embedding ANN OF %s
        LIMIT {topk}
        """

        t1 = time.perf_counter()
        rows = list(session.execute(cql, (qlist,)))
        query_ms = (time.perf_counter() - t1) * 1000.0

        if not rows:
            st.warning("No results found.")
            return

        st.subheader(f"Results for: {query_text}")

        cols = st.columns(3)
        returned_rows = []

        for i, r in enumerate(rows):
            url = presign(s3, bucket, r.image_s3_key, expires=3600)

            returned_rows.append(
                {
                    "product_id": str(r.product_id),
                    "title": r.title,
                    "price": float(r.price),
                    "image_s3_key": r.image_s3_key,
                    "unsplash_id": r.source_id,
                }
            )

            with cols[i % 3]:
                st.image(url, use_column_width=True, output_format="JPEG")
                st.markdown(f"**{r.title}**")
                st.caption(f"£{r.price:.2f} • Unsplash ID: {r.source_id}")

        with st.expander("Vector and query details"):
            st.write(f"Model: `{MODEL_NAME}`")

            st.markdown("**Metrics**")
            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Text → vector latency", f"{embed_ms:.1f} ms")
                st.caption("ℹ️ Time in the app to convert text into an embedding vector")
            with m2:
                st.metric("Scylla ANN query latency", f"{query_ms:.1f} ms")
                st.caption("ℹ️ Time waiting for ScyllaDB to run ANN and return rows")
            with m3:
                st.metric("Vector dim", f"{len(qlist)}")
                st.caption("ℹ️ Must match the table schema")

            st.markdown("**CQL used**")
            st.code(cql.strip(), language="sql")

            st.markdown("**Query vector preview**")
            st.caption("ℹ️ This is the request vector derived from the text query (first 12 floats).")
            st.code(str([round(x, 6) for x in qlist[:12]]))

            st.markdown("**Returned rows**")
            st.json(returned_rows)


if __name__ == "__main__":
    main()
