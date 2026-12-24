"""
Centrality Analysis Module.
Computes PageRank, In-Degree Centrality, and Out-Degree Centrality
using Neo4j Graph Data Science (GDS) with a local NetworkX mathematical counterpart.
"""

import logging
from typing import Dict, Any, Optional
import pandas as pd
import networkx as nx

from src.config import (
    GDS_GRAPH_NAME,
    PAGERANK_DAMPING_FACTOR,
    PAGERANK_MAX_ITERATIONS,
    PAGERANK_TOLERANCE
)
from src.database import Neo4jConnection

logger = logging.getLogger(__name__)


class CentralityAnalyzer:
    """
    Computes graph centrality algorithms:
    - PageRank Centrality (Global Authority & Quality of Endorsements)
    - In-Degree Centrality (Direct Follower Count)
    - Out-Degree Centrality (Following Count)
    """

    def __init__(self, db_conn: Optional[Neo4jConnection] = None):
        self.db = db_conn

    # --------------------------------------------------------------------------
    # Neo4j Graph Data Science (GDS) Execution
    # --------------------------------------------------------------------------

    def project_graph(self, graph_name: str = GDS_GRAPH_NAME) -> Dict[str, Any]:
        """
        Creates an in-memory graph projection in Neo4j GDS.
        Drops prior projection if it already exists to guarantee idempotency.
        """
        if not self.db:
            raise RuntimeError("Database connection not provided.")

        drop_query = f"""
        CALL gds.graph.drop('{graph_name}', false)
        YIELD graphName;
        """
        project_query = f"""
        CALL gds.graph.project(
            '{graph_name}',
            'Person',
            {{
                FOLLOWS: {{
                    type: 'FOLLOWS',
                    orientation: 'NATURAL',
                    properties: ['weight']
                }}
            }}
        )
        YIELD graphName, nodeCount, relationshipCount, projectMillis;
        """

        with self.db.get_session() as session:
            # Drop old projection if present
            try:
                session.run(drop_query)
            except Exception as e:
                logger.debug(f"Drop graph projection check: {e}")

            # Project new graph
            result = session.run(project_query).single()
            if not result:
                raise RuntimeError("Failed to create GDS graph projection.")

            projection_info = {
                "graph_name": result["graphName"],
                "node_count": result["nodeCount"],
                "relationship_count": result["relationshipCount"],
                "project_millis": result["projectMillis"]
            }
            logger.info(f"GDS Graph '{graph_name}' projected: {projection_info['node_count']} nodes, {projection_info['relationship_count']} edges.")
            return projection_info

    def run_pagerank_write(
        self,
        graph_name: str = GDS_GRAPH_NAME,
        damping_factor: float = PAGERANK_DAMPING_FACTOR,
        max_iterations: int = PAGERANK_MAX_ITERATIONS,
        tolerance: float = PAGERANK_TOLERANCE,
        write_property: str = "pagerank"
    ) -> Dict[str, Any]:
        """
        Executes PageRank algorithm via GDS and writes computed scores
        directly onto the Person nodes in Neo4j.
        """
        if not self.db:
            raise RuntimeError("Database connection not provided.")

        pagerank_query = f"""
        CALL gds.pageRank.write('{graph_name}', {{
            maxIterations: $max_iterations,
            dampingFactor: $damping_factor,
            tolerance: $tolerance,
            relationshipWeightProperty: 'weight',
            writeProperty: $write_property
        }})
        YIELD nodePropertiesWritten, ranIterations, didConverge, computeMillis, postProcessingMillis;
        """

        params = {
            "max_iterations": max_iterations,
            "damping_factor": damping_factor,
            "tolerance": tolerance,
            "write_property": write_property
        }

        with self.db.get_session() as session:
            record = session.run(pagerank_query, params).single()
            if not record:
                raise RuntimeError("GDS PageRank execution returned no response.")

            stats = {
                "node_properties_written": record["nodePropertiesWritten"],
                "ran_iterations": record["ranIterations"],
                "did_converge": record["didConverge"],
                "compute_millis": record["computeMillis"],
                "post_processing_millis": record["postProcessingMillis"]
            }
            logger.info(f"PageRank Write completed: {stats['node_properties_written']} properties written in {stats['ran_iterations']} iterations.")
            return stats

    def fetch_neo4j_centrality_dataframe(self) -> pd.DataFrame:
        """
        Extracts PageRank, In-Degree, and Out-Degree centrality metrics
        from Neo4j into a Pandas DataFrame.
        """
        if not self.db:
            raise RuntimeError("Database connection not provided.")

        query = """
        MATCH (p:Person)
        OPTIONAL MATCH ()-[in:FOLLOWS]->(p)
        OPTIONAL MATCH (p)-[out:FOLLOWS]->()
        WITH p, 
             count(DISTINCT in) AS in_degree,
             count(DISTINCT out) AS out_degree,
             coalesce(p.pagerank, 0.0) AS pagerank
        RETURN p.id AS person_id,
               p.name AS name,
               in_degree,
               out_degree,
               pagerank
        ORDER BY pagerank DESC;
        """

        with self.db.get_session() as session:
            results = session.run(query)
            data = [record.data() for record in results]

        df = pd.DataFrame(data)
        if not df.empty:
            total_nodes = len(df)
            df["normalized_in_degree"] = df["in_degree"] / (total_nodes - 1) if total_nodes > 1 else 0.0
            df["normalized_out_degree"] = df["out_degree"] / (total_nodes - 1) if total_nodes > 1 else 0.0
        return df

    # --------------------------------------------------------------------------
    # In-Memory Mathematical Execution (NetworkX Ground Truth / Fallback)
    # --------------------------------------------------------------------------

    @staticmethod
    def compute_local_centrality(
        G: nx.DiGraph,
        damping_factor: float = PAGERANK_DAMPING_FACTOR,
        max_iterations: int = PAGERANK_MAX_ITERATIONS,
        tolerance: float = PAGERANK_TOLERANCE
    ) -> pd.DataFrame:
        """
        Computes PageRank, In-Degree, and Out-Degree using NetworkX.
        Provides mathematical verification and enables complete offline execution.
        """
        logger.info(f"Computing in-memory centrality for {G.number_of_nodes()} nodes...")

        # 1. PageRank (using standard random walk with restart / damping factor)
        pr_scores = nx.pagerank(
            G,
            alpha=damping_factor,
            max_iter=max_iterations,
            tol=tolerance,
            weight="weight"
        )

        # 2. In-Degree & Out-Degree
        in_degrees = dict(G.in_degree())
        out_degrees = dict(G.out_degree())

        # Normalized degrees
        norm_in = nx.in_degree_centrality(G)
        norm_out = nx.out_degree_centrality(G)

        rows = []
        for node in G.nodes():
            node_name = G.nodes[node].get("name", str(node))
            rows.append({
                "person_id": node,
                "name": node_name,
                "pagerank": pr_scores.get(node, 0.0),
                "in_degree": in_degrees.get(node, 0),
                "out_degree": out_degrees.get(node, 0),
                "normalized_in_degree": norm_in.get(node, 0.0),
                "normalized_out_degree": norm_out.get(node, 0.0)
            })

        df = pd.DataFrame(rows)
        df.sort_values(by="pagerank", ascending=False, inplace=True)
        df.reset_index(drop=True, inplace=True)
        return df

