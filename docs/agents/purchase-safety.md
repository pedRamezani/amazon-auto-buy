# Purchase safety

Rules that protect the user's money:

- `dry_run` defaults to `true`, in code and in both templates.
- Every path to the order button goes through `place_or_skip` in `checkout.py`.
- Once the order button has been clicked, return `Outcome.ORDERED`, even if the click raised. Any other outcome makes the watcher retry, which can order twice.
- Nothing that runs after the click and before that return may raise. This includes `alert`.
- `read_total` returns the largest matching amount. Keep it conservative.
- Price limits reject NaN and infinity, because `total > nan` is always false.

Known gap: if the total is unreadable, the order proceeds when the product page price is within `max_price`. `max_total` is not enforced in that case.
