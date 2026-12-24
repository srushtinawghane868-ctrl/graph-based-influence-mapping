"""
Configuration module for Graph-Based Influence Mapping.
Handles environment variables, paths, and algorithm parameters.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATASET_PATH = DATASET_DIR / "social_network.csv"
RESULTS_DIR = BASE_DIR / "results"
QUERIES_DIR = BASE_DIR / "queries"
TESTS_DIR = BASE_DIR / "tests"

# Ensure directories exist
DATASET_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
QUERIES_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables from .env file if available
load_dotenv(dotenv_path=BASE_DIR / ".env")

# Neo4j Database Connection Configuration
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER") or os.getenv("NEO4J_USERNAME") or "neo4j"
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

# Graph Data Science (GDS) Parameters
GDS_GRAPH_NAME = os.getenv("NEO4J_GDS_GRAPH_NAME", "socialGraph")
PAGERANK_DAMPING_FACTOR = float(os.getenv("NEO4J_PAGERANK_DAMPING_FACTOR", "0.85"))
PAGERANK_MAX_ITERATIONS = int(os.getenv("NEO4J_PAGERANK_MAX_ITERATIONS", "100"))
PAGERANK_TOLERANCE = float(os.getenv("NEO4J_PAGERANK_TOLERANCE", "0.00001"))

# Centrality Weights & Simulation Defaults
TOP_N_INFLUENCERS = 10
RANDOM_SEED = 42

