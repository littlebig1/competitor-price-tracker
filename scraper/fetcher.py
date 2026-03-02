"""HTTP fetching logic with retry and rate limiting."""

import asyncio
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


async def fetch_page(
    client: httpx.AsyncClient,
    url: str,
    delay: float = 0.5,
    timeout: float = 30,
) -> Optional[str]:
    """Fetch a single page with rate limiting.

    Args:
        client: Async HTTP client.
        url: URL to fetch.
        delay: Seconds to wait before the request (rate limiting).
        timeout: Request timeout in seconds.

    Returns:
        HTML content as string, or None on failure.
    """
    await asyncio.sleep(delay)
    try:
        response = await client.get(url, timeout=timeout)
        response.raise_for_status()
        return response.text
    except httpx.HTTPStatusError as e:
        logger.error("HTTP %d for %s", e.response.status_code, url)
    except httpx.RequestError as e:
        logger.error("Request failed for %s: %s", url, e)
    return None


async def scrape_all_pages(
    base_url: str,
    max_pages: int = 50,
    delay: float = 0.5,
    timeout: float = 30,
) -> list[str]:
    """Scrape all catalogue pages sequentially.

    Args:
        base_url: Site base URL.
        max_pages: Maximum number of pages to scrape.
        delay: Delay between requests in seconds.
        timeout: Per-request timeout.

    Returns:
        List of HTML strings, one per page.
    """
    from scraper.parser import get_next_page_url

    pages: list[str] = []
    url = f"{base_url}/catalogue/page-1.html"

    async with httpx.AsyncClient(
        headers={"User-Agent": "CompetitorPriceTracker/1.0 (portfolio demo)"},
        follow_redirects=True,
    ) as client:
        for page_num in range(1, max_pages + 1):
            logger.info("Fetching page %d: %s", page_num, url)
            html = await fetch_page(client, url, delay=delay, timeout=timeout)
            if html is None:
                logger.warning("Stopping at page %d — fetch failed", page_num)
                break
            pages.append(html)
            next_url = get_next_page_url(html, base_url, page_num)
            if next_url is None:
                logger.info("Reached last page (%d)", page_num)
                break
            url = next_url

    return pages
