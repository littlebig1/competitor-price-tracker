# Competitor Price Tracker

**Scrape competitor prices and deliver clean CSV data.**

## The Problem

You need to monitor competitor pricing but manually checking websites is tedious, error-prone, and doesn't scale. You're copying numbers into spreadsheets by hand and missing price changes.

## The Solution

This tool automatically scrapes product listings, extracts pricing data, and delivers:
- A **clean CSV** ready for Excel or Google Sheets
- A **price analysis chart** showing distribution and trends
- A **summary report** with key statistics at a glance

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

That's it. Output files appear in `sample_output/`.

## Options

```
python main.py --help

Options:
  --pages N      Max pages to scrape (default: 50)
  --output DIR   Output directory (default: sample_output)
  --delay SECS   Delay between requests (default: 0.5)
  -v, --verbose  Enable debug logging
```

## Sample Output

After running, you'll find in `sample_output/`:

| File | Description |
|------|-------------|
| `books_pricing.csv` | Full dataset — 1,000 products with title, price, rating, stock status |
| `price_distribution.png` | Price histogram + average price by rating chart |
| `summary_report.txt` | Key stats: mean, median, range, top/bottom products |

## What Gets Extracted

For each product:
- **Title** — Full product name
- **Price** — Numeric value in GBP
- **Star Rating** — 1 to 5 stars
- **Availability** — In stock / Out of stock
- **URL** — Direct link to the product page

## How It Works

1. Fetches catalogue pages with polite rate limiting (0.5s between requests)
2. Parses HTML to extract structured product data
3. Cleans and validates data using pandas
4. Generates CSV export, analysis chart, and summary report

## Tech Stack

- **Python 3.10+**
- **httpx** — Modern async HTTP client
- **BeautifulSoup4** — HTML parsing
- **pandas** — Data cleaning and analysis
- **matplotlib** — Chart generation
- **rich** — Terminal output formatting

## Adapting for Your Use Case

This demo scrapes [books.toscrape.com](https://books.toscrape.com) (a legal scraping sandbox). To adapt for a real competitor:

1. Update `config.py` with the target URL
2. Modify `scraper/parser.py` to match the site's HTML structure
3. Adjust field names in `scraper/analysis.py`

The architecture stays the same — fetch, parse, analyze, export.

## License

MIT
