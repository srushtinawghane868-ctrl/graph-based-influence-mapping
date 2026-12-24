"""
Dataset Loader and Generator Module.
Generates, validates, and loads social network graph data.
"""

import logging
import random
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import pandas as pd
import networkx as nx

from src.config import DATASET_PATH, RANDOM_SEED

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Sample profile data for generating realistic social network nodes
FIRST_NAMES = [
    "Elena", "Marcus", "Sarah", "Alex", "Priya", "Maya", "David", "Fatima",
    "Carlos", "Aisha", "Liam", "Zoe", "Kenji", "Ananya", "Lucas", "Mei",
    "Tariq", "Chloe", "Arjun", "Ingrid", "Siddharth", "Yuki", "Nadia", "Vikram",
    "Hannah", "Gabriel", "Rohan", "Leila", "Mateo", "Divya", "Julian", "Amara"
]

LAST_NAMES = [
    "Vance", "Chen", "Connor", "Rivera", "Rao", "Lin", "Kim", "Zahra",
    "Santana", "Al-Mansoor", "O'Connor", "Dubois", "Takahashi", "Sharma", "Silva", "Zhang",
    "Haddad", "Martin", "Patel", "Lindqvist", "Verma", "Tanaka", "Ivanova", "Nair",
    "Schmidt", "Santos", "Gupta", "Kowalski", "Morales", "Menon", "Becker", "Diallo"
]

DEPARTMENTS = [
    "AI Research", "Data Engineering", "Cybersecurity", 
    "Cloud Architecture", "Product Design", "Distributed Systems"
]


def generate_social_network_dataset(
    output_path: Path = DATASET_PATH,
    num_nodes: int = 120,
    target_edges: int = 550,
    seed: int = RANDOM_SEED
) -> pd.DataFrame:
    """
    Generates a realistic social network graph dataset and saves it to CSV.

    Topology features:
    - Directed scale-free preferential attachment with community clusters.
    - Prominent domain thought leaders (high PageRank, moderate/high follower count).
    - Broadcast accounts (high raw followers from low-authority peripheral nodes, lower PageRank).
    - Regular domain specialists and students/associates.

    Columns produced:
    - source: Source node ID (follower)
    - target: Target node ID (followed person)
    - source_name: Name of follower
    - target_name: Name of followed person
    - relationship: Relationship type ('FOLLOWS')
    - weight: Interaction weight / strength (float)
    """
    random.seed(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Generate Node Metadata
    nodes = []
    used_names = set()
    for i in range(1, num_nodes + 1):
        node_id = f"P{i:03d}"
        
        # Curate unique realistic names
        fn = FIRST_NAMES[(i - 1) % len(FIRST_NAMES)]
        ln = LAST_NAMES[((i - 1) // len(FIRST_NAMES) + (i * 7)) % len(LAST_NAMES)]
        full_name = f"{fn} {ln}"
        
        # Add academic/executive titles to top seeds
        if i == 1:
            full_name = "Dr. Elena Vance"
            dept = "AI Research"
        elif i == 2:
            full_name = "Marcus Chen"
            dept = "Distributed Systems"
        elif i == 3:
            full_name = "Sarah Connor"
            dept = "Cybersecurity"
        elif i == 10:
            full_name = "Campus Buzz Bot"
            dept = "Community News"
        else:
            dept = DEPARTMENTS[i % len(DEPARTMENTS)]
            
        nodes.append({
            "id": node_id,
            "name": full_name,
            "department": dept
        })

    node_dict = {n["id"]: n for n in nodes}
    node_ids = [n["id"] for n in nodes]

    # 2. Build Directed Network
    # We construct a directed graph with specific authority dynamics
    edges = set()

    # (A) Core authority subgraph (interconnected experts P001..P015)
    core_authorities = node_ids[:8]
    secondary_leaders = node_ids[8:20]

    for src in core_authorities:
        for tgt in core_authorities:
            if src != tgt and random.random() < 0.65:
                edges.add((src, tgt))

    # Secondary leaders endorse primary leaders strongly
    for src in secondary_leaders:
        for tgt in core_authorities:
            if random.random() < 0.55:
                edges.add((src, tgt))
        for tgt in secondary_leaders:
            if src != tgt and random.random() < 0.30:
                edges.add((src, tgt))

    # (B) Cluster members follow authorities and in-cluster peers
    for i, node_id in enumerate(node_ids[20:], start=20):
        # Preferential attachment to authorities
        num_auth_follows = random.randint(2, 5)
        auth_targets = random.sample(core_authorities + secondary_leaders, num_auth_follows)
        for tgt in auth_targets:
            edges.add((node_id, tgt))

        # Follow within similar department cluster
        same_cluster = [n["id"] for n in nodes if n["department"] == node_dict[node_id]["department"] and n["id"] != node_id]
        if same_cluster:
            cluster_follows = random.sample(same_cluster, min(len(same_cluster), random.randint(1, 3)))
            for tgt in cluster_follows:
                edges.add((node_id, tgt))

    # (C) The "Broadcast / Viral Meme Bot" Account (P010)
    # Notice: P010 receives follows from dozens of low-degree peripheral nodes (P060..P120),
    # but receives very few follows from core authorities P001..P008.
    # This demonstrates the key lesson: In-Degree is very high, but PageRank is moderate!
    bot_id = "P010"
    for peripheral_node in node_ids[50:]:
        if peripheral_node != bot_id and random.random() < 0.50:
            edges.add((peripheral_node, bot_id))

    # (D) Add random casual interactions to reach target edge count
    while len(edges) < target_edges:
        src = random.choice(node_ids)
        tgt = random.choice(node_ids)
        if src != tgt:
            edges.add((src, tgt))

    # Convert to DataFrame
    edge_records = []
    for src, tgt in sorted(edges):
        # Assign realistic interaction weight (e.g. 1.0 to 5.0)
        weight = round(random.uniform(1.0, 3.5), 1)
        edge_records.append({
            "source": src,
            "target": tgt,
            "source_name": node_dict[src]["name"],
            "target_name": node_dict[tgt]["name"],
            "relationship": "FOLLOWS",
            "weight": weight
        })

    df = pd.DataFrame(edge_records)
    df.to_csv(output_path, index=False)
    logger.info(f"Dataset generated with {num_nodes} nodes and {len(df)} edges saved to {output_path}")
    return df


def validate_social_network_dataset(df_or_path: Any) -> Dict[str, Any]:
    """
    Validates the dataset for:
    - Required columns ('source', 'target')
    - Missing or null values
    - Duplicate edges (source, target pairs)
    - Self-loops (source == target)
    - Minimum nodes (>= 100) and relationships (>= 300)

    Returns:
        Dict containing validation status, metrics, and error descriptions.
    """
    if isinstance(df_or_path, (str, Path)):
        df = pd.read_csv(df_or_path)
    elif isinstance(df_or_path, pd.DataFrame):
        df = df_or_path
    else:
        raise TypeError("df_or_path must be a file path or pandas DataFrame")

    errors = []
    warnings = []

    # Check required columns
    required_cols = ["source", "target"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {missing_cols}")

    # Check for null values
    null_counts = df[["source", "target"]].isnull().sum().to_dict() if not missing_cols else {}
    if any(count > 0 for count in null_counts.values()):
        errors.append(f"Null values found in columns: {null_counts}")

    # Check for empty strings
    empty_sources = (df["source"].astype(str).str.strip() == "").sum() if "source" in df else 0
    empty_targets = (df["target"].astype(str).str.strip() == "").sum() if "target" in df else 0
    if empty_sources > 0 or empty_targets > 0:
        errors.append(f"Empty strings found in source ({empty_sources}) or target ({empty_targets})")

    # Check for duplicate edges
    duplicate_count = df.duplicated(subset=["source", "target"]).sum() if not missing_cols else 0
    if duplicate_count > 0:
        errors.append(f"Found {duplicate_count} duplicate directed edges (source, target)")

    # Check for self-loops
    self_loops = (df["source"] == df["target"]).sum() if not missing_cols else 0
    if self_loops > 0:
        errors.append(f"Found {self_loops} self-loops where source == target")

    # Metrics
    unique_sources = set(df["source"].dropna().unique()) if "source" in df else set()
    unique_targets = set(df["target"].dropna().unique()) if "target" in df else set()
    all_nodes = unique_sources.union(unique_targets)
    total_nodes = len(all_nodes)
    total_edges = len(df)

    if total_nodes < 100:
        warnings.append(f"Dataset has {total_nodes} unique nodes, expected at least 100")
    if total_edges < 300:
        warnings.append(f"Dataset has {total_edges} edges, expected at least 300")

    is_valid = len(errors) == 0

    validation_result = {
        "is_valid": is_valid,
        "total_nodes": total_nodes,
        "total_edges": total_edges,
        "unique_sources": len(unique_sources),
        "unique_targets": len(unique_targets),
        "duplicate_edges": int(duplicate_count),
        "self_loops": int(self_loops),
        "errors": errors,
        "warnings": warnings
    }

    if is_valid:
        logger.info(f"Dataset validation PASSED: {total_nodes} nodes, {total_edges} edges, 0 duplicates, 0 self-loops.")
    else:
        logger.error(f"Dataset validation FAILED: {errors}")

    return validation_result


def load_dataset(filepath: Path = DATASET_PATH) -> pd.DataFrame:
    """
    Loads dataset from disk. If the dataset does not exist, generates it automatically.
    Validates integrity before returning.
    """
    if not filepath.exists():
        logger.info(f"Dataset not found at {filepath}. Generating new dataset...")
        df = generate_social_network_dataset(output_path=filepath)
    else:
        logger.info(f"Loading existing dataset from {filepath}...")
        df = pd.read_csv(filepath)

    validation = validate_social_network_dataset(df)
    if not validation["is_valid"]:
        raise ValueError(f"Dataset failed validation: {validation['errors']}")

    return df


if __name__ == "__main__":
    df = generate_social_network_dataset()
    res = validate_social_network_dataset(df)
    print("Validation Results:", res)

