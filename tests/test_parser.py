"""Tests for the HTML parser module."""

from scraper.parser import parse_price, parse_page, RATING_MAP

SAMPLE_ARTICLE = """
<article class="product_pod">
  <div class="image_container">
    <a href="catalogue/a-light-in-the-attic_1000/index.html">
      <img src="image.jpg" alt="A Light in the Attic">
    </a>
  </div>
  <p class="star-rating Three"></p>
  <h3><a href="catalogue/a-light-in-the-attic_1000/index.html"
         title="A Light in the Attic">A Light in the ...</a></h3>
  <div class="product_price">
    <p class="price_color">£51.77</p>
    <p class="instock availability"><i class="icon-ok"></i> In stock</p>
  </div>
</article>
"""

SAMPLE_PAGE = f"""
<html><body>
<section>
  <div>
    <ol class="row">{SAMPLE_ARTICLE}</ol>
  </div>
  <div><ul class="pager"><li class="next"><a href="page-2.html">next</a></li></ul></div>
</section>
</body></html>
"""


def test_parse_price_valid():
    assert parse_price("£51.77") == 51.77


def test_parse_price_with_encoding_artifact():
    assert parse_price("Â£12.34") == 12.34


def test_parse_price_invalid():
    assert parse_price("free") is None


def test_parse_page_extracts_books():
    books = parse_page(SAMPLE_PAGE, "https://books.toscrape.com")
    assert len(books) == 1
    book = books[0]
    assert book["title"] == "A Light in the Attic"
    assert book["price_gbp"] == 51.77
    assert book["rating"] == 3
    assert book["availability"] == "In stock"


def test_rating_map_completeness():
    assert set(RATING_MAP.keys()) == {"One", "Two", "Three", "Four", "Five"}
    assert set(RATING_MAP.values()) == {1, 2, 3, 4, 5}
