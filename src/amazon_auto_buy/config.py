"""Settings, merged from CLI arguments, environment, .env and config.toml."""

import datetime
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Any

from pydantic import AfterValidator, Field, HttpUrl, NaiveDatetime
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict, TomlConfigSettingsSource

ENV_PREFIX = "AUTOBUY_"

CURRENCIES = {"amazon.de": "€", "amazon.com": "$", "amazon.co.uk": "£"}
"""Currency symbol of each supported marketplace."""


def currency_of(url: HttpUrl) -> str:
    """Return the currency symbol of the URL's marketplace, raising ValueError if it is not supported."""
    for domain, symbol in CURRENCIES.items():
        if f".{url.host}".endswith(f".{domain}"):
            return symbol
    msg = f"unsupported marketplace, expected one of: {', '.join(CURRENCIES)}"
    raise ValueError(msg)


def check_marketplace(url: HttpUrl) -> HttpUrl:
    """Reject URLs of unsupported marketplaces, so that the currency is always known."""
    currency_of(url)
    return url


ProductUrl = Annotated[HttpUrl, AfterValidator(check_marketplace)]
# NaN must be rejected: `total > nan` is always False and would disable the limit.
Price = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Duration = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class Settings(BaseSettings):
    """Everything the bot needs to know. Unknown keys are rejected to catch typos."""

    model_config = SettingsConfigDict(env_prefix=ENV_PREFIX, extra="forbid", frozen=True)

    product_url: ProductUrl
    max_price: Price
    """Max item price on the product page."""
    max_total: Price
    """Max order total at checkout, including shipping and tax."""
    dry_run: bool = True
    """Stop right before the final order click."""

    deal_time: NaiveDatetime | None = None
    """Announced deal start in local time. None starts immediately."""
    start_early_minutes: Duration = 8
    probe_every_s: Duration = 4
    """Try Buy Now this often, even if the product page shows a high price."""
    reload_pause_s: Duration = 0.2
    checkout_timeout_s: Duration = 20

    cdp_url: str = "http://localhost:9222"
    """Remote debugging address of the running browser."""

    @property
    def currency(self) -> str:
        """Currency symbol of the marketplace, which all prices and limits are in."""
        return currency_of(self.product_url)

    @property
    def start_time(self) -> datetime.datetime | None:
        """When to start reloading, or None for immediately."""
        if self.deal_time is None:
            return None
        return self.deal_time - datetime.timedelta(minutes=self.start_early_minutes)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Order sources from highest to lowest priority."""
        return init_settings, env_settings, dotenv_settings, TomlConfigSettingsSource(settings_cls)


def load_settings(config_file: Path, env_file: Path, overrides: Mapping[str, Any]) -> Settings:
    """Merge all sources. Priority: overrides > environment > env_file > config_file > defaults."""

    class FileSettings(Settings):
        model_config = SettingsConfigDict(toml_file=config_file, env_file=env_file)

    return FileSettings(**overrides)
