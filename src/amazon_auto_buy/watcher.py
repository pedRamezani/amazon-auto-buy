"""Reload the product page until the deal is live, then check out."""

import datetime
import time

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, Route, sync_playwright

from amazon_auto_buy.checkout import Outcome, confirm_order, try_checkout, wait_out_captcha
from amazon_auto_buy.config import Settings
from amazon_auto_buy.notify import log
from amazon_auto_buy.parsing import parse_price

PRODUCT_PRICE = (
    "#corePrice_feature_div .a-offscreen, "
    "#corePriceDisplay_desktop_feature_div .priceToPay .a-offscreen, "
    "#apex_desktop .apex-price-to-pay-value .a-offscreen"
)


def block_heavy_assets(page: Page) -> None:
    """Speed up reloads by skipping images, fonts and media.

    CSS is only blocked outside checkout, which needs it to render its buttons.
    """

    def handle(route: Route) -> None:
        try:
            resource_type = route.request.resource_type
            if resource_type in ("image", "font", "media") or (
                resource_type == "stylesheet" and "/checkout/" not in page.url
            ):
                route.abort()
            else:
                route.continue_()
        except PlaywrightError:
            pass  # browser or page went away mid-request

    page.route("**/*", handle)


def wait_for_start(settings: Settings) -> None:
    """Sleep until shortly before the deal."""
    start_time = settings.start_time
    if start_time is None:
        return
    log(f"Waiting until {start_time} (deal at {settings.deal_time})...")
    while datetime.datetime.now() < start_time:
        time.sleep(0.2)


def reload_product(page: Page, url: str) -> bool:
    """Load the product page. Returns False on a network error."""
    started = time.perf_counter()
    try:
        page.goto(url, wait_until="domcontentloaded")
    except PlaywrightError as e:
        log(f"Reload error: {e.__class__.__name__}, retrying")
        return False
    log(f"Reload {(time.perf_counter() - started) * 1000:.0f}ms")
    return True


def read_product_price(page: Page, currency: str) -> float | None:
    """Read the price on the product page, if it shows one."""
    element = page.locator(PRODUCT_PRICE).first
    if element.count() == 0:
        log("PRODUCT_PRICE: no match. No price shown, or the selector is outdated if you can see one.")
        return None
    text = element.text_content() or ""
    try:
        return parse_price(text, currency)
    except ValueError:
        log(f"PRODUCT_PRICE: matched, but {text!r} is not a price in {currency}")
        return None


def watch(page: Page, settings: Settings) -> None:
    """Reload and try to buy until an order is placed or the dry run completes."""
    log("Starting reload loop...")
    last_probe: float | None = None
    attempts = 0
    while True:
        if not reload_product(page, str(settings.product_url)):
            time.sleep(0.5)
            continue
        wait_out_captcha(page)

        price = read_product_price(page, settings.currency)
        is_cheap = price is not None and price <= settings.max_price
        log(f"Price {'n/a' if price is None else f'{settings.currency}{price:.2f}'}{' <= limit!' if is_cheap else ''}")

        # The price may only show after Buy Now, so also probe checkout regularly
        probe_due = last_probe is None or time.monotonic() - last_probe >= settings.probe_every_s
        if not (is_cheap or probe_due):
            time.sleep(settings.reload_pause_s)
            continue

        last_probe = time.monotonic()
        attempts += 1
        log(f"Checkout attempt #{attempts} ({'price match' if is_cheap else 'probe'})")
        outcome = try_checkout(page, settings)
        log(f"Result: {outcome}")
        if outcome is Outcome.ORDERED:
            confirm_order(page)
            return
        if outcome is Outcome.DRY_RUN_DONE:
            return
        # Otherwise keep going: stock often returns when other reservations expire


def run(settings: Settings) -> None:
    """Attach to the running browser and watch the deal."""
    log(
        f"Mode: {'DRY RUN' if settings.dry_run else 'REAL PURCHASE'} | "
        f"max item {settings.currency}{settings.max_price:.2f} | max total {settings.currency}{settings.max_total:.2f}"
    )
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(settings.cdp_url)
        page = browser.contexts[0].pages[0]
        block_heavy_assets(page)
        wait_for_start(settings)
        watch(page, settings)
        page.unroute_all(behavior="ignoreErrors")
