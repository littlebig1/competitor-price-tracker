"""HTML parsing logic for extracting book data from pages."""

import logging
from typing import Optional

from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def parse_price(text: str) -> Optional[float]:
    """Extract numeric price from a string like '£51.77'.

    Args:
        text: Raw price string from the page.

    Returns:
        Price as float, or None if parsing fails.
    """
    try:
        return float(text.strip().replace("£", "").replace("Â", ""))
    except (ValueError, AttributeError):
        logger.warning("Could not parse price: %s", text)
        return None


def parse_rating(tag: Tag) -> Optional[int]:
    """Extract star rating from a book article tag.

    Args:
        tag: A BeautifulSoup Tag for the star-rating element.

    Returns:
        Integer rating 1-5, or None if not found.
    """
    star_tag = tag.select_one("p.star-rating")
    if star_tag:
        classes = [c for c in star_tag.get("class", []) if c != "star-rating"]
        if classes:
            return RATING_MAP.get(classes[0])
    return None


def parse_book(article: Tag, base_url: str) -> Optional[dict]:
    """Parse a single book article element into a data dict.

    Args:
        article: A <article class="product_pod"> element.
        base_url: Base URL for resolving relative links.

    Returns:
        Dict with title, price, rating, availability, url — or None on failure.
    """
    try:
        title_tag = article.select_one("h3 a")
        title = title_tag["title"] if title_tag else "Unknown"

        price_text = article.select_one("p.price_color")
        price = parse_price(price_text.text) if price_text else None

        avail_tag = article.select_one("p.instock")
        availability = "In stock" if avail_tag and "In stock" in avail_tag.text else "Out of stock"

        rating = parse_rating(article)

        relative_url = title_tag["href"] if title_tag else ""
        url = f"{base_url}/catalogue/{relative_url.replace('../', '')}"

        return {
            "title": title,
            "price_gbp": price,
            "rating": rating,
            "availability": availability,
            "url": url,
        }
    except Exception:
        logger.exception("Failed to parse book article")
        return None


def parse_page(html: str, base_url: str) -> list[dict]:
    """Parse all books from a catalogue page.

    Args:
        html: Raw HTML content of the page.
        base_url: Base URL for resolving links.

    Returns:
        List of book data dicts.
    """
    soup = BeautifulSoup(html, "html.parser")
    articles = soup.select("article.product_pod")
    books = []
    for article in articles:
        book = parse_book(article, base_url)
        if book:
            books.append(book)
    return books


def get_next_page_url(html: str, base_url: str, current_page: int) -> Optional[str]:
    """Check if there's a next page and return its URL.

    Args:
        html: Raw HTML of the current page.
        base_url: Base URL of the site.
        current_page: Current page number (1-indexed).

    Returns:
        URL of the next page, or None if this is the last page.
    """
    soup = BeautifulSoup(html, "html.parser")
    next_btn = soup.select_one("li.next a")
    if next_btn:
        return f"{base_url}/catalogue/page-{current_page + 1}.html"
    return None
