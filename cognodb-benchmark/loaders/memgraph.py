"""
Memgraph Cloud adapter. Memgraph is also Bolt/Cypher compatible (subset of
openCypher), so we reuse the CognoDB query logic. If you hit a Cypher feature
Memgraph doesn't support, note it as a methodology caveat in the README rather
than silently rewriting the query differently per platform.
"""
import os

from loaders.cognodb import CognoDBPlatform


class MemgraphPlatform(CognoDBPlatform):
    name = "memgraph"

    def __init__(self):
        self.uri = os.environ["MEMGRAPH_URI"]
        self.user = os.environ.get("MEMGRAPH_USER", "")
        self.password = os.environ.get("MEMGRAPH_PASSWORD", "")
        self.driver = None
