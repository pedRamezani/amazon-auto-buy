# Architecture

| Module in `src/amazon_auto_buy/` | Role |
| --- | --- |
| `__main__.py` | Arguments, config errors, entry point |
| `config.py` | `Settings` and source priority |
| `watcher.py` | Browser connection and reload loop |
| `checkout.py` | Buy Now to final click, captcha, confirmation |
| `parsing.py` | Pure text parsing, no browser |
| `notify.py` | Logging and alerts |

## Amazon quirks

- `CURRENCIES` in `config.py` lists the supported marketplaces. A new one also needs its number format and page texts in `parsing.py`.
- The number format depends on the page language, not the marketplace: amazon.de in English shows `€1,234.56`.
- The bot attaches over CDP to a browser the user is logged in to. It does not launch one, so `playwright install` is not needed.
- Checkout is either a Turbo modal inside an iframe or a full page with optional Continue ("Weiter") steps. `find_step` handles both.
- Button ids vary between A/B variants, so selectors list several alternatives.
- Some deals only show their price after Buy Now, hence the regular probing at a high price.
- A missing selector can mean "sold out" or "Amazon changed the page". Log its constant name when it does not match, so users can tell which one to fix.
- CSS is blocked on product pages for speed, but checkout needs it to render its buttons.
- `PlaywrightError` while polling usually means the page is navigating. Poll again.
