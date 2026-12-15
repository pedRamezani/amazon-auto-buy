"""Pure text parsing for German and English Amazon pages."""

import re

SOLD_OUT_RE = re.compile(
    r"nicht mehr verfügbar|Stückzahl:\s*0|derzeit nicht verfügbar|"
    r"Currently unavailable|no longer available",
    re.IGNORECASE,
)
TOTAL_RE = re.compile(
    r"(?:Gesamtbetrag|Gesamtsumme|Gesamtpreis|Summe|Order total|Total)"
    r"[^\d\n]*\n?[^\d\n]*?(\d{1,3}(?:\.\d{3})*,\d{2})\s*€",
    re.IGNORECASE,
)
ORDER_CONFIRMED_RE = re.compile(r"Bestellung (wurde )?aufgegeben|Vielen Dank")


def parse_euro_price(price_text: str) -> float:
    """Parse a German-formatted price.

    >>> parse_euro_price("1.234,56 €")
    1234.56
    """
    return float(price_text.replace("€", "").replace(".", "").replace(",", ".").strip())


def read_total(text: str) -> float | None:
    """Return the largest labelled total in the text (conservative), or None."""
    amounts = [parse_euro_price(match) for match in TOTAL_RE.findall(text)]
    return max(amounts, default=None)


def is_sold_out(text: str) -> bool:
    """Tell whether the page text says the item is unavailable."""
    return SOLD_OUT_RE.search(text) is not None
