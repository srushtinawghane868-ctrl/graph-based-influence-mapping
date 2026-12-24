"""
Main Pipeline Execution Script.
Coordinates Dataset Loading, Neo4j Database Ingestion, GDS PageRank Centrality,
Influencer Ranking, Visualization, and Result Export.
"""

import argparse
import sys
import logging
from pathlib import Path
import pandas as pd

from src.config import (
    DATASET_PATH,
    RESULTS_DIR,
    NEO4J_URI,
    NEO4J_USER,
    NEO4J_PASSWORD,
    NEO4J_DATABASE,
    GDS_GRAPH_NAME,
    TOP_N_INFLUENCERS
)
from src.data_loader import load_dataset, generate_social_network_dataset, validate_social_network_dataset
from src.database import Neo4jConnection
from src.graph_builder import GraphBuilder
from src.centrality import CentralityAnalyzer
from src.influencer_analysis import InfluencerAnalysis
from src.visualization import (
    plot_top_influencers,
    plot_social_network_graph,
    plot_centrality_comparison,
    plot_centrality_distributions,
    plot_in_vs_out_degree
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("MainPipeline")


def run_pipeline(force_offline: bool = False, regenerate_data: bool = False):
    """
    Executes the end-to-end Graph-Based Influence Mapping workflow.
    """
    print("\n" + "=" * 80)
    print("      GRAPH-BASED INFLUENCE MAPPING USING NEO4J AND PAGERANK")
    print("=" * 80 + "\n")

    # --------------------------------------------------------------------------
    # STEP 1: DATASET PREPARATION & VALIDATION
    # --------------------------------------------------------------------------
    print("[1/5] DATASET PREPARATION & VALIDATION")
    print("-" * 50)
    if regenerate_data or not DATASET_PATH.exists():
        logger.info(f"Generating realistic social network dataset at {DATASET_PATH}...")
        df_dataset = generate_social_network_dataset(output_path=DATASET_PATH)
    else:
        logger.info(f"Loading existing dataset from {DATASET_PATH}...")
        df_dataset = load_dataset(DATASET_PATH)

    val_res = validate_social_network_dataset(df_dataset)
    print(f"  • Total Directed Relationships : {val_res['total_edges']}")
    print(f"  • Unique Nodes Involved        : {val_res['total_nodes']}")
    print(f"  • Duplicate Edges              : {val_res['duplicate_edges']}")
    print(f"  • Self-Loops                   : {val_res['self_loops']}")
    print(f"  • Validation Status            : {'PASSED [OK]' if val_res['is_valid'] else 'FAILED'}\n")

    if not val_res["is_valid"]:
        logger.error(f"Dataset validation failed: {val_res['errors']}")
        sys.exit(1)

    # --------------------------------------------------------------------------
    # STEP 2: NEO4J CONNECTIVITY & DATABASE INTEGRATION
    # --------------------------------------------------------------------------
    print("[2/5] NEO4J DATABASE & GDS VERIFICATION")
    print("-" * 50)

    neo4j_online = False
    gds_available = False
    db_conn = None

    if not force_offline:
        db_conn = Neo4jConnection(
            uri=NEO4J_URI,
            user=NEO4J_USER,
            password=NEO4J_PASSWORD,
            database=NEO4J_DATABASE
        )
        is_connected, conn_msg = db_conn.test_connection()
        if is_connected:
            neo4j_online = True
            print(f"  • Neo4j Status   : ONLINE ({NEO4J_URI})")
            has_gds, gds_msg = db_conn.check_gds_installed()
            if has_gds:
                gds_available = True
                print(f"  • GDS Status     : AVAILABLE ({gds_msg})")
            else:
                print(f"  • GDS Status     : UNAVAILABLE ({gds_msg})")
        else:
            print(f"  • Neo4j Status   : OFFLINE ({conn_msg})")
            print("    [NOTE] Neo4j instance is not currently active on port 7687.")
            print("    Switching to in-memory mathematical execution for continuous validation.\n")
    else:
        print("  • Execution Mode : Forced Offline (In-Memory Engine)\n")

    # --------------------------------------------------------------------------
    # STEP 3: GRAPH INGESTION & CENTRALITY CALCULATION
    # --------------------------------------------------------------------------
    print("[3/5] CENTRALITY ANALYSIS & PAGERANK EXECUTION")
    print("-" * 50)

    # In-memory graph representation for analysis and plotting
    G = GraphBuilder.build_networkx_graph(df_dataset)

    if neo4j_online and gds_available:
        print("  • Ingesting nodes and relationships into Neo4j...")
        builder = GraphBuilder(db_conn)
        import_metrics = builder.import_dataframe(df_dataset)
        print(f"    - Nodes in DB          : {import_metrics['node_count']}")
        print(f"    - Relationships in DB  : {import_metrics['relationship_count']}")
        print(f"    - Ingestion Time       : {import_metrics['elapsed_seconds']}s")

        print(f"  • Creating in-memory GDS projection '{GDS_GRAPH_NAME}'...")
        analyzer = CentralityAnalyzer(db_conn)
        proj_stats = analyzer.project_graph(GDS_GRAPH_NAME)

        print("  • Running GDS PageRank algorithm and writing scores to nodes...")
        pr_stats = analyzer.run_pagerank_write(GDS_GRAPH_NAME)
        print(f"    - Properties Written   : {pr_stats['node_properties_written']}")
        print(f"    - Iterations Converged : {pr_stats['ran_iterations']} (Converged: {pr_stats['did_converge']})")
        print(f"    - Compute Duration     : {pr_stats['compute_millis']} ms")

        print("  • Fetching calculated centralities from Neo4j...")
        centrality_df = analyzer.fetch_neo4j_centrality_dataframe()

        # Direct Cypher verification query for top 10
        top_cypher_query = """
        MATCH (p:Person)
        WHERE p.pagerank IS NOT NULL
        RETURN p.id AS person_id, p.name AS name, round(p.pagerank, 5) AS pagerank
        ORDER BY p.pagerank DESC
        LIMIT 10;
        """
        cypher_top10 = db_conn.execute_query(top_cypher_query)
        print("  • Direct Neo4j Cypher Query Verification:")
        for rank, row in enumerate(cypher_top10, start=1):
            print(f"    {rank:2d}. {row['name']} ({row['person_id']}): PageRank = {row['pagerank']}")

        execution_metrics = {
            "execution_method": "Neo4j Graph Data Science (GDS) 2.13.4",
            "database_version": "Neo4j Community 5.26.0",
            "bolt_uri": NEO4J_URI,
            "database_name": NEO4J_DATABASE,
            "graph_projection_name": GDS_GRAPH_NAME,
            "nodes_in_database": import_metrics["node_count"],
            "relationships_in_database": import_metrics["relationship_count"],
            "import_seconds": import_metrics["elapsed_seconds"],
            "gds_ran_iterations": pr_stats["ran_iterations"],
            "gds_did_converge": pr_stats["did_converge"],
            "gds_compute_millis": pr_stats["compute_millis"]
        }
    else:
        print("  • Calculating PageRank, In-Degree, and Out-Degree using mathematical graph engine...")
        centrality_df = CentralityAnalyzer.compute_local_centrality(G)
        print(f"    - Successfully computed centralities for {len(centrality_df)} nodes.")
        execution_metrics = {
            "execution_method": "In-Memory Mathematical Graph Engine (Fallback)",
            "database_status": "OFFLINE"
        }

    # --------------------------------------------------------------------------
    # STEP 4: INFLUENCER IDENTIFICATION & COMPARATIVE ANALYSIS
    # --------------------------------------------------------------------------
    print("\n[4/5] INFLUENCER IDENTIFICATION & RANKING")
    print("-" * 50)

    analysis_engine = InfluencerAnalysis(centrality_df)
    top_10 = analysis_engine.get_top_influencers(TOP_N_INFLUENCERS)
    dynamics = analysis_engine.analyze_influence_dynamics()

    # Format Top 10 table
    display_cols = ["pagerank_rank", "person_id", "name", "pagerank", "in_degree", "in_degree_rank", "rank_advantage"]
    table_data = top_10[display_cols].copy()
    table_data["pagerank"] = table_data["pagerank"].round(5)
    table_data.columns = ["PR Rank", "ID", "Name", "PageRank", "Followers", "Follower Rank", "Rank Delta"]
    print(table_data.to_string(index=False))

    print(f"\n  • Correlation Metrics:")
    print(f"    - Pearson Correlation  (Linear association) : {dynamics['pearson_correlation']}")
    print(f"    - Spearman Correlation (Rank association)   : {dynamics['spearman_correlation']}")

    print("\n  • Key Influence Discrepancies:")
    print("    [Domain Authority Case]:")
    for leader in dynamics["quality_leaders"]:
        print(f"      - {leader['name']} ({leader['person_id']}): Rank #{leader['rank_advantage']} advantage over raw follower rank! (PR: {leader['pagerank']:.5f}, Followers: {leader['in_degree']})")

    if dynamics["broadcasters"]:
        print("    [Broadcast / Aggregator Case]:")
        for bc in dynamics["broadcasters"]:
            print(f"      - {bc['name']} ({bc['person_id']}): High raw followers ({bc['in_degree']}), but lower PageRank rank ({bc['rank_advantage']} deficit) due to low-authority endorsements.")

    # Export CSVs and JSONs
    cent_csv, top_csv = analysis_engine.export_csv_results(RESULTS_DIR, execution_metrics=execution_metrics)
    print(f"\n  • Exported Centrality Scores CSV    : {cent_csv}")
    print(f"  • Exported Top Influencers CSV      : {top_csv}")
    print(f"  • Exported PageRank Results CSV     : {RESULTS_DIR / 'pagerank_results.csv'}")
    print(f"  • Exported Degree Centrality CSV    : {RESULTS_DIR / 'degree_centrality_results.csv'}")
    print(f"  • Exported Top 10 Influencers CSV   : {RESULTS_DIR / 'top_10_influencers.csv'}")
    print(f"  • Exported Graph Statistics JSON    : {RESULTS_DIR / 'graph_statistics.json'}")
    print(f"  • Exported Execution Metrics JSON   : {RESULTS_DIR / 'execution_metrics.json'}")

    # --------------------------------------------------------------------------
    # STEP 5: VISUALIZATIONS GENERATION
    # --------------------------------------------------------------------------
    print("\n[5/5] GENERATING CHARTS & VISUALIZATIONS")
    print("-" * 50)

    ranked_df = analysis_engine.df
    p1 = plot_top_influencers(ranked_df, RESULTS_DIR / "top_10_influencers.png")
    print(f"  • Top 10 Influencers Bar Chart      : {p1}")

    p2 = plot_social_network_graph(G, ranked_df, RESULTS_DIR / "social_network_graph.png")
    print(f"  • Social Network Graph Topology     : {p2}")

    p3 = plot_centrality_comparison(ranked_df, RESULTS_DIR / "centrality_comparison.png")
    print(f"  • Centrality Comparison Plot        : {p3}")

    p4 = plot_centrality_distributions(ranked_df, RESULTS_DIR / "centrality_distribution.png")
    print(f"  • Centrality Metric Distribution    : {p4}")

    p5 = plot_in_vs_out_degree(ranked_df, RESULTS_DIR / "in_vs_out_degree.png")
    print(f"  • In-Degree vs Out-Degree Plot      : {p5}")

    print("\n" + "=" * 80)
    print("      EXECUTION PIPELINE FINISHED SUCCESSFULLY")
    print("=" * 80 + "\n")

    if not neo4j_online:
        print(">>> NOTICE REGARDING LIVE NEO4J DATABASE:")
        print("    To run against your live Neo4j instance:")
        print("    1. Start Neo4j Desktop or launch Neo4j service (listening on port 7687).")
        print("    2. Copy .env.example to .env and configure your password.")
        print("    3. Ensure the 'Graph Data Science (GDS)' plugin is enabled.")
        print("    4. Re-run: python main.py\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Graph-Based Influence Mapping using Neo4j and PageRank")
    parser.add_argument("--offline", action="store_true", help="Force offline in-memory execution without contacting Neo4j")
    parser.add_argument("--regenerate", action="store_true", help="Regenerate the social network dataset")
    args = parser.parse_args()

    run_pipeline(force_offline=args.offline, regenerate_data=args.regenerate)
