#!/usr/bin/env python3
"""Shopee Price Tracker POC — Scrape product data from Shopee Malaysia.

Launches a real browser so you can log in once, then scrapes any
Shopee product URLs or search results you provide.

Usage:
    pip install playwright && playwright install chromium
    python shopee_poc.py --urls URL1 URL2 ...
    python shopee_poc.py --search "apple iphone 15"
    python shopee_poc.py  # uses demo URLs
"""

import argparse
import asyncio
import csv
import json
import logging
import os
import re
from datetime import datetime
from typing import Optional

from playwright.async_api import Page, async_playwright

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

OUTPUT_DIR = "sample_output"

DEMO_URLS = [
    "https://shopee.com.my/-Halal-Vietnam-Vinamilk-4-Flavors-1x-Box-48-Packs-Sugar-No-Sugar-Chocolate-Strawberry--i.289348319.13820919547",
    "https://shopee.com.my/Vinamilk-Plant-Milk-High-Protein-(180ml-x-4)-i.1550781130.41073615451",
]


async def wait_for_login(page: Page) -> None:
    """Wait for the user to log in if redirected to login page."""
    if "buyer/login" in page.url or "verify/captcha" in page.url:
        logger.info("Login required — please log in to Shopee in the browser window.")
        logger.info("Waiting for you to complete login...")
        await page.wait_for_url("**/shopee.com.my/**", timeout=300_000)
        # Wait for redirect back to a non-login page
        while "buyer/login" in page.url or "verify" in page.url:
            await asyncio.sleep(1)
        logger.info("Login successful.")
        await asyncio.sleep(2)


async def scrape_product_page(page: Page, url: str) -> Optional[dict]:
    """Scrape a single Shopee product page.

    Args:
        page: Playwright page instance.
        url: Shopee product URL.

    Returns:
        Dict with product data, or None on failure.
    """
    logger.info("Scraping: %s", url)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        await asyncio.sleep(3)  # let JS render

        # Check for login redirect
        if "buyer/login" in page.url:
            await wait_for_login(page)
            await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            await asyncio.sleep(3)

        # Check for captcha
        if "verify/captcha" in page.url:
            logger.warning("CAPTCHA detected — please solve it in the browser.")
            await page.wait_for_url("**shopee.com.my/*-i.*", timeout=120_000)
            await asyncio.sleep(3)

        # Extract data via JS
        data = await page.evaluate("""() => {
            const result = {};

            // Title
            const h1 = document.querySelector('h1');
            result.title = h1 ? h1.textContent.trim() : null;

            // Price — look in the product info section
            const text = document.body.innerText;
            const priceMatch = text.match(/RM[\\d,.]+\\s*-?\\s*(?:RM[\\d,.]+)?/);
            result.price = priceMatch ? priceMatch[0] : null;

            // Rating
            const ratingMatch = text.match(/(\\d+\\.?\\d*)\\s*out of 5/);
            result.rating = ratingMatch ? ratingMatch[1] : null;

            // Ratings count
            const ratingsCount = text.match(/(\\d+)\\s*ratings/i);
            result.ratings_count = ratingsCount ? ratingsCount[1] : null;

            // Sold count
            const soldMatch = text.match(/([\\d.k]+)\\s*Sold/i);
            result.sold = soldMatch ? soldMatch[1] : null;

            // Stock
            const stockMatch = text.match(/(\\d+)\\s*pieces? available/i);
            result.stock = stockMatch ? stockMatch[1] : null;

            // Variants — buttons in the flavor/size section
            const variantButtons = document.querySelectorAll('[class*="product-variation"]');
            result.variants = Array.from(variantButtons)
                .map(b => b.textContent.trim())
                .filter(t => t.length > 0 && t.length < 50);

            // Brand, category from specs
            const headings = document.querySelectorAll('h2, h3');
            headings.forEach(h => {
                const label = h.textContent.trim().toLowerCase();
                const next = h.nextElementSibling;
                if (!next) return;
                const val = next.textContent.trim();
                if (label === 'brand') result.brand = val;
                if (label === 'country of origin') result.country = val;
                if (label === 'ships from') result.ships_from = val;
            });

            // Shop name
            const shopEls = document.querySelectorAll('[class*="shop"]');
            for (const el of shopEls) {
                const name = el.textContent.trim();
                if (name.length > 2 && name.length < 50 && !name.includes('\\n')) {
                    result.shop = name;
                    break;
                }
            }

            result.url = window.location.href;
            result.scraped_at = new Date().toISOString();

            return result;
        }""")

        if data and data.get("title"):
            logger.info("  -> %s | %s", data["title"], data.get("price", "N/A"))
            return data
        else:
            logger.warning("  -> No product data found on page")
            return None

    except Exception as e:
        logger.error("Failed to scrape %s: %s", url, e)
        return None


async def scrape_search_results(page: Page, keyword: str, max_pages: int = 1) -> list[dict]:
    """Scrape product listings from Shopee search results.

    Args:
        page: Playwright page instance.
        keyword: Search keyword.
        max_pages: Max search result pages to scrape.

    Returns:
        List of product data dicts.
    """
    results = []

    for page_num in range(max_pages):
        url = f"https://shopee.com.my/search?keyword={keyword}&page={page_num}"
        logger.info("Scraping search page %d: %s", page_num + 1, keyword)

        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        await asyncio.sleep(4)  # let results render

        if "buyer/login" in page.url:
            await wait_for_login(page)
            await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            await asyncio.sleep(4)

        items = await page.evaluate("""() => {
            const listings = [];
            // Search result items are in a list within the main content
            const items = document.querySelectorAll('[data-sqe="item"]');

            // Fallback: find items by link pattern
            const links = document.querySelectorAll('a[href*="-i."]');

            const seen = new Set();
            for (const link of links) {
                const href = link.getAttribute('href');
                if (!href || seen.has(href) || href.includes('find_similar')) continue;
                seen.add(href);

                const text = link.innerText;
                const lines = text.split('\\n').map(l => l.trim()).filter(l => l);

                // Extract price (looks like "2,549.00")
                const priceMatch = text.match(/([\\d,]+\\.\\d{2})/);
                // Extract rating
                const ratingMatch = text.match(/(\\d\\.\\d)\\s/);
                // Extract sold
                const soldMatch = text.match(/(\\d+k?\\+?)\\s*sold/i);
                // Extract discount
                const discountMatch = text.match(/(-\\d+%)/);
                // Extract location
                const locMatch = text.match(/location-(.+?)$/m);

                // Title is usually the first meaningful line
                let title = null;
                for (const line of lines) {
                    if (line.length > 10 && !line.match(/^[\\d,.%]+$/) && !line.includes('sold') && !line.includes('OFF')) {
                        title = line;
                        break;
                    }
                }

                if (title) {
                    listings.push({
                        title: title,
                        price: priceMatch ? 'RM' + priceMatch[1] : null,
                        rating: ratingMatch ? ratingMatch[1] : null,
                        sold: soldMatch ? soldMatch[1] : null,
                        discount: discountMatch ? discountMatch[1] : null,
                        url: 'https://shopee.com.my' + href,
                    });
                }
            }
            return listings;
        }""")

        logger.info("  -> Found %d listings on page %d", len(items), page_num + 1)
        results.extend(items)

    return results


def save_results(data: list[dict], filename: str) -> str:
    """Save scraped data to CSV.

    Args:
        data: List of product dicts.
        filename: Output filename.

    Returns:
        Path to saved file.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, filename)

    if not data:
        logger.warning("No data to save.")
        return path

    # Collect all keys
    keys = []
    for d in data:
        for k in d:
            if k not in keys:
                keys.append(k)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for row in data:
            # Convert lists to strings
            clean = {}
            for k, v in row.items():
                clean[k] = ", ".join(v) if isinstance(v, list) else v
            writer.writerow(clean)

    logger.info("Saved %d results to %s", len(data), path)
    return path


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Scrape Shopee Malaysia product pages and search results.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python shopee_poc.py                                  # Demo URLs\n"
            "  python shopee_poc.py --search 'apple iphone 15'       # Search\n"
            "  python shopee_poc.py --urls URL1 URL2                  # Specific products\n"
            "  python shopee_poc.py --search 'vinamilk' --pages 3    # Multi-page search\n"
        ),
    )
    parser.add_argument(
        "--urls", nargs="+",
        help="Shopee product URLs to scrape",
    )
    parser.add_argument(
        "--search", type=str,
        help="Search keyword to scrape results for",
    )
    parser.add_argument(
        "--pages", type=int, default=1,
        help="Number of search result pages to scrape (default: 1)",
    )
    parser.add_argument(
        "--output", type=str, default="shopee_results.csv",
        help="Output CSV filename (default: shopee_results.csv)",
    )
    return parser.parse_args()


async def main() -> None:
    """Entry point."""
    args = parse_args()

    print("=" * 60)
    print("  Shopee Price Tracker POC")
    print("=" * 60)
    print()

    async with async_playwright() as p:
        # Launch visible browser — user needs to log in
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )
        page = await context.new_page()

        # Navigate to Shopee first to trigger login
        await page.goto("https://shopee.com.my", wait_until="domcontentloaded")
        await asyncio.sleep(2)

        if "buyer/login" in page.url:
            await wait_for_login(page)

        all_results = []

        # Mode 1: Scrape specific product URLs
        if args.urls:
            for url in args.urls:
                result = await scrape_product_page(page, url)
                if result:
                    all_results.append(result)
                await asyncio.sleep(2)

        # Mode 2: Scrape search results
        elif args.search:
            all_results = await scrape_search_results(page, args.search, args.pages)

        # Mode 3: Demo
        else:
            print("No URLs or search specified — running demo with sample Vinamilk URLs.")
            print()
            for url in DEMO_URLS:
                result = await scrape_product_page(page, url)
                if result:
                    all_results.append(result)
                await asyncio.sleep(2)

        # Save results
        if all_results:
            path = save_results(all_results, args.output)
            print()
            print("=" * 60)
            print(f"  Scraped {len(all_results)} products -> {path}")
            print("=" * 60)

            # Print summary
            for r in all_results[:10]:
                title = r.get("title", "?")[:50]
                price = r.get("price", "N/A")
                print(f"  {title:<50} {price}")
        else:
            print("No results scraped.")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
