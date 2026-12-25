"""Pure text parsing for German and English Amazon pages."""

import re

SOLD_OUT_RE = re.compile(
    r"nicht mehr verfügbar|Stückzahl:\s*0|derzeit nicht verfügbar|"
    r"Currently unavailable|no longer available|temporarily out of stock|Quantity:\s*0\b",
    re.IGNORECASE,
)
ORDER_CONFIRMED_RE = re.compile(r"Bestellung (wurde )?aufgegeben|Vielen Dank|Order placed, thank")

AMOUNT = r"(?:\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,3}(?:,\d{3})+\.\d{2}|\d+[.,]\d{2})(?![.,]?\d)"
"""1.234,56 or 1,234.56. Two decimals are required, as 1.234 alone could mean either 1234 or 1.234."""
TOTAL_LABEL = r"(?i:Gesamtbetrag|Gesamtsumme|Gesamtpreis|Summe|Order total|Total(?! before tax))"
"""Label of a checkout total. Totals before tax are ignored, as they are less than what is charged."""


def price_pattern(currency: str) -> str:
    """Build a regex for a price with the currency symbol on either side.

    Letters before the symbol mean another currency, like CA$.
    """
    symbol = re.escape(currency)
    return rf"(?:(?<![A-Za-z]){symbol}\s*{AMOUNT}|{AMOUNT}\s*{symbol})"


def parse_amount(price: str) -> float:
    """Convert a price matched by `price_pattern`. The last separator is the decimal one."""
    digits = re.sub(r"\D", "", price)
    return float(f"{digits[:-2]}.{digits[-2:]}")


def parse_price(text: str, currency: str) -> float:
    """Parse a German or English formatted price, raising ValueError if it is anything else.

    >>> parse_price("1.234,56 €", "€")
    1234.56
    >>> parse_price("$1,234.56", "$")
    1234.56
    """
    price = text.strip()
    if re.fullmatch(price_pattern(currency), price) is None:
        msg = f"not a price in {currency}: {text!r}"
        raise ValueError(msg)
    return parse_amount(price)


def read_total(text: str, currency: str) -> float | None:
    """Return the largest labelled total in the text (conservative), or None."""
    totals = re.findall(rf"{TOTAL_LABEL}[^\d\n]*\n?[^\d\n]*?({price_pattern(currency)})", text)
    return max(map(parse_amount, totals), default=None)


def is_sold_out(text: str) -> bool:
    """Tell whether the page text says the item is unavailable."""
    return SOLD_OUT_RE.search(text) is not None
