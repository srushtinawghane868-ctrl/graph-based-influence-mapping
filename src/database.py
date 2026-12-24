"""
Neo4j Database Manager Module.
Handles connection pooling, session execution, constraint management, and GDS availability checks.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from neo4j import GraphDatabase, Driver, Session
from neo4j.exceptions import ServiceUnavailable, AuthError, Neo4jError

from src.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE

logger = logging.getLogger(__name__)


class Neo4jConnection:
    """
    Manages connections and transactions to the Neo4j Graph Database.
    Supports context management for automatic resource cleanup.
    """

    def __init__(
        self,
        uri: str = NEO4J_URI,
        user: str = NEO4J_USER,
        password: str = NEO4J_PASSWORD,
        database: str = NEO4J_DATABASE
    ):
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        self._driver: Optional[Driver] = None

    def connect(self) -> Driver:
        """Initializes and returns the Neo4j driver."""
        if not self._driver:
            try:
                auth = (self.user, self.password) if self.password else None
                self._driver = GraphDatabase.driver(self.uri, auth=auth)
                logger.info(f"Connected to Neo4j at {self.uri}")
            except Exception as e:
                logger.error(f"Failed to create Neo4j driver: {e}")
                raise
        return self._driver

    def close(self):
        """Closes driver connection pool."""
        if self._driver:
            self._driver.close()
            self._driver = None
            logger.info("Neo4j driver connection closed.")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def test_connection(self) -> Tuple[bool, str]:
        """
        Tests database reachability and authentication.
        Returns: (success: bool, message: str)
        """
        try:
            driver = self.connect()
            driver.verify_connectivity()
            with driver.session(database=self.database) as session:
                result = session.run("RETURN 1 AS test").single()
                if result and result["test"] == 1:
                    return True, f"Successfully connected to Neo4j at {self.uri} (database: '{self.database}')"
            return False, "Query verification failed."
        except AuthError as e:
            return False, f"Authentication failed: Check NEO4J_USER and NEO4J_PASSWORD in .env ({e})"
        except ServiceUnavailable as e:
            return False, f"Service unavailable: Neo4j is not reachable at {self.uri}. Ensure Neo4j is running. ({e})"
        except Exception as e:
            return False, f"Neo4j connection error: {e}"

    def check_gds_installed(self) -> Tuple[bool, str]:
        """
        Verifies if Neo4j Graph Data Science (GDS) library is installed and licensed.
        Returns: (is_installed: bool, version_info: str)
        """
        query = "RETURN gds.version() AS version"
        try:
            with self.get_session() as session:
                record = session.run(query).single()
                if record:
                    version = record["version"]
                    logger.info(f"Neo4j Graph Data Science (GDS) detected, version: {version}")
                    return True, f"Neo4j GDS is active (version {version})"
            return False, "GDS procedure did not return a version."
        except Neo4jError as e:
            if "Unknown function 'gds.version'" in str(e) or "ProcedureNotFound" in str(e):
                return False, "Neo4j GDS library is not installed in the database plugins."
            return False, f"Error checking GDS: {e}"
        except Exception as e:
            return False, f"Error checking GDS: {e}"

    def get_session(self) -> Session:
        """Returns a managed Neo4j session."""
        driver = self.connect()
        return driver.session(database=self.database)

    def execute_query(self, query: str, parameters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Executes a Cypher read query and returns a list of dictionaries."""
        with self.get_session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]

    def execute_write(self, query: str, parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Executes a Cypher write query inside a write transaction."""
        def _tx(tx):
            res = tx.run(query, parameters or {})
            consume = res.consume()
            return {
                "nodes_created": consume.counters.nodes_created,
                "relationships_created": consume.counters.relationships_created,
                "properties_set": consume.counters.properties_set,
            }

        with self.get_session() as session:
            return session.execute_write(_tx)

    def execute_batch(self, query: str, batch: List[Dict[str, Any]]) -> int:
        """Executes a parameterized batch query using UNWIND."""
        with self.get_session() as session:
            result = session.run(query, {"batch": batch})
            consume = result.consume()
            return consume.counters.relationships_created

