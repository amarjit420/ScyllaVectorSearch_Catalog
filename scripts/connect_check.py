from vectorsrch.db import get_session

def main():
    session = get_session()
    row = session.execute("SELECT release_version, cluster_name, data_center FROM system.local").one()
    print(f"Connected OK: release_version={row.release_version}, cluster_name={row.cluster_name}, data_center={row.data_center}")

if __name__ == "__main__":
    main()
