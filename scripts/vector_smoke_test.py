import time
from cassandra import InvalidRequest
from vectorsrch.db import get_session

KS = "demo_smoke"
TB = "vtest"
IDX = "vtest_idx"

def main():
    s = get_session()

    s.execute(f"DROP KEYSPACE IF EXISTS {KS}")

    # Explicit tablets enabled (doc requirement)
    s.execute(f"""
    CREATE KEYSPACE {KS}
    WITH replication = {{'class':'NetworkTopologyStrategy','AWS_EU_WEST_2':3}}
    AND tablets = {{'enabled': true}}
    """)

    s.execute(f"CREATE TABLE {KS}.{TB} (id int PRIMARY KEY, embedding vector<float, 2>)")

    # Insert first (doc workflow)
    s.execute(f"INSERT INTO {KS}.{TB} (id, embedding) VALUES (1, [1.0, 0.0])")
    s.execute(f"INSERT INTO {KS}.{TB} (id, embedding) VALUES (2, [0.0, 1.0])")

    s.execute(f"""
    CREATE CUSTOM INDEX {IDX}
    ON {KS}.{TB}(embedding)
    USING 'vector_index'
    WITH OPTIONS = {{'similarity_function':'COSINE'}}
    """)

    q = f"SELECT id FROM {KS}.{TB} ORDER BY embedding ANN OF [0.9, 0.1] LIMIT 1"

    deadline = time.time() + 180  # 3 minutes
    last = None
    while time.time() < deadline:
        try:
            row = s.execute(q).one()
            print(f"OK: top match id={row.id}")
            return
        except InvalidRequest as e:
            last = str(e)
            time.sleep(2)

    raise RuntimeError(f"ANN still failing after 180s. Last error: {last}")

if __name__ == "__main__":
    main()
