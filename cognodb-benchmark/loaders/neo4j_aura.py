"""
Neo4j AuraDB Free adapter. Identical Cypher surface to CognoDB, so we simply
reuse CognoDBPlatform's query logic and swap the connection credentials.
This is exactly the kind of code reuse that keeps "same logical queries on
every platform" true by construction, not just by promise.
"""
import os

from neo4j import GraphDatabase

from loaders.cognodb import CognoDBPlatform


class Neo4jAuraPlatform(CognoDBPlatform):
    name = "neo4j_aura"

    def __init__(self):
        # deliberately not calling super().__init__() - different env vars
        self.uri = os.environ["NEO4J_URI"]
        self.user = os.environ["NEO4J_USER"]
        self.password = os.environ["NEO4J_PASSWORD"]
        self.driver = None
