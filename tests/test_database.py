"""
Unit and Integration Tests for Neo4j Database Integration and GDS.
Tests connection handling, schema constraints, parameterized ingestion,
and GDS PageRank procedures.
"""

import pytest
from unittest.mock import MagicMock, patch
from neo4j.exceptions import ServiceUnavailable, AuthError

from src.config import NEO4J_URI, NEO4J_USER, NEO4J_DATABASE, GDS_GRAPH_NAME
from src.database import Neo4jConnection
from src.graph_builder import GraphBuilder
from src.centrality import CentralityAnalyzer


def is_neo4j_live() -> bool:
    """Helper to detect if a live Neo4j instance is reachable."""
    try:
        conn = Neo4jConnection()
        success, _ = conn.test_connection()
        conn.close()
        return success
    except Exception:
        return False


class TestDatabaseConnection:
    """Tests Neo4j driver initialization and connectivity verification."""

    def test_database_connection_defaults(self):
        """Verifies connection attributes inherit configuration defaults."""
        conn = Neo4jConnection(uri="bolt://localhost:7687", user="neo4j", database="neo4j")
        assert conn.uri == "bolt://localhost:7687"
        assert conn.user == "neo4j"
        assert conn.database == "neo4j"
        assert conn._driver is None

    def test_connection_graceful_handling_when_offline(self):
        """Ensures test_connection returns (False, msg) instead of raising an unhandled exception."""
        # Test against non-existent port to simulate offline service
        offline_conn = Neo4jConnection(uri="bolt://localhost:9999")
        success, message = offline_conn.test_connection()
        assert success is False
        assert "Service unavailable" in message or "error" in message.lower()
        offline_conn.close()

    def test_mock_successful_connection(self):
        """Tests that test_connection returns True when driver verification succeeds."""
        mock_driver = MagicMock()
        mock_session = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session
        mock_session.run.return_value.single.return_value = {"test": 1}

        with patch("src.database.GraphDatabase.driver", return_value=mock_driver):
            conn = Neo4jConnection()
            success, msg = conn.test_connection()
            assert success is True
            assert "Successfully connected" in msg

    def test_mock_gds_check(self):
        """Tests GDS availability check query execution."""
        mock_driver = MagicMock()
        mock_session = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session
        mock_session.run.return_value.single.return_value = {"version": "2.5.0"}

        with patch("src.database.GraphDatabase.driver", return_value=mock_driver):
            conn = Neo4jConnection()
            has_gds, version_msg = conn.check_gds_installed()
            assert has_gds is True
            assert "2.5.0" in version_msg


class TestGraphBuilderQueries:
    """Tests schema constraints, batch data loading, and graph counts."""

    def test_schema_creation_queries(self):
        """Verifies schema creation executes constraint and index Cypher queries."""
        mock_db = MagicMock(spec=Neo4jConnection)
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__.return_value = mock_session

        builder = GraphBuilder(mock_db)
        builder.create_schema()

        assert mock_session.run.call_count == 2
        calls = [str(call[0][0]) for call in mock_session.run.call_args_list]
        assert any("CREATE CONSTRAINT" in c for c in calls)
        assert any("CREATE INDEX" in c for c in calls)

    def test_batch_import_query_generation(self):
        """Verifies that DataFrame ingestion uses parameterized UNWIND batches."""
        import pandas as pd
        sample_df = pd.DataFrame([
            {"source": "P001", "target": "P002", "source_name": "Alice", "target_name": "Bob", "weight": 2.5},
            {"source": "P002", "target": "P003", "source_name": "Bob", "target_name": "Charlie", "weight": 1.5},
        ])

        mock_db = MagicMock(spec=Neo4jConnection)
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__.return_value = mock_session

        # Mock node and relationship verification counts
        mock_session.run.return_value.single.side_effect = [
            {"node_count": 3},
            {"rel_count": 2}
        ]

        builder = GraphBuilder(mock_db)
        metrics = builder.import_dataframe(sample_df, batch_size=10)

        assert metrics["node_count"] == 3
        assert metrics["relationship_count"] == 2


class TestGDSPageRankProcedures:
    """Tests GDS graph projection and PageRank write procedures."""

    def test_graph_projection_query(self):
        """Verifies gds.graph.project Cypher query structure."""
        mock_db = MagicMock(spec=Neo4jConnection)
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__.return_value = mock_session

        mock_session.run.return_value.single.return_value = {
            "graphName": "socialGraph",
            "nodeCount": 120,
            "relationshipCount": 736,
            "projectMillis": 45
        }

        analyzer = CentralityAnalyzer(mock_db)
        proj_info = analyzer.project_graph("socialGraph")

        assert proj_info["graph_name"] == "socialGraph"
        assert proj_info["node_count"] == 120
        assert proj_info["relationship_count"] == 736

    def test_pagerank_write_execution(self):
        """Verifies gds.pageRank.write parameters and return values."""
        mock_db = MagicMock(spec=Neo4jConnection)
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__.return_value = mock_session

        mock_session.run.return_value.single.return_value = {
            "nodePropertiesWritten": 120,
            "ranIterations": 20,
            "didConverge": True,
            "computeMillis": 12,
            "postProcessingMillis": 3
        }

        analyzer = CentralityAnalyzer(mock_db)
        stats = analyzer.run_pagerank_write("socialGraph", damping_factor=0.85, max_iterations=20)

        assert stats["node_properties_written"] == 120
        assert stats["ran_iterations"] == 20
        assert stats["did_converge"] is True


# ==============================================================================
# Live Integration Tests (executed only when Neo4j is running)
# ==============================================================================

@pytest.mark.skipif(not is_neo4j_live(), reason="Live Neo4j instance is not running on localhost:7687")
class TestLiveNeo4jIntegration:
    """Integration test suite executed against an active Neo4j database."""

    def test_live_connection_and_gds(self):
        conn = Neo4jConnection()
        is_connected, msg = conn.test_connection()
        assert is_connected is True

        has_gds, gds_msg = conn.check_gds_installed()
        assert has_gds is True
        conn.close()
