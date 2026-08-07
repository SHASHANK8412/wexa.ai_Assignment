"""
FalkorDB adapter. FalkorDB speaks a Cypher dialect over the Redis protocol via
the `falkordb` Python package (not the `neo4j` driver - different transport
entirely, even though the query language is close to Cypher).
"""
import csv
import os
import random
import time
from typing import List, Tuple

from falkordb import FalkorDB

from loaders.base import GraphPlatform, LoadResult


class FalkorDBPlatform(GraphPlatform):
    name = "falkordb"

    def __init__(self):
        self.host = os.environ.get("FALKORDB_HOST", "localhost")
        self.port = int(os.environ.get("FALKORDB_PORT", 6379))
        self.graph_name = os.environ.get("FALKORDB_GRAPH", "benchmark")
        self.db = None
        self.graph = None

    def connect(self) -> None:
        self.db = FalkorDB(host=self.host, port=self.port)
        self.graph = self.db.select_graph(self.graph_name)
        self.graph.query("RETURN 1")

    def close(self) -> None:
        pass

    def wipe(self) -> None:
        try:
            self.graph.query("MATCH (n) DETACH DELETE n")
        except Exception:
            pass

    def load_data(self, nodes_csv: str, edges_csv: str, batch_size: int = 1000) -> LoadResult:
        start = time.perf_counter()
        n_nodes = n_edges = 0

        try:
            self.graph.query("CREATE INDEX FOR (n:Person) ON (n.id)")
        except Exception:
            pass

        batch = []
        with open(nodes_csv) as f:
            reader = csv.DictReader(f)
            for row in reader:
                batch.append({"id": row["id"], "label": row["label"]})
                if len(batch) >= batch_size:
                    self.graph.query(
                        "UNWIND $rows AS row MERGE (n:Person {id: row.id, label: row.label})",
                        {"rows": batch},
                    )
                    n_nodes += len(batch)
                    batch = []
            if batch:
                self.graph.query(
                    "UNWIND $rows AS row MERGE (n:Person {id: row.id, label: row.label})",
                    {"rows": batch},
                )
                n_nodes += len(batch)

        batch = []
        with open(edges_csv) as f:
            reader = csv.DictReader(f)
            for row in reader:
                batch.append({"src": row["src"], "dst": row["dst"]})
                if len(batch) >= batch_size:
                    self.graph.query(
                        """UNWIND $rows AS row
                           MATCH (a:Person {id: row.src}), (b:Person {id: row.dst})
                           MERGE (a)-[:CONNECTED_TO]->(b)""",
                        {"rows": batch},
                    )
                    n_edges += len(batch)
                    batch = []
            if batch:
                self.graph.query(
                    """UNWIND $rows AS row
                       MATCH (a:Person {id: row.src}), (b:Person {id: row.dst})
                       MERGE (a)-[:CONNECTED_TO]->(b)""",
                    {"rows": batch},
                )
                n_edges += len(batch)

        elapsed = time.perf_counter() - start
        return LoadResult(nodes_loaded=n_nodes, edges_loaded=n_edges, wall_clock_sec=elapsed)

    def sample_node_ids(self, k: int) -> List[str]:
        result = self.graph.query(
            "MATCH (n:Person) RETURN n.id AS id ORDER BY rand() LIMIT $k", {"k": k}
        )
        return [row[0] for row in result.result_set]

    def traverse_n_hop(self, start_id: str, hops: int) -> int:
        query = f"""
            MATCH (start:Person {{id: $start_id}})-[:CONNECTED_TO*1..{hops}]-(n)
            RETURN count(DISTINCT n) AS reached
        """
        result = self.graph.query(query, {"start_id": start_id})
        return result.result_set[0][0] if result.result_set else 0

    def point_lookup(self, node_id: str) -> dict:
        result = self.graph.query("MATCH (n:Person {id: $id}) RETURN n", {"id": node_id})
        if result.result_set:
            node = result.result_set[0][0]
            return dict(node.properties) if hasattr(node, "properties") else {}
        return {}

    def filtered_lookup(self, label: str, limit: int = 50) -> List[dict]:
        result = self.graph.query(
            "MATCH (n:Person) WHERE n.label = $label RETURN n LIMIT $limit",
            {"label": label, "limit": limit},
        )
        return [dict(row[0].properties) for row in result.result_set]

    def aggregate_count_by_label(self) -> List[Tuple[str, int]]:
        result = self.graph.query(
            "MATCH (n:Person) RETURN n.label AS label, count(*) AS c ORDER BY c DESC"
        )
        return [(row[0], row[1]) for row in result.result_set]

    def write_sample_edge(self, src_id: str, dst_id: str) -> None:
        self.graph.query(
            """MATCH (a:Person {id: $src}), (b:Person {id: $dst})
               MERGE (a)-[:CONNECTED_TO]->(b)""",
            {"src": src_id, "dst": dst_id},
        )

    def footprint(self) -> dict:
        try:
            result = self.graph.query(
                "MATCH (n) RETURN count(n) AS nodes UNION ALL "
                "MATCH ()-[r]->() RETURN count(r) AS nodes"
            )
            counts = [row[0] for row in result.result_set]
            return {
                "observable": True,
                "node_count": counts[0] if counts else None,
                "edge_count": counts[1] if len(counts) > 1 else None,
                "memory_usage": "check `redis-cli INFO memory` on the container for exact figures",
            }
        except Exception as e:
            return {"observable": False, "error": str(e)}