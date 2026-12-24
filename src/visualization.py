"""
Visualization Module for Graph-Based Influence Mapping.
Generates publication-quality charts using Matplotlib and NetworkX:
1. Top 10 Influencers Bar Chart
2. Social Network Graph Visualization
3. Centrality Comparison (PageRank vs Followers)
4. Centrality Score Distributions
"""

import logging
from pathlib import Path
from typing import Optional
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import networkx as nx

from src.config import RESULTS_DIR

logger = logging.getLogger(__name__)

# Use a clean, modern aesthetic
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.size"] = 10


def plot_top_influencers(
    df: pd.DataFrame,
    output_path: Path = RESULTS_DIR / "top_10_influencers.png",
    top_n: int = 10
) -> Path:
    """
    Creates a styled horizontal bar chart of the Top N influencers ranked by PageRank.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    top_df = df.head(top_n).iloc[::-1]  # Reverse for ascending horizontal display

    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

    # Color palette gradient
    colors = plt.cm.plasma(np.linspace(0.2, 0.85, len(top_df)))

    bars = ax.barh(
        top_df["name"] + " (" + top_df["person_id"] + ")",
        top_df["pagerank"],
        color=colors,
        edgecolor="#1f2937",
        linewidth=0.8,
        height=0.65
    )

    # Add score annotations at the end of each bar
    max_val = top_df["pagerank"].max()
    for bar, (_, row) in zip(bars, top_df.iterrows()):
        width = bar.get_width()
        followers = int(row["in_degree"])
        ax.text(
            width + (max_val * 0.015),
            bar.get_y() + bar.get_height() / 2,
            f"{width:.5f} ({followers} followers)",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold",
            color="#111827"
        )

    ax.set_title(f"Top {top_n} Most Influential People by PageRank", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("PageRank Centrality Score", fontsize=11, fontweight="bold", labelpad=10)
    ax.set_ylabel("Network Member", fontsize=11, fontweight="bold")
    ax.set_xlim(0, max_val * 1.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)

    logger.info(f"Top influencers chart saved to {output_path}")
    return output_path


def plot_social_network_graph(
    G: nx.DiGraph,
    centrality_df: pd.DataFrame,
    output_path: Path = RESULTS_DIR / "social_network_graph.png",
    top_n_highlight: int = 5
) -> Path:
    """
    Renders the directed social network graph.
    - Node size scaled by PageRank score.
    - Top influencers highlighted in bright gold with red boundary.
    - Edges rendered with directional transparency.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 11), dpi=300)

    # Prepare lookup dicts
    pr_map = dict(zip(centrality_df["person_id"], centrality_df["pagerank"]))
    name_map = dict(zip(centrality_df["person_id"], centrality_df["name"]))

    top_influencer_ids = set(centrality_df.head(top_n_highlight)["person_id"])

    # Node positions using spring layout
    pos = nx.spring_layout(G, k=0.30, iterations=60, seed=42)

    # Calculate node sizes based on PageRank
    max_pr = max(pr_map.values()) if pr_map else 1.0
    node_sizes = [
        max(60, (pr_map.get(n, 0.0) / max_pr) * 1200)
        for n in G.nodes()
    ]

    # Node colors: gold for top influencers, steel blue for regular nodes
    node_colors = [
        "#f59e0b" if n in top_influencer_ids else "#60a5fa"
        for n in G.nodes()
    ]
    border_colors = [
        "#b45309" if n in top_influencer_ids else "#1e3a8a"
        for n in G.nodes()
    ]

    # Draw edges
    nx.draw_networkx_edges(
        G,
        pos,
        ax=ax,
        arrowstyle="->",
        arrowsize=7,
        edge_color="#cbd5e1",
        width=0.6,
        alpha=0.35,
        connectionstyle="arc3,rad=0.08"
    )

    # Draw nodes
    nx.draw_networkx_nodes(
        G,
        pos,
        ax=ax,
        node_size=node_sizes,
        node_color=node_colors,
        edgecolors=border_colors,
        linewidths=[2.2 if n in top_influencer_ids else 0.8 for n in G.nodes()],
        alpha=0.90
    )

    # Label top influencers
    labels = {
        n: f"{name_map.get(n, n)}\n(PR: {pr_map.get(n, 0):.4f})"
        for n in G.nodes()
        if n in top_influencer_ids
    }
    nx.draw_networkx_labels(
        G,
        pos,
        labels=labels,
        ax=ax,
        font_size=8,
        font_weight="bold",
        font_color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.2", facecolor="#ffffff", edgecolor="#f59e0b", alpha=0.9, linewidth=1)
    )

    ax.set_title(
        f"Social Network Influence Topology (Nodes Sized by PageRank)\n"
        f"Top {top_n_highlight} Influencers Highlighted in Amber",
        fontsize=14,
        fontweight="bold",
        pad=15
    )
    ax.axis("off")

    plt.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)

    logger.info(f"Social network graph visualization saved to {output_path}")
    return output_path


def plot_centrality_comparison(
    df: pd.DataFrame,
    output_path: Path = RESULTS_DIR / "centrality_comparison.png"
) -> Path:
    """
    Renders a scatter plot comparing In-Degree (Follower Count) with PageRank Centrality.
    Highlights key divergences (e.g. Broadcast nodes vs High-Quality Thought Leaders).
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 7), dpi=300)

    df = df.copy()
    if "rank_advantage" not in df.columns:
        pr_rank = df["pagerank"].rank(ascending=False, method="min")
        in_rank = df["in_degree"].rank(ascending=False, method="min")
        df["rank_advantage"] = in_rank - pr_rank

    x = df["in_degree"]
    y = df["pagerank"]
    bubble_size = np.clip(df["out_degree"] * 25 + 50, 40, 400)

    scatter = ax.scatter(
        x,
        y,
        s=bubble_size,
        c=df["rank_advantage"],
        cmap="coolwarm",
        alpha=0.75,
        edgecolors="#374151",
        linewidths=0.8
    )

    # Colorbar indicates rank advantage (Quality vs Quantity)
    cbar = plt.colorbar(scatter, ax=ax)
    cbar.set_label("Rank Advantage (In-Degree Rank − PageRank Rank)", fontsize=10, labelpad=10)

    # Trend line
    m, b = np.polyfit(x, y, 1)
    ax.plot(x, m * x + b, color="#ef4444", linestyle="--", linewidth=1.5, label=f"Trendline (Slope = {m:.5f})")

    # Annotate top 3 PageRank leaders
    top_leaders = df.sort_values(by="pagerank", ascending=False).head(3)
    for _, row in top_leaders.iterrows():
        ax.annotate(
            f"{row['name']}\n(PR: {row['pagerank']:.4f})",
            xy=(row["in_degree"], row["pagerank"]),
            xytext=(row["in_degree"] - 2, row["pagerank"] + (df["pagerank"].max() * 0.05)),
            arrowprops=dict(facecolor="#1e3a8a", arrowstyle="->", lw=1.2),
            fontsize=8,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#ffffff", edgecolor="#1e3a8a", alpha=0.85)
        )

    # Annotate broadcast / viral bot account if present
    broadcasters = df[df["rank_advantage"] < -5].sort_values(by="in_degree", ascending=False).head(1)
    for _, row in broadcasters.iterrows():
        ax.annotate(
            f"{row['name']} (High Followers, Lower PageRank)\nFollowers: {row['in_degree']}, PR: {row['pagerank']:.4f}",
            xy=(row["in_degree"], row["pagerank"]),
            xytext=(row["in_degree"] - 6, row["pagerank"] - (df["pagerank"].max() * 0.08)),
            arrowprops=dict(facecolor="#b91c1c", arrowstyle="->", lw=1.2),
            fontsize=8,
            fontweight="bold",
            color="#b91c1c",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#fff1f2", edgecolor="#b91c1c", alpha=0.9)
        )

    ax.set_title("Centrality Discrepancy: PageRank vs. Raw Follower Count (In-Degree)", fontsize=13, fontweight="bold", pad=15)
    ax.set_xlabel("In-Degree Centrality (Number of Direct Followers)", fontsize=11, fontweight="bold", labelpad=8)
    ax.set_ylabel("PageRank Centrality Score (Recursive Authority)", fontsize=11, fontweight="bold", labelpad=8)
    ax.legend(loc="upper left")

    plt.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)

    logger.info(f"Centrality comparison plot saved to {output_path}")
    return output_path


def plot_centrality_distributions(
    df: pd.DataFrame,
    output_path: Path = RESULTS_DIR / "centrality_distribution.png"
) -> Path:
    """
    Renders multi-panel distribution histograms for PageRank, In-Degree, and Out-Degree.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), dpi=300)

    # 1. PageRank Distribution
    axes[0].hist(df["pagerank"], bins=20, color="#6366f1", edgecolor="#312e81", alpha=0.85)
    axes[0].set_title("PageRank Distribution", fontweight="bold", fontsize=11)
    axes[0].set_xlabel("PageRank Score")
    axes[0].set_ylabel("Frequency (Node Count)")

    # 2. In-Degree Distribution
    axes[1].hist(df["in_degree"], bins=20, color="#06b6d4", edgecolor="#155e75", alpha=0.85)
    axes[1].set_title("In-Degree (Followers) Distribution", fontweight="bold", fontsize=11)
    axes[1].set_xlabel("Number of Followers")
    axes[1].set_ylabel("Frequency (Node Count)")

    # 3. Out-Degree Distribution
    axes[2].hist(df["out_degree"], bins=20, color="#10b981", edgecolor="#064e3b", alpha=0.85)
    axes[2].set_title("Out-Degree (Following) Distribution", fontweight="bold", fontsize=11)
    axes[2].set_xlabel("Number of Accounts Followed")
    axes[2].set_ylabel("Frequency (Node Count)")

    plt.suptitle("Network Centrality Metric Distributions", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)

    logger.info(f"Centrality distributions plot saved to {output_path}")
    return output_path


def plot_in_vs_out_degree(
    df: pd.DataFrame,
    output_path: Path = RESULTS_DIR / "in_vs_out_degree.png"
) -> Path:
    """
    Renders a scatter plot comparing In-Degree (followers) vs Out-Degree (following),
    color-coded by PageRank, with a diagonal balance reference line.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 7), dpi=300)

    scatter = ax.scatter(
        df["out_degree"],
        df["in_degree"],
        c=df["pagerank"],
        cmap="viridis",
        s=120,
        alpha=0.85,
        edgecolors="#1e293b",
        linewidths=0.8
    )

    cbar = plt.colorbar(scatter, ax=ax)
    cbar.set_label("PageRank Score (Influence)", fontsize=10, labelpad=10)

    # Reference line for balanced connectivity (In-Degree == Out-Degree)
    max_deg = max(df["out_degree"].max(), df["in_degree"].max()) + 5
    ax.plot([0, max_deg], [0, max_deg], "r--", alpha=0.6, label="Balanced Engagement (In == Out)")

    # Annotate top 3 PageRank accounts
    top_3 = df.sort_values(by="pagerank", ascending=False).head(3)
    for _, row in top_3.iterrows():
        ax.annotate(
            f"{row['name']}\n(PR: {row['pagerank']:.4f})",
            xy=(row["out_degree"], row["in_degree"]),
            xytext=(row["out_degree"] + 1, row["in_degree"] + 1.5),
            arrowprops=dict(facecolor="#0f172a", arrowstyle="->", lw=1.0),
            fontsize=8,
            fontweight="bold"
        )

    ax.set_title("In-Degree (Followers) vs. Out-Degree (Following)", fontsize=13, fontweight="bold", pad=15)
    ax.set_xlabel("Out-Degree Centrality (Accounts Followed)", fontsize=11, fontweight="bold")
    ax.set_ylabel("In-Degree Centrality (Follower Count)", fontsize=11, fontweight="bold")
    ax.legend(loc="upper left")

    plt.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)

    logger.info(f"In-degree vs Out-degree comparison plot saved to {output_path}")
    return output_path

