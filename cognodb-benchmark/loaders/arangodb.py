"""
ArangoDB adapter (AQL, not Cypher). This is where "same logical query, different
query language" actually shows up - document any semantic differences you
discover (e.g. traversal depth syntax) as a methodology caveat in the README.
"""
import csv
import os
import random
import time
from typing import List, Tuple

from arango import ArangoClient

from loaders.base import GraphPlatform, LoadResult


class ArangoDBPlatform(GraphPlatform):
    name = "arangodb"

    def __init__(self):
        self.url = os.environ["ARANGO_URL"]
        self.user = os.environ["ARANGO_USER"]
        self.password = os.environ["ARANGO_PASSWORD"]
        self.db_name = os.environ.get("ARANGO_DB", "benchmark")
        self.client = None
        self.db = None

    def connect(self) -> None:
        self.client = ArangoClient(hosts=self.url)
        sys_db = self.client.db("_system", username=self.user, password=self.password)
        if not sys_db.has_database(self.db_name):
            sys_db.create_database(self.db_name)
        self.db = self.client.db(self.db_name, username=self.user, password=self.password)

        if not self.db.has_collection("nodes"):
            self.db.create_collection("nodes")
        if not self.db.has_collection("edges"):
            self.db.create_collection("edges", edge=True)

        nodes_col = self.db.collection("nodes")
        if not any(idx["fields"] == ["id"] for idx in nodes_col.indexes()):
            nodes_col.add_persistent_index(fields=["id"], unique=True)

    def close(self) -> None:
        pass  # arango client has no persistent connection to close

    def wipe(self) -> None:
        self.db.collection("nodes").truncate()
        self.db.collection("edges").truncate()

    def load_data(self, nodes_csv: str, edges_csv: str, batch_size: int = 1000) -> LoadResult:
        start = time.perf_counter()
        nodes_col = self.db.collection("nodes")
        edges_col = self.db.collection("edges")
        n_nodes = n_edges = 0

        # nodes: _key must be a valid Arango key, so use the external id directly
        batch = []
        with open(nodes_csv) as f:
            reader = csv.DictReader(f)
            for row in reader:
                batch.append({"_key": row["id"], "id": row["id"], "label": row["label"]})
                if len(batch) >= batch_size:
                    nodes_col.insert_many(batch, overwrite=True)
                    n_nodes += len(batch)
                    batch = []
            if batch:
                nodes_col.insert_many(batch, overwrite=True)
                n_nodes += len(batch)

        batch = []
        with open(edges_csv) as f:
            reader = csv.DictReader(f)
            for row in reader:
                batch.append({"_from": f"nodes/{row['src']}", "_to": f"nodes/{row['dst']}"})
                if len(batch) >= batch_size:
                    edges_col.insert_many(batch, overwrite=True)
                    n_edges += len(batch)
                    batch = []
            if batch:
                edges_col.insert_many(batch, overwrite=True)
                n_edges += len(batch)

        elapsed = time.perf_counter() - start
        return LoadResult(nodes_loaded=n_nodes, edges_loaded=n_edges, wall_clock_sec=elapsed)

    def sample_node_ids(self, k: int) -> List[str]:
        cursor = self.db.aql.execute(
            "FOR n IN nodes SORT RAND() LIMIT @k RETURN n.id", bind_vars={"k": k}
        )
        return list(cursor)

    def traverse_n_hop(self, start_id: str, hops: int) -> int:
        query = """
            FOR v IN 1..@hops ANY @start edges
            OPTIONS {uniqueVertices: "global", bfs: true}
            COLLECT WITH COUNT INTO reached
            RETURN reached
        """
        cursor = self.db.aql.execute(
            query, bind_vars={"hops": hops, "start": f"nodes/{start_id}"}
        )
        result = list(cursor)
        return result[0] if result else 0

    def point_lookup(self, node_id: str) -> dict:
        doc = self.db.collection("nodes").get(node_id)
        return dict(doc) if doc else {}

    def filtered_lookup(self, label: str, limit: int = 50) -> List[dict]:
        cursor = self.db.aql.execute(
            "FOR n IN nodes FILTER n.label == @label LIMIT @limit RETURN n",
            bind_vars={"label": label, "limit": limit},
        )
        return list(cursor)

    def aggregate_count_by_label(self) -> List[Tuple[str, int]]:
        cursor = self.db.aql.execute(
            """FOR n IN nodes
               COLLECT label = n.label WITH COUNT INTO c
               SORT c DESC
               RETURN {label, c}"""
        )
        return [(r["label"], r["c"]) for r in cursor]

    def write_sample_edge(self, src_id: str, dst_id: str) -> None:
        self.db.collection("edges").insert(
            {"_from": f"nodes/{src_id}", "_to": f"nodes/{dst_id}"}
        )

    def footprint(self) -> dict:
        try:
            stats = self.db.collection("nodes").statistics()
            return {"observable": True, "raw_statistics": stats}
        except Exception as e:
            return {"observable": False, "error": str(e)}
