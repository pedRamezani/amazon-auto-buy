"""Command line entry point."""

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from amazon_auto_buy.config import ENV_PREFIX, Settings, load_settings
from amazon_auto_buy.notify import log
from amazon_auto_buy.watcher import run

DEFAULT_CONFIG = Path("config.toml")


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="amazon-auto-buy",
        description="Watch an Amazon deal and buy it. CAUTION: this can spend real money!",
        epilog=f"Priority: arguments > {ENV_PREFIX}* environment variables > .env > config file.",
    )
    parser.add_argument("--config", type=Path, help=f"config file (default: {DEFAULT_CONFIG})")
    parser.add_argument(
        "--dry-run",
        action=argparse.BooleanOptionalAction,
        help="stop before placing the order; --no-dry-run BUYS FOR REAL",
    )
    parser.add_argument("--now", action="store_true", help="start immediately, ignoring deal_time")
    parser.add_argument("--url", help="override product_url")
    parser.add_argument(
        "--max", type=float, help="override both max_price and max_total, in the currency of the marketplace"
    )
    return parser


def parse_settings(argv: Sequence[str] | None = None) -> Settings:
    """Turn arguments into settings, exiting with a readable message if they are invalid."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.config is not None and not args.config.is_file():
        parser.error(f"config file not found: {args.config}")

    overrides: dict[str, Any] = {}
    if args.dry_run is not None:
        overrides["dry_run"] = args.dry_run
    if args.now:
        overrides["deal_time"] = None
    if args.url is not None:
        overrides["product_url"] = args.url
    if args.max is not None:
        overrides["max_price"] = overrides["max_total"] = args.max

    try:
        return load_settings(args.config or DEFAULT_CONFIG, Path(".env"), overrides)
    except ValidationError as e:
        problems = "\n".join(f"  {'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
        parser.error(f"invalid configuration (see config.example.toml)\n{problems}")


def main() -> None:
    """Run the bot."""
    settings = parse_settings()
    try:
        run(settings)
    except KeyboardInterrupt:
        log("Stopped.")


if __name__ == "__main__":
    main()
