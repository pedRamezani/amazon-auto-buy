# amazon-auto-buy

Watches an Amazon deal (amazon.de, amazon.com or amazon.co.uk) and buys it once the price drops below your limit.

> [!CAUTION]
> ## 💸 This can spend real money!
>
> With `dry_run = false` it places **real, binding orders** on your Amazon account **without asking**.
>
> - **Use at your own risk.** The author accepts no liability for orders, costs, account bans or anything else. See [LICENSE](LICENSE).
> - **The limits can fail.** They rely on reading prices from Amazon's pages, which can change at any time.
> - Automated buying may violate Amazon's terms. This project is not affiliated with Amazon.

## Quickstart

Needs [uv](https://docs.astral.sh/uv/) and a Chromium-based browser (Chrome, Brave, ...).

**1. Install and configure**

```bash
uv sync
cp config.example.toml config.toml   # then fill in your values
```

**2. Start a browser with remote debugging, then log in to Amazon** (macOS + Brave shown)

```bash
"/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" \
  --remote-debugging-port=9222 --user-data-dir="$HOME/.amazon-auto-buy-browser"
```

Any local program can control this browser through the port, so close it when you are done.

**3. Test first, then go live**

```bash
uv run amazon-auto-buy --now --dry-run   # stops before the final click
uv run amazon-auto-buy --no-dry-run      # 💸 BUYS FOR REAL
```

Keep the browser's first tab free: the bot takes it over. Stop any time with `Ctrl+C`.

## Configuration

Mix and match. Highest priority first:

1. Arguments
2. Environment variables (`AUTOBUY_MAX_PRICE=10`)
3. `.env` ([template](.env.example))
4. `config.toml` ([template](config.example.toml))

| Key | Argument | Default | Meaning |
| --- | --- | --- | --- |
| `product_url` | `--url` | *required* | Product page on amazon.de, amazon.com or amazon.co.uk |
| `max_price` | `--max` (sets both) | *required* | Max item price, in the currency of the marketplace |
| `max_total` | `--max` (sets both) | *required* | Max order total, incl. shipping and tax |
| `dry_run` | `--dry-run` / `--no-dry-run` | `true` | Stop before the final click |
| `deal_time` | `--now` (ignores it) | start now | Deal start, local time |

On amazon.com, product pages show prices without sales tax, so leave room for it in `max_total`.

Timing and browser options are in [config.example.toml](config.example.toml). `config.toml`, `.env` and `screenshots/` are git-ignored.

## How it works

1. Reloads the product page from shortly before `deal_time`.
2. Tries **Buy Now** when the price is low enough, and every few seconds anyway, as some deals only show their price at checkout.
3. Checks the order total against `max_total`, then orders once and stops. It never orders if it cannot read the total.

It pauses for captchas so you can solve them. On macOS it also alerts you by sound.

## Troubleshooting

Amazon changes its pages now and then. If the log says `no match` for something you can see in the browser (e.g. `BUY_NOW: no match`), update that constant in [checkout.py](src/amazon_auto_buy/checkout.py) or [watcher.py](src/amazon_auto_buy/watcher.py). If it says `no total in ... found`, check that Amazon shows prices in the currency of the marketplace, then update `TOTAL_LABEL` in [parsing.py](src/amazon_auto_buy/parsing.py). Failed checkouts also save a screenshot to `screenshots/`.

## Development

`make install` · `make check` · `make test`. Coding agents start at [AGENTS.md](AGENTS.md).

## License

[MIT](LICENSE)
