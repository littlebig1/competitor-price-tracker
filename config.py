"""Configuration defaults for the competitor price tracker."""

BASE_URL = "https://books.toscrape.com"
OUTPUT_DIR = "sample_output"
CSV_FILENAME = "books_pricing.csv"
CHART_FILENAME = "price_distribution.png"
REPORT_FILENAME = "summary_report.txt"

# Scraping settings
MAX_PAGES = 50
REQUEST_DELAY = 0.5  # seconds between requests (be polite)
TIMEOUT = 30  # seconds per request
