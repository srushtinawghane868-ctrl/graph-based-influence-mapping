# Quality Assurance & Automated Test Report

**Execution Timestamp:** November 1, 2026  
**Test Framework:** `pytest` 9.1.1  
**Python Runtime:** Python 3.14.3 (win32)  
**Database Under Test:** Live Neo4j 5.26.0 DBMS + GDS 2.13.4 on `bolt://localhost:7687`  
**Overall Result:** **26 PASSED, 0 SKIPPED, 0 FAILED (100% PASS RATE)**

---

## 1. Test Execution Summary

```
============================= test session starts =============================
platform win32 -- Python 3.14.3, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Srushti Nawghane\OneDrive\Desktop\Graph-Based Influence Mapping

tests/test_analysis.py::TestCentralityAndRanking::test_graph_node_and_edge_counts PASSED      [  3%]
tests/test_analysis.py::TestCentralityAndRanking::test_pagerank_values_valid PASSED           [  7%]
tests/test_analysis.py::TestCentralityAndRanking::test_degree_centrality_non_negative PASSED  [ 11%]
tests/test_analysis.py::TestCentralityAndRanking::test_top_influencers_count_and_sorting PASSED [ 15%]
tests/test_analysis.py::TestCentralityAndRanking::test_rank_advantage_calculation PASSED      [ 19%]
tests/test_analysis.py::TestCentralityAndRanking::test_influence_dynamics_analysis PASSED     [ 23%]
tests/test_analysis.py::TestCSVExportAndVisualizations::test_csv_export_files PASSED          [ 26%]
tests/test_analysis.py::TestCSVExportAndVisualizations::test_visualization_generation PASSED  [ 30%]
tests/test_database.py::TestDatabaseConnection::test_database_connection_defaults PASSED     [ 34%]
tests/test_database.py::TestDatabaseConnection::test_connection_graceful_handling_when_offline PASSED [ 38%]
tests/test_database.py::TestDatabaseConnection::test_mock_successful_connection PASSED       [ 42%]
tests/test_database.py::TestDatabaseConnection::test_mock_gds_check PASSED                   [ 46%]
tests/test_database.py::TestGraphBuilderQueries::test_schema_creation_queries PASSED         [ 50%]
tests/test_database.py::TestGraphBuilderQueries::test_batch_import_query_generation PASSED   [ 53%]
tests/test_database.py::TestGDSPageRankProcedures::test_graph_projection_query PASSED         [ 57%]
tests/test_database.py::TestGDSPageRankProcedures::test_pagerank_write_execution PASSED       [ 61%]
tests/test_database.py::TestLiveNeo4jIntegration::test_live_connection_and_gds PASSED        [ 65%]
tests/test_dataset.py::TestDatasetPreparation::test_dataset_file_exists PASSED               [ 69%]
tests/test_dataset.py::TestDatasetPreparation::test_required_columns_present PASSED          [ 73%]
tests/test_dataset.py::TestDatasetPreparation::test_no_null_values PASSED                    [ 76%]
tests/test_dataset.py::TestDatasetPreparation::test_minimum_nodes_requirement PASSED         [ 80%]
tests/test_dataset.py::TestDatasetPreparation::test_minimum_relationships_requirement PASSED [ 84%]
tests/test_dataset.py::TestDatasetPreparation::test_no_duplicate_directed_edges PASSED        [ 88%]
tests/test_dataset.py::TestDatasetPreparation::test_no_self_loops PASSED                     [ 92%]
tests/test_dataset.py::TestDatasetPreparation::test_weights_are_positive_floats PASSED       [ 96%]
tests/test_dataset.py::TestDatasetPreparation::test_validation_function_detects_anomalies PASSED [100%]

============================= 26 passed in 16.34s =============================
```

---

## 2. Module Breakdown

### 2.1 Dataset Validation (`tests/test_dataset.py`) — 9 Tests
| Test Name | Description | Status |
|---|---|:---:|
| `test_dataset_file_exists` | Verifies `dataset/social_network.csv` exists and is non-empty | PASSED |
| `test_required_columns_present` | Checks required headers (`source`, `target`, `source_name`, `target_name`, `weight`) | PASSED |
| `test_no_null_values` | Verifies zero null or empty strings in edge endpoints | PASSED |
| `test_minimum_nodes_requirement` | Ensures unique node count $\ge 100$ (Actual: 120) | PASSED |
| `test_minimum_relationships_requirement` | Ensures directed edge count $\ge 300$ (Actual: 736) | PASSED |
| `test_no_duplicate_directed_edges` | Verifies no duplicate `(source, target)` directed pairs | PASSED |
| `test_no_self_loops` | Verifies no node follows itself (`source == target`) | PASSED |
| `test_weights_are_positive_floats` | Ensures all edge weights $> 0$ | PASSED |
| `test_validation_function_detects_anomalies` | Verifies validation engine flags corrupted test data | PASSED |

### 2.2 Database & GDS Integration (`tests/test_database.py`) — 9 Tests
| Test Name | Description | Status |
|---|---|:---:|
| `test_database_connection_defaults` | Validates default configuration attribute assignment | PASSED |
| `test_connection_graceful_handling_when_offline` | Ensures offline port returns handled boolean rather than crashing | PASSED |
| `test_mock_successful_connection` | Tests session verification logic | PASSED |
| `test_mock_gds_check` | Validates GDS procedure return verification | PASSED |
| `test_schema_creation_queries` | Checks `CREATE CONSTRAINT` and `CREATE INDEX` syntax | PASSED |
| `test_batch_import_query_generation` | Verifies parameterized UNWIND batches with MERGE | PASSED |
| `test_graph_projection_query` | Validates `gds.graph.project` parameters and return yields | PASSED |
| `test_pagerank_write_execution` | Verifies `gds.pageRank.write` procedure and return stats | PASSED |
| `test_live_connection_and_gds` | **Live Integration Test executed against real Neo4j DBMS** | **PASSED** |

### 2.3 Graph Analysis & Outputs (`tests/test_analysis.py`) — 8 Tests
| Test Name | Description | Status |
|---|---|:---:|
| `test_graph_node_and_edge_counts` | Verifies NetworkX graph matches dataset dimensions | PASSED |
| `test_pagerank_values_valid` | Validates PageRank scores are strictly positive | PASSED |
| `test_degree_centrality_non_negative` | Ensures in-degree and out-degree values are valid non-negative numbers | PASSED |
| `test_top_influencers_count_and_sorting` | Checks exact count (10) and descending PageRank ordering | PASSED |
| `test_rank_advantage_calculation` | Validates $\Delta R = \text{in\_degree\_rank} - \text{pagerank\_rank}$ | PASSED |
| `test_influence_dynamics_analysis` | Verifies Pearson and Spearman correlations are bounded in $[-1, 1]$ | PASSED |
| `test_csv_export_files` | Verifies generated CSV files exist with valid non-empty data | PASSED |
| `test_visualization_generation` | Verifies high-resolution PNG charts are generated and non-corrupt | PASSED |

---

## 3. Live Integration Verification Note

In previous runs when the database was not active, `test_live_connection_and_gds` was automatically skipped. Following the native provisioning of Neo4j 5.26.0 LTS on `E:\Neo4j`, the test executed directly against `bolt://localhost:7687`, verified connectivity, verified GDS version `2.13.4`, and **passed successfully without being skipped**.

