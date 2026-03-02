#!/usr/bin/env python3
"""Competitor Price Tracker — Scrape competitor prices and deliver clean CSV data.

Scrapes books.toscrape.com (a legal scraping sandbox) to demonstrate
automated price monitoring. Outputs a clean CSV, price analysis chart,
and summary report.
"""

import argparse
import asyncio
import logging
import sys

from rich.console import Console
from rich.logging import RichHandler
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

import config
from scraper.analysis import build_dataframe, generate_report, save_chart, save_csv
from scraper.fetcher import scrape_all_pages
from scraper.parser import parse_page

console = Console()


def setup_logging(verbose: bool = False) -> None:
    """Configure logging with rich handler."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[RichHandler(console=console, rich_tracebacks=True, show_time=False)],
    )


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Scrape competitor prices and generate analysis reports.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example: python main.py --pages 10 --output results/",
    )
    parser.add_argument(
        "--pages", type=int, default=config.MAX_PAGES,
        help=f"Maximum pages to scrape (default: {config.MAX_PAGES})",
    )
    parser.add_argument(
        "--output", type=str, default=config.OUTPUT_DIR,
        help=f"Output directory (default: {config.OUTPUT_DIR})",
    )
    parser.add_argument(
        "--delay", type=float, default=config.REQUEST_DELAY,
        help=f"Delay between requests in seconds (default: {config.REQUEST_DELAY})",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Enable debug logging",
    )
    return parser.parse_args()


async def run(args: argparse.Namespace) -> None:
    """Main scraping and analysis pipeline."""
    logger = logging.getLogger(__name__)

    console.rule("[bold blue]Competitor Price Tracker[/bold blue]")
    console.print(f"Target: [cyan]{config.BASE_URL}[/cyan]")
    console.print(f"Max pages: [cyan]{args.pages}[/cyan]")
    console.print()

    # Step 1: Scrape pages
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Scraping pages...", total=None)
        html_pages = await scrape_all_pages(
            base_url=config.BASE_URL,
            max_pages=args.pages,
            delay=args.delay,
        )
        progress.update(task, description=f"Scraped {len(html_pages)} pages")

    if not html_pages:
        console.print("[red]No pages scraped. Check your connection.[/red]")
        sys.exit(1)

    # Step 2: Parse all books
    all_books: list[dict] = []
    for html in html_pages:
        all_books.extend(parse_page(html, config.BASE_URL))

    console.print(f"Parsed [green]{len(all_books)}[/green] books from {len(html_pages)} pages\n")

    if not all_books:
        console.print("[red]No books parsed. Site structure may have changed.[/red]")
        sys.exit(1)

    # Step 3: Build DataFrame and analyze
    df = build_dataframe(all_books)

    # Step 4: Save outputs
    csv_path = save_csv(df, args.output, config.CSV_FILENAME)
    chart_path = save_chart(df, args.output, config.CHART_FILENAME)
    report_text = generate_report(df, args.output, config.REPORT_FILENAME)

    # Step 5: Display results
    console.print(report_text)

    # Show top 10 in a rich table
    table = Table(title="Top 10 Most Expensive Books", show_lines=True)
    table.add_column("Rank", style="bold", width=5)
    table.add_column("Title", style="cyan", max_width=50)
    table.add_column("Price", style="green", justify="right")
    table.add_column("Rating", justify="center")
    table.add_column("Stock", justify="center")

    for idx, row in df.head(10).iterrows():
        stars = "★" * int(row["rating"]) if pd.notna(row["rating"]) else "—"
        stock_style = "green" if row["availability"] == "In stock" else "red"
        table.add_row(
            str(idx),
            row["title"][:50],
            f"£{row['price_gbp']:.2f}",
            stars,
            f"[{stock_style}]{row['availability']}[/{stock_style}]",
        )

    console.print(table)
    console.print()
    console.rule("[bold green]Output Files[/bold green]")
    console.print(f"  CSV:    [cyan]{csv_path}[/cyan]")
    console.print(f"  Chart:  [cyan]{chart_path}[/cyan]")
    console.print(f"  Report: [cyan]{args.output}/{config.REPORT_FILENAME}[/cyan]")


def main() -> None:
    """Entry point."""
    # Import here to avoid circular import with pd in run()
    args = parse_args()
    setup_logging(args.verbose)
    asyncio.run(run(args))


if __name__ == "__main__":
    import pandas as pd
    main()
