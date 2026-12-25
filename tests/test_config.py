import datetime
import shutil
from pathlib import Path

import pytest

from amazon_auto_buy.__main__ import parse_settings

ROOT = Path(__file__).parent.parent
CONFIG = """
product_url = "https://www.amazon.de/dp/FROMTOML"
max_price = 1
max_total = 2
deal_time = 2030-01-31T14:00:00
"""


@pytest.fixture(autouse=True)
def config_file(isolated_config: Path) -> Path:
    path = isolated_config / "config.toml"
    path.write_text(CONFIG)
    return path


def test_dry_run_is_the_default() -> None:
    assert parse_settings([]).dry_run is True


def test_priority(isolated_config: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert parse_settings([]).max_price == 1
    (isolated_config / ".env").write_text("AUTOBUY_MAX_PRICE=3\n")
    assert parse_settings([]).max_price == 3
    monkeypatch.setenv("AUTOBUY_MAX_PRICE", "4")
    assert parse_settings([]).max_price == 4
    settings = parse_settings(["--max", "5"])
    assert (settings.max_price, settings.max_total) == (5, 5)


def test_dry_run_flag_overrides_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTOBUY_DRY_RUN", "false")
    assert parse_settings([]).dry_run is False
    assert parse_settings(["--dry-run"]).dry_run is True


def test_start_time() -> None:
    assert parse_settings([]).start_time == datetime.datetime(2030, 1, 31, 13, 52)
    assert parse_settings(["--now"]).start_time is None


@pytest.mark.parametrize("limit", ["nan", "inf", "0", "-1"])
def test_unsafe_limits_are_rejected(limit: str) -> None:
    with pytest.raises(SystemExit):
        parse_settings([f"--max={limit}"])


@pytest.mark.parametrize(
    ("url", "currency"),
    [
        ("https://www.amazon.de/dp/X", "€"),
        ("https://amazon.com/dp/X", "$"),
        ("https://www.amazon.co.uk/dp/X", "£"),
    ],
)
def test_currency_follows_the_marketplace(url: str, currency: str) -> None:
    assert parse_settings(["--url", url]).currency == currency


@pytest.mark.parametrize("host", ["www.amazon.com.au", "www.amazon.co.jp", "notamazon.com", "amazon.com.example.com"])
def test_unsupported_marketplace_is_rejected(host: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        parse_settings(["--url", f"https://{host}/dp/X"])
    assert "unsupported marketplace" in capsys.readouterr().err


def test_unknown_key_is_rejected(config_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config_file.write_text(CONFIG + "dry_rnu = true\n")
    with pytest.raises(SystemExit):
        parse_settings([])
    assert "dry_rnu" in capsys.readouterr().err


def test_missing_config_is_rejected(config_file: Path) -> None:
    config_file.unlink()
    with pytest.raises(SystemExit):
        parse_settings([])
    with pytest.raises(SystemExit):
        parse_settings(["--config", "nope.toml", "--url", "https://www.amazon.de/dp/X", "--max", "1"])


def test_templates_are_valid_and_safe(config_file: Path) -> None:
    shutil.copy(ROOT / "config.example.toml", config_file)
    assert parse_settings([]).dry_run is True
    config_file.unlink()
    shutil.copy(ROOT / ".env.example", ".env")
    assert parse_settings([]).dry_run is True
