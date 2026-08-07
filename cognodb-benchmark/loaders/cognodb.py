"""
CognoDB Cloud adapter.

CognoDB speaks Bolt + Cypher, so this is a thin wrapper around the official
`neo4j` Python driver, exactly as the assignment PDF's setup section describes:
bolt+s://<instance-id>.databases.cognodb.cloud with user "cognodb".
"""
import csv
import os
import random
import time
from typing import List, Tuple

from neo4j import GraphDatabase

from loaders.base import GraphPlatform, LoadResult


class CognoDBPlatform(GraphPlatform):
    name = "cognodb"

    def __init__(self):
        self.uri = os.environ["COGNODB_URI"]
        self.user = os.environ["COGNODB_USER"]
        self.password = os.environ["COGNODB_PASSWORD"]
        self.driver = None

    def connect(self) -> None:
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self.driver.verify_connectivity()

    def close(self) -> None:
        if self.driver:
            self.driver.close()

    def wipe(self) -> None:
        with self.driver.session() as s:
            s.run("MATCH (n) DETACH DELETE n")

    def load_data(self, nodes_csv: str, edges_csv: str, batch_size: int = 1000) -> LoadResult:
        start = time.perf_counter()
        n_nodes = n_edges = 0

        with self.driver.session() as s:
            # index first so writes and later lookups are fair vs. other platforms
            s.run("CREATE INDEX node_id_index IF NOT EXISTS FOR (n:Person) ON (n.id)")

            batch = []
            with open(nodes_csv) as f:
                reader = csv.DictReader(f)
                for row in reader:
                    batch.append({"id": row["id"], "label": row["label"]})
                    if len(batch) >= batch_size:
                        s.run(
                            "UNWIND $rows AS row MERGE (n:Person {id: row.id})",
                            rows=batch,
                        )
                        n_nodes += len(batch)
                        batch = []
                if batch:
                    s.run("UNWIND $rows AS row MERGE (n:Person {id: row.id})", rows=batch)
                    n_nodes += len(batch)

            batch = []
            with open(edges_csv) as f:
                reader = csv.DictReader(f)
                for row in reader:
                    batch.append({"src": row["src"], "dst": row["dst"]})
                    if len(batch) >= batch_size:
                        s.run(
                            """UNWIND $rows AS row
                               MATCH (a:Person {id: row.src}), (b:Person {id: row.dst})
                               MERGE (a)-[:CONNECTED_TO]->(b)""",
                            rows=batch,
                        )
                        n_edges += len(batch)
                        batch = []
                if batch:
                    s.run(
                        """UNWIND $rows AS row
                           MATCH (a:Person {id: row.src}), (b:Person {id: row.dst})
                           MERGE (a)-[:CONNECTED_TO]->(b)""",
                        rows=batch,
                    )
                    n_edges += len(batch)

        elapsed = time.perf_counter() - start
        return LoadResult(nodes_loaded=n_nodes, edges_loaded=n_edges, wall_clock_sec=elapsed)

    def sample_node_ids(self, k: int) -> List[str]:
        with self.driver.session() as s:
            result = s.run(
                "MATCH (n:Person) RETURN n.id AS id ORDER BY rand() LIMIT $k", k=k
            )
            return [r["id"] for r in result]

    def traverse_n_hop(self, start_id: str, hops: int) -> int:
        query = f"""
            MATCH (start:Person {{id: $start_id}})-[:CONNECTED_TO*1..{hops}]-(n)
            RETURN count(DISTINCT n) AS reached
        """
        with self.driver.session() as s:
            result = s.run(query, start_id=start_id)
            return result.single()["reached"]

    def point_lookup(self, node_id: str) -> dict:
        with self.driver.session() as s:
            result = s.run("MATCH (n:Person {id: $id}) RETURN n", id=node_id)
            record = result.single()
            return dict(record["n"]) if record else {}

    def filtered_lookup(self, label: str, limit: int = 50) -> List[dict]:
        with self.driver.session() as s:
            result = s.run(
                "MATCH (n:Person) WHERE n.label = $label RETURN n LIMIT $limit",
                label=label,
                limit=limit,
            )
            return [dict(r["n"]) for r in result]

    def aggregate_count_by_label(self) -> List[Tuple[str, int]]:
        with self.driver.session() as s:
            result = s.run(
                "MATCH (n:Person) RETURN n.label AS label, count(*) AS c ORDER BY c DESC"
            )
            return [(r["label"], r["c"]) for r in result]

    def write_sample_edge(self, src_id: str, dst_id: str) -> None:
        with self.driver.session() as s:
            s.run(
                """MATCH (a:Person {id: $src}), (b:Person {id: $dst})
                   MERGE (a)-[:CONNECTED_TO]->(b)""",
                src=src_id,
                dst=dst_id,
            )

    def footprint(self) -> dict:
        # Managed free tiers rarely expose storage/memory via Cypher.
        # Report what's queryable and mark the rest honestly as not observable.
        try:
            with self.driver.session() as s:
                result = s.run(
                    "MATCH (n) RETURN count(n) AS nodes UNION ALL "
                    "MATCH ()-[r]->() RETURN count(r) AS nodes"
                )
                counts = [r["nodes"] for r in result]
                return {
                    "observable": True,
                    "node_count": counts[0] if counts else None,
                    "edge_count": counts[1] if len(counts) > 1 else None,
                    "memory_usage": "not observable (managed free tier)",
                    "stored_size_bytes": "not observable (managed free tier)",
                }
        except Exception as e:
            return {"observable": False, "error": str(e)}
