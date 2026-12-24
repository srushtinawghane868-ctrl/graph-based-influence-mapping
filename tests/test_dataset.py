"""
Unit and Integration Tests for Dataset Preparation and Validation.
Verifies dataset structure, schema integrity, constraints, and statistical bounds.
"""

import pytest
import pandas as pd
from pathlib import Path

from src.config import DATASET_PATH
from src.data_loader import (
    load_dataset,
    generate_social_network_dataset,
    validate_social_network_dataset
)


@pytest.fixture(scope="module")
def dataset() -> pd.DataFrame:
    """Fixture that loads or generates the dataset."""
    return load_dataset(DATASET_PATH)


class TestDatasetPreparation:
    """Test suite verifying Dataset integrity as required by Task 1."""

    def test_dataset_file_exists(self):
        """Verifies that social_network.csv exists on disk."""
        assert DATASET_PATH.exists(), f"Dataset file not found at {DATASET_PATH}"
        assert DATASET_PATH.stat().st_size > 0, "Dataset file is empty"

    def test_required_columns_present(self, dataset: pd.DataFrame):
        """Ensures 'source', 'target', and metadata columns exist."""
        required_columns = ["source", "target", "source_name", "target_name", "relationship", "weight"]
        for col in required_columns:
            assert col in dataset.columns, f"Required column '{col}' is missing from dataset"

    def test_no_null_values(self, dataset: pd.DataFrame):
        """Ensures zero null or missing values in source and target."""
        assert dataset["source"].isnull().sum() == 0, "Null values found in 'source' column"
        assert dataset["target"].isnull().sum() == 0, "Null values found in 'target' column"
        assert (dataset["source"].astype(str).str.strip() == "").sum() == 0, "Empty strings in 'source'"
        assert (dataset["target"].astype(str).str.strip() == "").sum() == 0, "Empty strings in 'target'"

    def test_minimum_nodes_requirement(self, dataset: pd.DataFrame):
        """Verifies dataset meets the minimum requirement of at least 100 people."""
        unique_nodes = set(dataset["source"].unique()).union(set(dataset["target"].unique()))
        assert len(unique_nodes) >= 100, f"Expected at least 100 unique people, found {len(unique_nodes)}"

    def test_minimum_relationships_requirement(self, dataset: pd.DataFrame):
        """Verifies dataset meets the minimum requirement of at least 300 directed relationships."""
        assert len(dataset) >= 300, f"Expected at least 300 directed relationships, found {len(dataset)}"

    def test_no_duplicate_directed_edges(self, dataset: pd.DataFrame):
        """Verifies that no identical directed edge (source -> target) occurs twice."""
        duplicates = dataset.duplicated(subset=["source", "target"]).sum()
        assert duplicates == 0, f"Found {duplicates} duplicate directed edges in dataset"

    def test_no_self_loops(self, dataset: pd.DataFrame):
        """Verifies that no node follows itself (source != target)."""
        self_loops = (dataset["source"] == dataset["target"]).sum()
        assert self_loops == 0, f"Found {self_loops} self-loops where source == target"

    def test_weights_are_positive_floats(self, dataset: pd.DataFrame):
        """Verifies interaction weights are valid positive numbers."""
        assert (dataset["weight"] > 0).all(), "Found non-positive interaction weights"

    def test_validation_function_detects_anomalies(self, tmp_path: Path):
        """Tests that validate_social_network_dataset correctly flags bad data."""
        # Bad data with self-loop and duplicate edge
        bad_df = pd.DataFrame([
            {"source": "P001", "target": "P001", "weight": 1.0},  # Self loop
            {"source": "P001", "target": "P002", "weight": 1.0},
            {"source": "P001", "target": "P002", "weight": 2.0},  # Duplicate edge
        ])
        result = validate_social_network_dataset(bad_df)
        assert result["is_valid"] is False
        assert result["self_loops"] == 1
        assert result["duplicate_edges"] == 1
        assert len(result["errors"]) > 0
