"""Drive the Amazon checkout from Buy Now to the final order click."""

import enum
import time
from dataclasses import dataclass

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Locator, Page

from amazon_auto_buy.config import Settings
from amazon_auto_buy.notify import alert, log
from amazon_auto_buy.parsing import ORDER_CONFIRMED_RE, is_sold_out, read_total

SCREENSHOT_DIR = "screenshots"
"""Where failure screenshots go. Git-ignored, as they show personal data."""
MAX_CONTINUE_STEPS = 4
"""Give up after clicking through this many intermediate checkout steps."""

ONE_TIME_OPTIONS = (
    "#newAccordionRow_0 .accordion-row-header, "
    "[data-a-accordion-row-name='oneTimeBuyBox'] .accordion-row-header, "
    "#oneTimeBuyBox input[type='radio']"
)
"""One-time purchase option, shown next to a subscription offer."""
BUY_NOW = "#buy-now-button, input[name='submit.buy-now'], input[formaction*='/checkout/entry/buynow']"
"""Buy Now button. Its id changes between Amazon A/B variants, the form action doesn't."""
TURBO_IFRAME = "#turbo-checkout-iframe"
"""Iframe that contains the Turbo Checkout modal."""
TURBO_BUTTON = "#turbo-checkout-pyo-button"
"""Final order button inside the Turbo Checkout iframe."""
PLACE_ORDER = (
    "input[name='placeYourOrder1'], #submitOrderButtonId input, #bottomSubmitOrderButtonId input, #placeOrder input"
)
"""Final order button of the full checkout."""
CONTINUE = "#checkout-primary-continue-button-id input, #checkout-secondary-continue-button-id input"
"""'Weiter' button on intermediate full checkout steps (item problems, address, payment)."""


class Outcome(enum.StrEnum):
    """Result of one checkout attempt."""

    ORDERED = "ordered"
    DRY_RUN_DONE = "dry_run_done"
    SOLD_OUT = "sold_out"
    TOO_EXPENSIVE = "too_expensive"
    FAILED = "failed"


@dataclass(frozen=True)
class CheckoutStep:
    """What the checkout currently shows."""

    kind: str
    button: Locator
    text: str
    is_final: bool


def is_captcha(page: Page) -> bool:
    """Tell whether Amazon is showing a captcha."""
    try:
        return "validateCaptcha" in page.url or page.locator("form[action*='validateCaptcha']").count() > 0
    except PlaywrightError:
        return False


def wait_out_captcha(page: Page) -> None:
    """Block until the user has solved the captcha, if there is one."""
    if not is_captcha(page):
        return
    alert("Captcha! Solve it in the browser.")
    while is_captcha(page):
        time.sleep(0.5)
    log("Captcha solved, continuing.")


def js_click(locator: Locator) -> None:
    """Click via JS, which ignores overlays that intercept real mouse clicks."""
    locator.evaluate("el => el.click()")


def is_within_limits(text: str, kind: str, product_price: float | None, settings: Settings) -> bool:
    """Final safety check on the checkout total."""
    total = read_total(text)
    if total is not None:
        log(f"{kind}: checkout total €{total:.2f} (limit €{settings.max_total:.2f})")
        return total <= settings.max_total

    # Unreadable total: only proceed if the product page already showed a price under the limit
    if product_price is not None and product_price <= settings.max_price:
        log(f"{kind}: total not readable, product page was €{product_price:.2f} -> OK")
        return True
    log(f"{kind}: total not readable and no cheap product price -> skip")
    return False


def click_order_button(button: Locator) -> None:
    """Click the order button. Never raises, because the caller must not retry.

    A failed click may still have reached Amazon, so retrying could order twice.
    """
    try:
        button.click(timeout=3000)
    except PlaywrightError:
        try:
            js_click(button)
        except PlaywrightError as e:
            log(f"Order click state unclear ({e.__class__.__name__}), not retrying")
    alert("Order button clicked!")


def place_or_skip(step: CheckoutStep, product_price: float | None, settings: Settings) -> Outcome:
    """Place the order if it is within the limits and this is not a dry run."""
    if not is_within_limits(step.text, step.kind, product_price, settings):
        return Outcome.TOO_EXPENSIVE
    if settings.dry_run:
        log("DRY RUN: would click the order button now. Not buying.")
        return Outcome.DRY_RUN_DONE
    click_order_button(step.button)
    return Outcome.ORDERED


def find_step(page: Page) -> CheckoutStep | None:
    """Detect the current checkout step, or None while the page is still loading."""
    turbo_frame = page.frame_locator(TURBO_IFRAME)
    turbo_button = turbo_frame.locator(TURBO_BUTTON).first
    if page.locator(TURBO_IFRAME).count() > 0 and turbo_button.is_visible():
        return CheckoutStep("turbo", turbo_button, turbo_frame.locator("body").inner_text(), is_final=True)

    if "/checkout/" not in page.url and "/gp/buy/" not in page.url:
        return None
    text = page.locator("body").inner_text()
    place_order = page.locator(PLACE_ORDER).first
    if place_order.is_visible():
        return CheckoutStep("checkout", place_order, text, is_final=True)
    proceed = page.locator(CONTINUE).first
    if proceed.is_visible():
        return CheckoutStep("continue", proceed, text, is_final=False)
    return None


def selector_state(locator: Locator) -> str:
    """Describe what a selector currently matches. Never raises."""
    try:
        if locator.count() == 0:
            return "no match"
        return "visible" if locator.first.is_visible() else "hidden"
    except PlaywrightError as e:
        return f"unknown ({e.__class__.__name__})"


def log_selector_states(page: Page) -> None:
    """Log what each checkout selector matches, to spot outdated ones. Never raises."""
    log(f"Stuck at {page.url.partition('?')[0]}. If the page looks fine, a selector may be outdated:")
    selectors = {
        "TURBO_IFRAME": page.locator(TURBO_IFRAME),
        "TURBO_BUTTON": page.frame_locator(TURBO_IFRAME).locator(TURBO_BUTTON),
        "PLACE_ORDER": page.locator(PLACE_ORDER),
        "CONTINUE": page.locator(CONTINUE),
    }
    for name, locator in selectors.items():
        log(f"  {name}: {selector_state(locator)}")


def click_continue(page: Page, button: Locator) -> None:
    """Click 'Weiter' and wait up to 5 s for the step to change."""
    log("Checkout step -> clicking 'Weiter'")
    url_before = page.url
    js_click(button)
    for _ in range(50):
        time.sleep(0.1)
        if page.url != url_before or not button.is_visible():
            return


def start_checkout(page: Page) -> bool:
    """Click Buy Now. Returns False if there is no such button."""
    one_time = page.locator(ONE_TIME_OPTIONS).first
    if one_time.count() > 0 and one_time.is_visible():
        log("Selecting one-time purchase option")
        js_click(one_time)
        time.sleep(0.3)

    buy_now = page.locator(BUY_NOW).first
    if buy_now.count() == 0:
        log("BUY_NOW: no match. Sold out, or the selector is outdated if you can see the button.")
        return False
    js_click(buy_now)
    return True


def try_checkout(page: Page, product_price: float | None, settings: Settings) -> Outcome:
    """Click Buy Now and push through checkout."""
    if not start_checkout(page):
        return Outcome.SOLD_OUT

    continues = 0
    deadline = time.monotonic() + settings.checkout_timeout_s
    while time.monotonic() < deadline:
        try:
            wait_out_captcha(page)
            step = find_step(page)
            if step is not None:
                if is_sold_out(step.text):
                    return Outcome.SOLD_OUT
                if step.is_final:
                    return place_or_skip(step, product_price, settings)
                if continues >= MAX_CONTINUE_STEPS:
                    return Outcome.FAILED
                continues += 1
                click_continue(page, step.button)
                continue
        except PlaywrightError:
            pass  # page is mid-navigation, just poll again
        time.sleep(0.1)

    log_selector_states(page)
    page.screenshot(path=f"{SCREENSHOT_DIR}/checkout_failed_{int(time.time())}.png")
    return Outcome.FAILED


def confirm_order(page: Page) -> None:
    """Wait for the thank-you page so we know the order really went through."""
    for _ in range(100):
        try:
            if "thankyou" in page.url or ORDER_CONFIRMED_RE.search(page.locator("body").inner_text()):
                alert("Order confirmed!")
                return
        except PlaywrightError:
            pass  # page is mid-navigation, just poll again
        time.sleep(0.1)
    alert("Order clicked but no confirmation page seen. Check your orders!")
    page.screenshot(path=f"{SCREENSHOT_DIR}/after_order.png")
