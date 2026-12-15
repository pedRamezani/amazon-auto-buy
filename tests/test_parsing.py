import pytest

from amazon_auto_buy.parsing import is_sold_out, parse_euro_price, read_total


@pytest.mark.parametrize(("text", "expected"), [("9,99 €", 9.99), ("1.234,56€", 1234.56), ("1,00", 1.0)])
def test_parse_euro_price(text: str, expected: float) -> None:
    assert parse_euro_price(text) == expected


def test_parse_euro_price_rejects_garbage() -> None:
    with pytest.raises(ValueError, match="could not convert"):
        parse_euro_price("n/a")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Gesamtbetrag: 12,34 €", 12.34),
        ("Gesamtbetrag\n1.012,34 €", 1012.34),
        ("Summe: 5,00 €\nGesamtsumme: 8,99 €", 8.99),
        ("Versand: 3,99 €", None),
        ("", None),
    ],
)
def test_read_total(text: str, expected: float | None) -> None:
    assert read_total(text) == expected


def test_is_sold_out() -> None:
    assert is_sold_out("Dieser Artikel ist derzeit nicht verfügbar")
    assert not is_sold_out("Auf Lager")
