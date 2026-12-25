# Purchase safety

Rules that protect the user's money:

- `dry_run` defaults to `true`, in code and in both templates.
- Every path to the order button goes through `place_or_skip` in `checkout.py`.
- Once the order button has been clicked, return `Outcome.ORDERED`, even if the click raised. Any other outcome makes the watcher retry, which can order twice.
- Nothing that runs after the click and before that return may raise. This includes `alert`.
- `read_total` returns the largest matching amount. Keep it conservative.
- Price limits reject NaN and infinity, because `total > nan` is always false.
- Never order when the total is unreadable. Do not fall back to the product page price: it excludes shipping and US sales tax.
- `parsing.py` rejects prices in another currency or without two decimals. Never strip symbols or separators to make a price parse: `€1,299.99` once became 1.30 that way.
