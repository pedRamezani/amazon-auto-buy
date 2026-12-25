import pytest

from amazon_auto_buy.parsing import ORDER_CONFIRMED_RE, is_sold_out, parse_price, read_total


@pytest.mark.parametrize(
    ("text", "currency", "expected"),
    [
        ("9,99 €", "€", 9.99),
        ("1.234,56€", "€", 1234.56),
        ("1234,56\xa0€", "€", 1234.56),
        ("€1,299.99", "€", 1299.99),
        ("€12.99", "€", 12.99),
        (" $1,234,567.89 ", "$", 1234567.89),
        ("£0.99", "£", 0.99),
    ],
)
def test_parse_price(text: str, currency: str, expected: float) -> None:
    assert parse_price(text, currency) == expected


@pytest.mark.parametrize(
    "text",
    ["", "n/a", "12.99", "€12.99", "CA$12.99", "$1.299", "$1,299", "$1,29.99", "$1 299.99", "$9.99 - $19.99", "-$5.00"],
)
def test_parse_price_rejects_anything_else(text: str) -> None:
    with pytest.raises(ValueError, match="not a price"):
        parse_price(text, "$")


@pytest.mark.parametrize(
    ("text", "currency", "expected"),
    [
        ("Gesamtbetrag: 12,34 €", "€", 12.34),
        ("Gesamtbetrag\n1.012,34 €", "€", 1012.34),
        ("Summe: 5,00 €\nGesamtsumme: 8,99 €", "€", 8.99),
        ("Order total: €1,299.99", "€", 1299.99),
        ("Total before tax: $10.00\nEstimated tax: $0.80\nOrder total:\n$10.80", "$", 10.80),
        ("Total before tax: $10.00\nOrder total: unknown", "$", None),
        ("Order total: CA$12.34", "$", None),
        ("Order total: €12.34", "$", None),
        ("Order total: $1,299", "$", None),
        ("Versand: 3,99 €", "€", None),
        ("", "€", None),
    ],
)
def test_read_total(text: str, currency: str, expected: float | None) -> None:
    assert read_total(text, currency) == expected


@pytest.mark.parametrize(
    "text", ["Dieser Artikel ist derzeit nicht verfügbar", "Currently unavailable.", "Quantity: 0"]
)
def test_is_sold_out(text: str) -> None:
    assert is_sold_out(text)


@pytest.mark.parametrize("text", ["Auf Lager", "In Stock", "Quantity: 1"])
def test_is_not_sold_out(text: str) -> None:
    assert not is_sold_out(text)


@pytest.mark.parametrize("text", ["Vielen Dank, deine Bestellung wurde aufgegeben", "Order placed, thanks!"])
def test_order_confirmed(text: str) -> None:
    assert ORDER_CONFIRMED_RE.search(text)
