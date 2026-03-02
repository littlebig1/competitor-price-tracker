"""Data analysis and output generation."""

import logging
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

logger = logging.getLogger(__name__)


def build_dataframe(books: list[dict]) -> pd.DataFrame:
    """Convert list of book dicts to a clean DataFrame.

    Args:
        books: List of parsed book data dicts.

    Returns:
        Cleaned pandas DataFrame sorted by price.
    """
    df = pd.DataFrame(books)
    df = df.dropna(subset=["price_gbp"])
    df = df.sort_values("price_gbp", ascending=False).reset_index(drop=True)
    df.index += 1
    df.index.name = "rank"
    return df


def save_csv(df: pd.DataFrame, output_dir: str, filename: str) -> str:
    """Save DataFrame to CSV.

    Args:
        df: Data to save.
        output_dir: Directory for output files.
        filename: CSV filename.

    Returns:
        Full path to the saved file.
    """
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, filename)
    df.to_csv(path)
    logger.info("Saved CSV: %s (%d rows)", path, len(df))
    return path


def save_chart(df: pd.DataFrame, output_dir: str, filename: str) -> str:
    """Generate and save a price distribution chart.

    Args:
        df: Book pricing data.
        output_dir: Directory for output files.
        filename: Chart image filename.

    Returns:
        Full path to the saved chart.
    """
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, filename)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # Histogram
    axes[0].hist(df["price_gbp"], bins=20, color="#2196F3", edgecolor="white", alpha=0.9)
    axes[0].set_title("Price Distribution", fontsize=13, fontweight="bold")
    axes[0].set_xlabel("Price (GBP)")
    axes[0].set_ylabel("Number of Books")
    axes[0].axvline(df["price_gbp"].mean(), color="#FF5722", linestyle="--", label=f"Mean: £{df['price_gbp'].mean():.2f}")
    axes[0].axvline(df["price_gbp"].median(), color="#4CAF50", linestyle="--", label=f"Median: £{df['price_gbp'].median():.2f}")
    axes[0].legend()

    # Average price by rating
    if "rating" in df.columns and df["rating"].notna().any():
        rating_avg = df.groupby("rating")["price_gbp"].mean().sort_index()
        axes[1].bar(rating_avg.index, rating_avg.values, color="#FF9800", edgecolor="white")
        axes[1].set_title("Average Price by Star Rating", fontsize=13, fontweight="bold")
        axes[1].set_xlabel("Star Rating")
        axes[1].set_ylabel("Average Price (GBP)")
        axes[1].set_xticks(range(1, 6))
    else:
        axes[1].text(0.5, 0.5, "No rating data", ha="center", va="center", transform=axes[1].transAxes)

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved chart: %s", path)
    return path


def generate_report(df: pd.DataFrame, output_dir: str, filename: str) -> str:
    """Generate a text summary report.

    Args:
        df: Book pricing data.
        output_dir: Directory for output files.
        filename: Report filename.

    Returns:
        The report text.
    """
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, filename)

    total = len(df)
    in_stock = len(df[df["availability"] == "In stock"])
    avg_price = df["price_gbp"].mean()
    median_price = df["price_gbp"].median()
    min_price = df["price_gbp"].min()
    max_price = df["price_gbp"].max()
    std_price = df["price_gbp"].std()

    top5 = df.head(5)[["title", "price_gbp"]].to_string(index=False)
    bottom5 = df.tail(5)[["title", "price_gbp"]].to_string(index=False)

    report = f"""COMPETITOR PRICE TRACKING REPORT
{'=' * 40}

Data Source: books.toscrape.com
Total Products Scraped: {total}
In Stock: {in_stock} ({in_stock / total * 100:.1f}%)

PRICING SUMMARY
{'-' * 40}
  Average Price:  £{avg_price:.2f}
  Median Price:   £{median_price:.2f}
  Price Range:    £{min_price:.2f} – £{max_price:.2f}
  Std Deviation:  £{std_price:.2f}

TOP 5 MOST EXPENSIVE
{'-' * 40}
{top5}

TOP 5 CHEAPEST
{'-' * 40}
{bottom5}
"""

    if "rating" in df.columns and df["rating"].notna().any():
        rating_dist = df["rating"].value_counts().sort_index()
        report += f"\nRATING DISTRIBUTION\n{'-' * 40}\n"
        for stars, count in rating_dist.items():
            report += f"  {'★' * int(stars)}{'☆' * (5 - int(stars))}  ({int(stars)}/5): {count} books\n"

    Path(path).write_text(report)
    logger.info("Saved report: %s", path)
    return report
