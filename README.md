# Competitor Price Tracker

**Scrape competitor prices and deliver clean CSV data.**

## The Problem

You need to monitor competitor pricing but manually checking websites is tedious, error-prone, and doesn't scale. You're copying numbers into spreadsheets by hand and missing price changes.

## The Solution

This tool automatically scrapes product listings, extracts pricing data, and delivers:
- A **clean CSV** ready for Excel or Google Sheets
- A **price analysis chart** showing distribution and trends
- A **summary report** with key statistics at a glance

Built for two scenarios: **static sites** (HTTP + HTML parsing) and **JavaScript-heavy platforms** like Shopee and Lazada (browser automation).

## Quick Start

### Static site scraping (runs out of the box)

```bash
pip install -r requirements.txt
python main.py
```

Scrapes 1,000 product listings, outputs CSV + chart + report to `sample_output/`.

### Shopee / Lazada scraping (browser-based)

```bash
pip install playwright && playwright install chromium
python shopee_poc.py --search "apple iphone 15"
```

Launches a browser, you log in once, then it scrapes search results or product pages automatically.

## Options

```
python main.py --help

Options:
  --pages N      Max pages to scrape (default: 50)
  --output DIR   Output directory (default: sample_output)
  --delay SECS   Delay between requests (default: 0.5)
  -v, --verbose  Enable debug logging
```

```
python shopee_poc.py --help

Options:
  --urls URL [URL ...]   Specific Shopee product URLs to scrape
  --search KEYWORD       Search keyword to scrape results for
  --pages N              Search result pages to scrape (default: 1)
  --output FILE          Output CSV filename (default: shopee_results.csv)
```

## Sample Output

After running `main.py`, you'll find in `sample_output/`:

| File | Description |
|------|-------------|
| `books_pricing.csv` | Full dataset — 1,000 products with title, price, rating, stock status |
| `price_distribution.png` | Price histogram + average price by rating chart |
| `summary_report.txt` | Key stats: mean, median, range, top/bottom products |

## What Gets Extracted

For each product:
- **Title** — Full product name
- **Price** — Current and discounted price
- **Star Rating** — 1 to 5 stars
- **Availability** — In stock / Out of stock / Units available
- **Variants** — Size, color, flavor options (Shopee)
- **Sold Count** — Historical sales volume (Shopee)
- **Shop Info** — Seller name, location, ratings (Shopee)
- **URL** — Direct link to the product page

## Two Scraping Approaches

### 1. HTTP + HTML Parsing (`main.py`)
Best for static sites, catalogues, and pages that serve HTML directly.
- Fast — scrapes 1,000 products in under 30 seconds
- Lightweight — no browser needed
- Polite — configurable rate limiting

### 2. Browser Automation (`shopee_poc.py`)
Built for JavaScript-heavy e-commerce platforms like Shopee, Lazada, and Amazon.
- Handles JavaScript rendering, dynamic content, infinite scroll
- Authenticated sessions — log in once, scrape many pages
- Extracts data that only exists after JS execution
- Works with anti-bot protections that block simple HTTP requests

## Real-World Experience

I've successfully scraped Southeast Asian e-commerce platforms including:
- **Shopee Malaysia** — Product pages, search results, pricing, variants, seller data
- Tested against anti-bot detection, CAPTCHA challenges, and session management
- The browser-based approach handles sites that block traditional HTTP scraping

## How It Works

### Static scraping pipeline
1. Fetches catalogue pages with polite rate limiting (0.5s between requests)
2. Parses HTML to extract structured product data
3. Cleans and validates data using pandas
4. Generates CSV export, analysis chart, and summary report

### Browser scraping pipeline
1. Launches Chromium with Playwright
2. User logs in once (session persists for all subsequent pages)
3. Navigates to each URL, waits for JS to render
4. Extracts data via DOM queries
5. Exports to CSV

## Tech Stack

- **Python 3.10+**
- **httpx** — Async HTTP client (static scraping)
- **BeautifulSoup4** — HTML parsing
- **Playwright** — Browser automation (Shopee/Lazada)
- **pandas** — Data cleaning and analysis
- **matplotlib** — Chart generation
- **rich** — Terminal output formatting

## Adapting for Your Use Case

The architecture adapts to any target:

1. **Static sites** — Update `config.py` with the target URL, modify `scraper/parser.py` to match the HTML structure
2. **JS-heavy sites** — Use `shopee_poc.py` as a template, adjust the DOM extraction selectors for the target platform

## License

MIT
