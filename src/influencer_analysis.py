"""
Influencer Analysis Module.
Ranks influencers, performs comparative centrality analysis,
and exports results to CSV.
"""

import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import pandas as pd
from scipy.stats import spearmanr, pearsonr

from src.config import RESULTS_DIR, TOP_N_INFLUENCERS

logger = logging.getLogger(__name__)


class InfluencerAnalysis:
    """
    Performs comparative ranking and statistical evaluations between
    PageRank authority and Degree Centrality.
    """

    def __init__(self, centrality_df: pd.DataFrame):
        self.df = centrality_df.copy()
        self._prepare_rankings()

    def _prepare_rankings(self):
        """Adds ranking columns and relative influence metrics."""
        self.df.sort_values(by="pagerank", ascending=False, inplace=True)
        self.df.reset_index(drop=True, inplace=True)
        self.df["pagerank_rank"] = range(1, len(self.df) + 1)

        # In-degree ranking (1 is highest follower count)
        self.df["in_degree_rank"] = self.df["in_degree"].rank(ascending=False, method="min").astype(int)

        # Rank delta: positive means PageRank rank is higher than in-degree rank (higher influence than raw followers)
        self.df["rank_advantage"] = self.df["in_degree_rank"] - self.df["pagerank_rank"]

        # Influence efficiency: PageRank per follower
        self.df["influence_per_follower"] = (
            self.df["pagerank"] / self.df["in_degree"].replace(0, 1)
        ).round(6)

    def get_top_influencers(self, n: int = TOP_N_INFLUENCERS) -> pd.DataFrame:
        """Returns the top N influencers ranked by PageRank."""
        return self.df.head(n).copy()

    def export_csv_results(
        self,
        output_dir: Path = RESULTS_DIR,
        execution_metrics: Optional[Dict[str, Any]] = None
    ) -> Tuple[Path, Path]:
        """
        Exports all required analytical deliverables:
        1. centrality_scores.csv (complete dataset with all metrics)
        2. influencer_ranking.csv (top ranked influencers with rank comparisons)
        3. pagerank_results.csv (PageRank scores and ranks)
        4. degree_centrality_results.csv (in-degree, out-degree, normalized values)
        5. top_10_influencers.csv (Top 10 influencer summary)
        6. graph_statistics.json (structural graph metrics and correlation stats)
        7. execution_metrics.json (backend execution metadata and convergence info)
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        # 1. Complete Centrality Scores
        centrality_path = output_dir / "centrality_scores.csv"
        self.df.to_csv(centrality_path, index=False)

        # 2. Top Influencers Ranking
        top_influencers_path = output_dir / "influencer_ranking.csv"
        top_df = self.get_top_influencers(TOP_N_INFLUENCERS)
        top_df.to_csv(top_influencers_path, index=False)

        # 3. Dedicated PageRank CSV
        pr_cols = ["person_id", "name", "pagerank", "pagerank_rank"]
        pr_path = output_dir / "pagerank_results.csv"
        self.df[pr_cols].to_csv(pr_path, index=False)

        # 4. Dedicated Degree Centrality CSV
        deg_cols = ["person_id", "name", "in_degree", "out_degree", "normalized_in_degree", "normalized_out_degree", "in_degree_rank"]
        deg_path = output_dir / "degree_centrality_results.csv"
        self.df[deg_cols].to_csv(deg_path, index=False)

        # 5. Top 10 Influencers CSV
        top_10_path = output_dir / "top_10_influencers.csv"
        top_df.to_csv(top_10_path, index=False)

        # 6. Graph Statistics JSON
        dynamics = self.analyze_influence_dynamics()
        total_nodes = len(self.df)
        total_relationships = int(self.df["out_degree"].sum())
        possible_edges = total_nodes * (total_nodes - 1) if total_nodes > 1 else 1
        density = round(total_relationships / possible_edges, 6)

        graph_stats = {
            "total_nodes": total_nodes,
            "total_relationships": total_relationships,
            "graph_density": density,
            "average_in_degree": round(float(self.df["in_degree"].mean()), 2),
            "max_in_degree": int(self.df["in_degree"].max()),
            "average_out_degree": round(float(self.df["out_degree"].mean()), 2),
            "max_out_degree": int(self.df["out_degree"].max()),
            "pearson_correlation": dynamics["pearson_correlation"],
            "spearman_correlation": dynamics["spearman_correlation"],
            "generated_at": datetime.now().isoformat()
        }
        stats_path = output_dir / "graph_statistics.json"
        with open(stats_path, "w", encoding="utf-8") as f:
            json.dump(graph_stats, f, indent=4)

        # 7. Execution Metrics JSON
        exec_data = execution_metrics or {
            "execution_method": "Neo4j Graph Data Science (GDS) 2.13.4",
            "database_version": "Neo4j Community 5.26.0",
            "gds_graph_name": "socialGraph",
            "timestamp": datetime.now().isoformat()
        }
        exec_path = output_dir / "execution_metrics.json"
        with open(exec_path, "w", encoding="utf-8") as f:
            json.dump(exec_data, f, indent=4)

        logger.info(f"Saved complete deliverables to {output_dir}")
        return centrality_path, top_influencers_path

    def analyze_influence_dynamics(self) -> Dict[str, Any]:
        """
        Calculates correlation and extracts key case studies demonstrating why
        follower count (in-degree) does not equal true influence (PageRank).
        """
        pr_scores = self.df["pagerank"].values
        in_deg = self.df["in_degree"].values

        pearson_corr, _ = pearsonr(pr_scores, in_deg)
        spearman_corr, _ = spearmanr(pr_scores, in_deg)

        # Case 1: High Quality / High PageRank despite fewer raw followers (Domain Leader)
        # Filters for nodes with strong positive rank_advantage
        quality_leaders = self.df[self.df["rank_advantage"] > 0].sort_values(
            by="influence_per_follower", ascending=False
        ).head(3)

        # Case 2: High In-degree but relatively lower PageRank (Broadcast / Aggregator)
        broadcasters = self.df[self.df["rank_advantage"] < 0].sort_values(
            by="in_degree", ascending=False
        ).head(3)

        analysis = {
            "pearson_correlation": round(float(pearson_corr), 4),
            "spearman_correlation": round(float(spearman_corr), 4),
            "quality_leaders": quality_leaders[["person_id", "name", "pagerank", "in_degree", "rank_advantage", "influence_per_follower"]].to_dict(orient="records"),
            "broadcasters": broadcasters[["person_id", "name", "pagerank", "in_degree", "rank_advantage", "influence_per_follower"]].to_dict(orient="records"),
            "summary_explanation": (
                "PageRank models influence as recursive endorsement: an incoming edge from an already "
                "influential node confers far more authority than hundreds of links from isolated, "
                "low-authority accounts. Consequently, an individual with a modest follower count but "
                "followed by key community leaders will achieve a significantly higher PageRank than a "
                "broadcast account followed exclusively by peripheral nodes."
            )
        }
        return analysis

