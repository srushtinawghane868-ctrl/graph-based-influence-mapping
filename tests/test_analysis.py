"""
Unit and Integration Tests for Graph Analytics, Influencer Ranking, and Visualizations.
Verifies centrality calculations, influencer ranking algorithms, CSV exports,
and Matplotlib chart generation.
"""

import pytest
import pandas as pd
from pathlib import Path

from src.config import DATASET_PATH, RESULTS_DIR, TOP_N_INFLUENCERS
from src.data_loader import load_dataset
from src.graph_builder import GraphBuilder
from src.centrality import CentralityAnalyzer
from src.influencer_analysis import InfluencerAnalysis
from src.visualization import (
    plot_top_influencers,
    plot_social_network_graph,
    plot_centrality_comparison,
    plot_centrality_distributions
)


@pytest.fixture(scope="module")
def graph_and_centrality():
    """Loads dataset, builds graph, and calculates centrality scores."""
    df = load_dataset(DATASET_PATH)
    G = GraphBuilder.build_networkx_graph(df)
    centrality_df = CentralityAnalyzer.compute_local_centrality(G)
    return G, centrality_df


@pytest.fixture(scope="module")
def prepared_analysis(tmp_path_factory):
    df = load_dataset(DATASET_PATH)
    G = GraphBuilder.build_networkx_graph(df)
    centrality_df = CentralityAnalyzer.compute_local_centrality(G)
    analysis = InfluencerAnalysis(centrality_df)
    temp_dir = tmp_path_factory.mktemp("test_results")
    return G, analysis, temp_dir


class TestCentralityAndRanking:
    """Verifies centrality calculations and influencer ranking algorithms."""

    def test_graph_node_and_edge_counts(self, graph_and_centrality):
        G, _ = graph_and_centrality
        assert G.number_of_nodes() >= 100, "Graph has fewer than 100 nodes"
        assert G.number_of_edges() >= 300, "Graph has fewer than 300 edges"

    def test_pagerank_values_valid(self, graph_and_centrality):
        _, df = graph_and_centrality
        assert "pagerank" in df.columns
        assert (df["pagerank"] > 0).all(), "All PageRank scores must be strictly positive"
        assert pytest.approx(df["pagerank"].sum(), rel=1e-3) == 1.0, "PageRank sum across graph must equal 1.0"

    def test_degree_centrality_non_negative(self, graph_and_centrality):
        _, df = graph_and_centrality
        assert (df["in_degree"] >= 0).all(), "In-degree cannot be negative"
        assert (df["out_degree"] >= 0).all(), "Out-degree cannot be negative"
        assert (df["normalized_in_degree"] >= 0.0).all() and (df["normalized_in_degree"] <= 1.0).all()

    def test_top_influencers_count_and_sorting(self, graph_and_centrality):
        _, df = graph_and_centrality
        analysis = InfluencerAnalysis(df)
        top_10 = analysis.get_top_influencers(TOP_N_INFLUENCERS)

        assert len(top_10) == TOP_N_INFLUENCERS
        # Check monotonic descending order of PageRank
        pr_scores = top_10["pagerank"].tolist()
        assert pr_scores == sorted(pr_scores, reverse=True), "Top influencers must be sorted descending by PageRank"

    def test_rank_advantage_calculation(self, graph_and_centrality):
        _, df = graph_and_centrality
        analysis = InfluencerAnalysis(df)
        ranked = analysis.df

        assert "pagerank_rank" in ranked.columns
        assert "in_degree_rank" in ranked.columns
        assert "rank_advantage" in ranked.columns

        # Verify rank advantage = in_degree_rank - pagerank_rank
        computed = ranked["in_degree_rank"] - ranked["pagerank_rank"]
        assert (ranked["rank_advantage"] == computed).all()

    def test_influence_dynamics_analysis(self, graph_and_centrality):
        _, df = graph_and_centrality
        analysis = InfluencerAnalysis(df)
        dynamics = analysis.analyze_influence_dynamics()

        assert -1.0 <= dynamics["pearson_correlation"] <= 1.0
        assert -1.0 <= dynamics["spearman_correlation"] <= 1.0
        assert len(dynamics["quality_leaders"]) > 0
        assert "summary_explanation" in dynamics


class TestCSVExportAndVisualizations:
    """Verifies file export and chart generation."""

    def test_csv_export_files(self, prepared_analysis):
        _, analysis, temp_dir = prepared_analysis
        cent_path, top_path = analysis.export_csv_results(temp_dir)

        assert cent_path.exists() and cent_path.stat().st_size > 0
        assert top_path.exists() and top_path.stat().st_size > 0

        # Validate headers in exported files
        df_cent = pd.read_csv(cent_path)
        df_top = pd.read_csv(top_path)
        assert "pagerank" in df_cent.columns and "in_degree" in df_cent.columns
        assert len(df_top) == TOP_N_INFLUENCERS

    def test_visualization_generation(self, prepared_analysis):
        G, analysis, temp_dir = prepared_analysis
        ranked_df = analysis.df

        p1 = plot_top_influencers(ranked_df, temp_dir / "test_top_10.png")
        assert p1.exists() and p1.stat().st_size > 1000

        p2 = plot_social_network_graph(G, ranked_df, temp_dir / "test_graph.png")
        assert p2.exists() and p2.stat().st_size > 1000

        p3 = plot_centrality_comparison(ranked_df, temp_dir / "test_comparison.png")
        assert p3.exists() and p3.stat().st_size > 1000

        p4 = plot_centrality_distributions(ranked_df, temp_dir / "test_dist.png")
        assert p4.exists() and p4.stat().st_size > 1000
