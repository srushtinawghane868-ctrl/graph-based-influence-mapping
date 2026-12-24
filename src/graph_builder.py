"""
Graph Builder Module.
Responsible for schema creation, batch data ingestion into Neo4j, and graph verification.
"""

import logging
import time
from typing import Dict, Any, Optional
import pandas as pd
import networkx as nx

from src.database import Neo4jConnection

logger = logging.getLogger(__name__)


class GraphBuilder:
    """
    Handles graph schema creation, batch insertion into Neo4j using Cypher MERGE,
    and verification of node/relationship counts.
    """

    def __init__(self, db_conn: Optional[Neo4jConnection] = None):
        self.db = db_conn

    def create_schema(self) -> None:
        """Creates unique constraints and indexes to optimize MERGE operations."""
        if not self.db:
            raise RuntimeError("Database connection not configured.")

        constraint_query = """
        CREATE CONSTRAINT unique_person_id IF NOT EXISTS
        FOR (p:Person) REQUIRE p.id IS UNIQUE;
        """
        index_query = """
        CREATE INDEX person_name_idx IF NOT EXISTS
        FOR (p:Person) ON (p.name);
        """
        with self.db.get_session() as session:
            session.run(constraint_query)
            session.run(index_query)
            logger.info("Constraints and indexes successfully verified/created in Neo4j.")

    def import_dataframe(self, df: pd.DataFrame, batch_size: int = 500) -> Dict[str, Any]:
        """
        Ingests the given pandas DataFrame into Neo4j using parameterized UNWIND batches.
        Prevents duplicates via MERGE on nodes and relationships.
        """
        if not self.db:
            raise RuntimeError("Database connection not configured.")

        self.create_schema()
        start_time = time.time()

        insert_query = """
        UNWIND $batch AS row
        MERGE (src:Person {id: row.source})
          ON CREATE SET src.name = row.source_name
        MERGE (tgt:Person {id: row.target})
          ON CREATE SET tgt.name = row.target_name
        MERGE (src)-[r:FOLLOWS]->(tgt)
          ON CREATE SET r.weight = toFloat(row.weight)
        """

        records = df.to_dict(orient="records")
        total_records = len(records)
        logger.info(f"Ingesting {total_records} relationships in batches of {batch_size}...")

        with self.db.get_session() as session:
            for i in range(0, total_records, batch_size):
                batch = records[i:i + batch_size]
                session.run(insert_query, {"batch": batch})
                logger.info(f"Imported batch {i // batch_size + 1} ({len(batch)} records)")

        elapsed = time.time() - start_time
        metrics = self.verify_graph_counts()
        metrics["elapsed_seconds"] = round(elapsed, 2)
        logger.info(f"Import complete in {elapsed:.2f}s: {metrics['node_count']} nodes, {metrics['relationship_count']} edges.")
        return metrics

    def verify_graph_counts(self) -> Dict[str, int]:
        """Queries the database to verify the total count of Person nodes and FOLLOWS edges."""
        if not self.db:
            raise RuntimeError("Database connection not configured.")

        node_query = "MATCH (p:Person) RETURN count(p) AS node_count"
        rel_query = "MATCH ()-[r:FOLLOWS]->() RETURN count(r) AS rel_count"

        with self.db.get_session() as session:
            node_res = session.run(node_query).single()
            rel_res = session.run(rel_query).single()

            node_count = node_res["node_count"] if node_res else 0
            rel_count = rel_res["rel_count"] if rel_res else 0

        return {
            "node_count": node_count,
            "relationship_count": rel_count
        }

    def clear_database(self) -> Dict[str, int]:
        """Cleans all Person nodes and relationships for idempotent test runs."""
        if not self.db:
            raise RuntimeError("Database connection not configured.")

        query = "MATCH (p:Person) DETACH DELETE p"
        with self.db.get_session() as session:
            result = session.run(query)
            consume = result.consume()
            nodes_deleted = consume.counters.nodes_deleted
            relationships_deleted = consume.counters.relationships_deleted
            logger.info(f"Database cleared: {nodes_deleted} nodes, {relationships_deleted} relationships deleted.")
            return {
                "nodes_deleted": nodes_deleted,
                "relationships_deleted": relationships_deleted
            }

    @staticmethod
    def build_networkx_graph(df: pd.DataFrame) -> nx.DiGraph:
        """
        Builds an in-memory directed NetworkX graph from the dataset.
        Enables offline verification, statistical analysis, and Matplotlib plotting.
        """
        G = nx.DiGraph()
        for _, row in df.iterrows():
            src = row["source"]
            tgt = row["target"]
            src_name = row.get("source_name", src)
            tgt_name = row.get("target_name", tgt)
            weight = float(row.get("weight", 1.0))

            if not G.has_node(src):
                G.add_node(src, name=src_name, label=src)
            if not G.has_node(tgt):
                G.add_node(tgt, name=tgt_name, label=tgt)

            G.add_edge(src, tgt, weight=weight, relationship="FOLLOWS")

        logger.info(f"Constructed NetworkX graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} directed edges.")
        return G

