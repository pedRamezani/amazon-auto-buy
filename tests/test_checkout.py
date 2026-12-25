from pathlib import Path
from unittest.mock import MagicMock, create_autospec

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Locator

from amazon_auto_buy import checkout
from amazon_auto_buy.checkout import CheckoutStep, Outcome, place_or_skip
from amazon_auto_buy.config import Settings, load_settings
from amazon_auto_buy.notify import log


@pytest.fixture(autouse=True)
def silent_alert(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(checkout, "alert", log)


@pytest.fixture
def button() -> MagicMock:
    mock: MagicMock = create_autospec(Locator, instance=True)
    return mock


def make_settings(*, dry_run: bool = False, domain: str = "amazon.de") -> Settings:
    overrides = {"product_url": f"https://www.{domain}/dp/X", "max_price": 10, "max_total": 15, "dry_run": dry_run}
    return load_settings(Path("none.toml"), Path("none.env"), overrides)


def make_step(button: MagicMock, text: str) -> CheckoutStep:
    return CheckoutStep("checkout", button, text, is_final=True)


@pytest.mark.parametrize(
    ("domain", "text", "expected"),
    [
        ("amazon.de", "Gesamtbetrag: 15,00 €", Outcome.ORDERED),
        ("amazon.de", "Gesamtbetrag: 15,01 €", Outcome.TOO_EXPENSIVE),
        ("amazon.de", "Order total: €1,299.99", Outcome.TOO_EXPENSIVE),
        ("amazon.com", "Order total: $15.00", Outcome.ORDERED),
        ("amazon.com", "Order total: $15.01", Outcome.TOO_EXPENSIVE),
        ("amazon.com", "Order total: €15.00", Outcome.TOO_EXPENSIVE),
        ("amazon.co.uk", "Order Total: £15.00", Outcome.ORDERED),
        ("amazon.de", "unreadable", Outcome.TOO_EXPENSIVE),
    ],
)
def test_price_limits(button: MagicMock, domain: str, text: str, expected: Outcome) -> None:
    assert place_or_skip(make_step(button, text), make_settings(domain=domain)) is expected
    assert button.click.called is (expected is Outcome.ORDERED)


def test_dry_run_never_clicks(button: MagicMock) -> None:
    step = make_step(button, "Gesamtbetrag: 1,00 €")
    assert place_or_skip(step, make_settings(dry_run=True)) is Outcome.DRY_RUN_DONE
    button.click.assert_not_called()
    button.evaluate.assert_not_called()


def test_failed_click_still_counts_as_ordered(button: MagicMock) -> None:
    """Otherwise the watcher would retry and might order twice."""
    button.click.side_effect = PlaywrightError("timeout")
    button.evaluate.side_effect = PlaywrightError("navigated")
    assert place_or_skip(make_step(button, "Gesamtbetrag: 1,00 €"), make_settings()) is Outcome.ORDERED
