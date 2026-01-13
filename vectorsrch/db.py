import os
from dotenv import load_dotenv

from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
from cassandra.policies import DCAwareRoundRobinPolicy


def get_session():
    load_dotenv()

    hosts = [h.strip() for h in os.environ["SCYLLA_HOSTS"].split(",") if h.strip()]
    port = int(os.environ.get("SCYLLA_PORT", "9042"))
    username = os.environ["SCYLLA_USERNAME"]
    password = os.environ["SCYLLA_PASSWORD"]
    local_dc = os.environ.get("SCYLLA_LOCAL_DC", "AWS_EU_WEST_2")

    auth = PlainTextAuthProvider(username=username, password=password)

    cluster = Cluster(
        contact_points=hosts,
        port=port,
        auth_provider=auth,
        load_balancing_policy=DCAwareRoundRobinPolicy(local_dc=local_dc),
    )
    return cluster.connect()
