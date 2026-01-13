from pathlib import Path
from vectorsrch.db import get_session

def main():
    session = get_session()
    cql = Path("schema/schema.cql").read_text(encoding="utf-8")

    # Split on semicolons safely for our simple schema file
    statements = [s.strip() for s in cql.split(";") if s.strip()]

    for stmt in statements:
        session.execute(stmt)
    print("Schema applied OK (keyspace, table, vector index).")

if __name__ == "__main__":
    main()
