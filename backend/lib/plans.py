"""Pro plans (F16.1b). Prices are set on the server, never by the browser, and default to the ₹1 test prices.

The owner sets the real prices with PRO_MONTHLY_PAISE and PRO_YEARLY_PAISE (whole paise: ₹199 is 19900) and the
names shown on Razorpay's checkout and invoices with PRO_MONTHLY_NAME and PRO_YEARLY_NAME. A changed price makes a
new Razorpay plan for new subscribers; people already subscribed stay on the price they signed up at."""

import logging
import os

logger = logging.getLogger(__name__)

CURRENCY = "INR"  # Razorpay subscriptions by UPI are INR only; other currencies work on cards alone (docs/payments.md)
MIN_PAISE = 100   # ₹1, the lowest price tested with Razorpay so far
DEFAULTS = {
    "monthly": {"period": "monthly", "interval": 1, "amount": 100, "name": "Fintech Problem Radar Pro — monthly",
                "total_count": 120},
    "yearly": {"period": "yearly", "interval": 1, "amount": 100, "name": "Fintech Problem Radar Pro — yearly",
               "total_count": 10},
}


def _amount(plan: str) -> int:
    raw = os.environ.get(f"PRO_{plan.upper()}_PAISE", "").strip()
    if not raw:
        return DEFAULTS[plan]["amount"]
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value < MIN_PAISE:
        logger.error("PRO_%s_PAISE=%r is not a whole number of paise of at least %d; using the default",
                     plan.upper(), raw, MIN_PAISE)
        return DEFAULTS[plan]["amount"]
    return value


def plan(key: str) -> dict:
    name = os.environ.get(f"PRO_{key.upper()}_NAME", "").strip()[:100] or DEFAULTS[key]["name"]
    return {**DEFAULTS[key], "amount": _amount(key), "name": name, "currency": CURRENCY}


def all_plans() -> dict[str, dict]:
    return {key: plan(key) for key in DEFAULTS}
