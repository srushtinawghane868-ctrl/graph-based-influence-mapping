# Graph-Based Influence Mapping Using Neo4j and PageRank

![Python Version](https://img.shields.io/badge/Python-3.11%2B-blue.svg)
![Neo4j](https://img.shields.io/badge/Neo4j-5.26.0%20LTS-008CC1.svg)
![GDS](https://img.shields.io/badge/GDS-2.13.4-orange.svg)
![Tests](https://img.shields.io/badge/Tests-26%20Passed%2C%200%20Failed-success.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

An end-to-end Graph Engineering and Network Analysis project that models social networks in **Neo4j 5.26.0**, projects in-memory graph topologies with **Neo4j Graph Data Science (GDS 2.13.4)**, and computes **PageRank** and **Degree Centrality** to identify authoritative influencers.

---

## 1. Project Overview

In traditional social media analytics, influence is often naively equated with follower count (In-Degree centrality). However, in real-world professional, research, and developer ecosystems:
- **High in-degree accounts** (e.g., meme aggregators, campus bots, newsletter hubs) may accumulate thousands of casual or low-authority followers without possessing substantive influence.
- **Thought leaders and domain experts** may have a moderate follower count, but their incoming endorsements originate from other high-authority leaders.

This project implements **Graph-Based Influence Mapping** to solve this problem by:
1. Ingesting directed social network interaction data into a live **Neo4j 5.26.0 DBMS** using idempotent Cypher queries (`MERGE`).
2. Constructing native in-memory graph projections using **Neo4j Graph Data Science (GDS 2.13.4)**.
3. Calculating **PageRank Centrality**, **In-Degree Centrality** (followers), and **Out-Degree Centrality** (following).
4. Persisting computed scores back into the graph database directly onto Person nodes (`p.pagerank`).
5. Statistically contrasting **recursive authority** against **superficial popularity**.
6. Producing publication-quality network graphs, distributions, and correlation charts.

---

## 2. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Graph Database** | Neo4j Community Server 5.26.0 LTS | Labeled property graph database storing nodes and relationships |
| **Graph Analytics Engine** | Neo4j Graph Data Science (GDS) 2.13.4 | High-performance in-memory graph projections and PageRank execution |
| **Java Runtime** | OpenJDK Eclipse Temurin 21.0.6 LTS | Certified JVM runtime powering Neo4j on Windows |
| **Query Language** | Cypher (CQL) | Schema enforcement, batch data loading, and graph traversals |
| **Application Layer** | Python 3.11+ (Python 3.14.3 tested) | Pipeline orchestration, data validation, and statistics |
| **Driver** | `neo4j` 6.4.1 (Official Python Driver) | Thread-safe connection pooling and transactional execution |
| **Data Processing** | `pandas`, `scipy`, `numpy` | Tabular manipulation, ranking deltas, and Pearson/Spearman correlation |
| **Visualization** | `matplotlib`, `networkx` | Topology visualization, bar charts, scatter plots, and distributions |
| **Testing** | `pytest` 9.1.1 | Unit, integration, and live database integration verification |

---

## 3. Project Architecture & Directory Structure

```
Graph-Based-Influence-Mapping/
│
├── dataset/
│   └── social_network.csv          # 120 unique nodes, 736 directed relationships
│
├── src/
│   ├── __init__.py
│   ├── config.py                   # Environment configuration, file paths, GDS parameters
│   ├── database.py                 # Neo4j driver connection pooling & GDS health checks
│   ├── data_loader.py              # Dataset generation, schema verification & validation
│   ├── graph_builder.py            # Cypher batch ingestion (UNWIND/MERGE) & counts verification
│   ├── centrality.py               # GDS in-memory projection & PageRank write execution
│   ├── influencer_analysis.py      # Ranking, rank advantage calculations & correlation metrics
│   └── visualization.py            # High-resolution Matplotlib visual plots
│
├── queries/
│   ├── import_data.cypher          # Constraints, indexes & parameterized UNWIND/MERGE queries
│   ├── verification.cypher         # Node/relationship verification & anomaly checks
│   ├── graph_projection.cypher     # gds.graph.project and gds.graph.drop procedures
│   ├── pagerank.cypher             # gds.pageRank.write and gds.pageRank.stream queries
│   └── centrality_analysis.cypher  # Browser visualization & influence-per-follower queries
│
├── results/
│   ├── influencer_ranking.csv      # Top 10 influencers with detailed metrics
│   ├── centrality_scores.csv       # Complete 120-node centrality dataset
│   ├── pagerank_results.csv        # Dedicated PageRank scores and rankings
│   ├── degree_centrality_results.csv # In-degree, out-degree, and normalized centralities
│   ├── top_10_influencers.csv      # Top 10 influencers export
│   ├── graph_statistics.json       # Graph density, average degrees, and correlations
│   ├── execution_metrics.json      # Live GDS execution telemetry and convergence info
│   ├── top_10_influencers.png      # Horizontal bar chart of top influencers
│   ├── social_network_graph.png    # Network graph topology sized by PageRank
│   ├── centrality_comparison.png   # PageRank vs In-Degree scatter plot with trendline
│   ├── centrality_distribution.png # Centrality metric histograms
│   └── in_vs_out_degree.png        # In-degree vs Out-degree engagement comparison
│
├── tests/
│   ├── __init__.py
│   ├── test_dataset.py             # Dataset schema, bounds, self-loop & duplicate tests (9 tests)
│   ├── test_database.py            # Connection tests, Cypher query mocks & live GDS test (9 tests)
│   └── test_analysis.py            # PageRank sum, rankings, exports & visualization tests (8 tests)
│
├── docs/
│   ├── IMPLEMENTATION_REPORT.md    # Comprehensive engineering & implementation documentation
│   ├── TEST_REPORT.md              # Detailed QA test report with 26 passing tests
│   └── NEO4J_VERIFICATION.md       # Evidence and verification of live Neo4j DBMS & GDS execution
│
├── screenshots/                    # Chart previews for documentation and reports
├── main.py                         # Master orchestration script
├── requirements.txt                # Project dependencies
├── .env                            # Active live Neo4j credentials
├── .env.example                    # Template for database credentials
├── .gitignore                      # Git exclusion rules
└── README.md                       # Comprehensive documentation
```

---

## 4. Mathematical Methodology

### 4.1 PageRank Formulation
PageRank models a random web surfer (or information disseminator) traversing a directed network with a probability $d$ (damping factor, typically $0.85$) of following an outgoing link and a probability $1 - d$ of jumping to any arbitrary node in the graph:

$$PR(u) = \frac{1 - d}{N} + d \sum_{v \in \mathcal{B}_u} \frac{PR(v)}{L(v)}$$

Where:
- $u$: Target person node.
- $\mathcal{B}_u$: Set of persons who follow $u$ (in-neighbors).
- $PR(v)$: PageRank score of follower $v$.
- $L(v)$: Total number of accounts $v$ follows (out-degree).
- $d$: Damping factor ($0.85$).
- $N$: Total number of nodes in the graph ($120$).

**Key Insight**: An incoming follow from a person with a high $PR(v)$ and a low out-degree $L(v)$ transfers substantial authority to $u$. Conversely, a follow from an account with low $PR$ or an account following hundreds of people transfers negligible authority.

### 4.2 Degree Centrality Metrics
- **In-Degree Centrality** ($C_{in}(u)$): Direct follower count. Measures local popularity:
  $$C_{in}(u) = |\{v \in V \mid (v, u) \in E\}|$$
- **Out-Degree Centrality** ($C_{out}(u)$): Number of accounts followed. Measures connectivity/activity:
  $$C_{out}(u) = |\{w \in V \mid (u, w) \in E\}|$$
- **Rank Advantage ($\Delta R$)**:
  $$\Delta R(u) = \text{Rank}_{in\_degree}(u) - \text{Rank}_{pagerank}(u)$$
  A positive rank advantage ($\Delta R > 0$) identifies **thought leaders** whose authority surpasses their raw follower count.

---

## 5. Dataset Specifications

The dataset represents an active tech and research ecosystem generated deterministically (`seed=42`) with scale-free preferential attachment and community clusters.

| Metric | Value | Requirement | Status |
|---|---|---|---|
| **Total Unique People** | 120 | $\ge 100$ | Passed |
| **Directed Follow Relationships** | 736 | $\ge 300$ | Passed |
| **Duplicate Directed Edges** | 0 | 0 | Passed |
| **Self-Loops (`source == target`)** | 0 | 0 | Passed |
| **Missing / Null Values** | 0 | 0 | Passed |

---

## 6. Neo4j & Graph Data Science (GDS) Configuration

The project runs natively on a local Neo4j Community 5.26.0 DBMS deployed to `E:\Neo4j` to prevent filling system drive `C:`.

### Connection Configuration (`.env`):
```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_local_password
NEO4J_DATABASE=neo4j
NEO4J_GDS_GRAPH_NAME=socialGraph
NEO4J_PAGERANK_DAMPING_FACTOR=0.85
NEO4J_PAGERANK_MAX_ITERATIONS=100
NEO4J_PAGERANK_TOLERANCE=0.00001
```

### Verified Live Endpoints:
- **Bolt Port**: `bolt://localhost:7687` (Active)
- **HTTP Query Interface**: `http://localhost:7474` (Active)
- **GDS Version**: `2.13.4` (Active)

---

## 7. How to Run the Project

### Step 1: Run the End-to-End Pipeline
```powershell
python main.py
```
This single command:
1. Validates the dataset (`dataset/social_network.csv`).
2. Connects to the live Neo4j database on `bolt://localhost:7687`.
3. Verifies schema constraints and indexes.
4. Batch-ingests all 120 nodes and 736 relationships.
5. Projects the in-memory GDS graph `socialGraph`.
6. Executes `gds.pageRank.write()` to persist `Person.pagerank`.
7. Queries Top 10 influencers directly using Cypher.
8. Computes rank correlation and discrepancies.
9. Exports all CSV and JSON reports into `results/`.
10. Generates 5 publication-grade visualization plots.

### Step 2: Run the Complete Test Suite
```powershell
python -m pytest tests/ -v
```
All **26 tests pass** with 0 failures and 0 skipped tests.

---

## 8. Empirical Results & Findings

### Top 10 Influencers from Live Neo4j Database

| PR Rank | Person ID | Name | Live Converged PageRank | Direct Followers | Follower Rank | Rank Delta ($\Delta R$) | Domain Specialization |
|:---:|:---:|:---|:---:|:---:|:---:|:---:|:---|
| **1** | `P002` | **Marcus Chen** | **12.81267** | 29 | 7 | **+6** | Distributed Systems |
| **2** | `P008` | **Fatima Schmidt** | **12.61547** | 37 | 2 | **0** | Data Engineering |
| **3** | `P003` | **Sarah Connor** | **10.83307** | 35 | 3 | **0** | Cybersecurity |
| **4** | `P004` | **Alex Morales** | **10.70938** | 30 | 6 | **+2** | Cloud Architecture |
| **5** | `P007` | **David Martin** | **10.33205** | 29 | 7 | **+2** | AI Research |
| **6** | `P005` | **Priya Rivera** | **10.32534** | 33 | 4 | **-2** | Product Design |
| **7** | `P001` | **Dr. Elena Vance** | **8.94601** | 32 | 5 | **-2** | AI Research Director |
| **8** | `P006` | **Maya O'Connor** | **7.91267** | 25 | 13 | **+5** | Software Engineering |
| **9** | `P010` | **Campus Buzz Bot** | **1.56558** | 49 | 1 | **-8** | Community News Aggregator |
| **10** | `P012` | **Zoe Verma** | **1.46976** | 24 | 14 | **+4** | Cybersecurity |

### Statistical Correlations
- **Pearson Correlation ($r$)**: `0.7463` (Strong linear association across the graph).
- **Spearman Rank Correlation ($\rho$)**: `0.9389` (High monotonic rank correlation).

### Why Highly Connected People Are Not Necessarily the Most Influential
- **Marcus Chen (`P002`)**: Has only 29 followers (Rank #7), but is **#1 in PageRank (12.81267)**. In our graph topology, Marcus is endorsed by the AI Research Director (`Dr. Elena Vance`), the Security Lead (`Sarah Connor`), and the Chief Data Architect (`Fatima Schmidt`). Under the PageRank formula, endorsements from high-PageRank nodes contribute substantial authority mass.
- **Campus Buzz Bot (`P010`)**: Has 49 followers (**#1 most followed account**), but drops to **#9 in PageRank (1.56558)**. The bot is followed almost exclusively by peripheral accounts who follow dozens of accounts. Because their individual authority is negligible, the transferred score is minimal.

---

## 9. Visualizations Gallery

All charts are saved at 300 DPI inside `results/` and `screenshots/`:

1. **`top_10_influencers.png`**:
   Styled horizontal bar chart detailing top 10 influencers, their PageRank score, and direct follower count.
2. **`social_network_graph.png`**:
   Directed network topology rendered with force-directed spring layout. Node sizes are scaled proportionally to PageRank, with top 5 influencers highlighted in amber with red borders.
3. **`centrality_comparison.png`**:
   Scatter plot of In-Degree vs. PageRank with regression trendline and color gradient representing rank advantage ($\Delta R$). Key case study nodes are callout-annotated.
4. **`centrality_distribution.png`**:
   Three-panel distribution histograms showing the frequency profiles of PageRank, In-Degree, and Out-Degree.
5. **`in_vs_out_degree.png`**:
   Scatter plot comparing accounts followed (Out-Degree) vs follower count (In-Degree), color-coded by PageRank, with a diagonal balance reference line.

---

## 10. Automated Test Results

Executed with `pytest` across all 26 test scenarios:
```
============================= 26 passed in 16.34s =============================
```
- **Dataset Tests (9/9 passed)**: Schema integrity, null checks, node/edge minimums, 0 duplicate edges, 0 self-loops.
- **Database & GDS Tests (9/9 passed)**: Connection, GDS procedure detection, schema constraints, parameterized UNWIND batches, GDS projection, GDS PageRank write, **and the live integration test `test_live_connection_and_gds` passed against the running database**.
- **Analysis & Outputs Tests (8/8 passed)**: Mathematical correctness, PageRank positivity, degree checks, CSV exports, JSON telemetry, and PNG chart generation.

---

## 11. Reports & Verification Files

Detailed engineering reports are available in `docs/`:
- [IMPLEMENTATION_REPORT.md](file:///c:/Users/Srushti%20Nawghane/OneDrive/Desktop/Graph-Based%20Influence%20Mapping/docs/IMPLEMENTATION_REPORT.md): Comprehensive implementation methodology and architecture.
- [TEST_REPORT.md](file:///c:/Users/Srushti%20Nawghane/OneDrive/Desktop/Graph-Based%20Influence%20Mapping/docs/TEST_REPORT.md): Complete test run logs and assertion breakdowns.
- [NEO4J_VERIFICATION.md](file:///c:/Users/Srushti%20Nawghane/OneDrive/Desktop/Graph-Based%20Influence%20Mapping/docs/NEO4J_VERIFICATION.md): Live Neo4j DBMS and GDS version verification with exact Cypher queries.

---

## 12. License
This project is open-source under the [MIT License](LICENSE).
