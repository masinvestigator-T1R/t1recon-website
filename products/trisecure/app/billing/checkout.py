"""
Open Stripe Checkout for TriSecure — same Product/Price as the website ($29.99).

Secrets (sk_…) never ship in the app. The desktop client either:
  1. Opens a public Payment Link (TRISECURE_PAYMENT_LINK_URL / STRIPE_PAYMENT_LINK_URL), or
  2. POSTs to the checkout API (TRISECURE_CHECKOUT_API_URL) which holds the secret key.

One payment → one sweep access key → permanent report.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import webbrowser
from dataclasses import dataclass
from typing import Optional, Tuple

PRICE_DISPLAY = "$29.99"
CTA_LABEL = "Buy TriSecure"
DEFAULT_SITE = "https://t1recon.com"
DEFAULT_SUCCESS = f"{DEFAULT_SITE}/products/trisecure-success.html"


@dataclass
class CheckoutConfig:
    payment_link_url: str = ""
    checkout_api_url: str = ""
    publishable_key: str = ""
    display_amount: str = PRICE_DISPLAY
    currency_label: str = "CAD"


def checkout_config_from_env() -> CheckoutConfig:
    return CheckoutConfig(
        payment_link_url=(
            os.environ.get("TRISECURE_PAYMENT_LINK_URL")
            or os.environ.get("STRIPE_PAYMENT_LINK_URL")
            or ""
        ).strip(),
        checkout_api_url=(
            os.environ.get("TRISECURE_CHECKOUT_API_URL")
            or os.environ.get("CHECKOUT_PUBLIC_URL")
            or ""
        ).strip().rstrip("/"),
        publishable_key=(
            os.environ.get("TRISECURE_STRIPE_PUBLISHABLE_KEY")
            or os.environ.get("STRIPE_PUBLISHABLE_KEY")
            or ""
        ).strip(),
        display_amount=(
            os.environ.get("TRISECURE_DISPLAY_AMOUNT")
            or os.environ.get("STRIPE_DISPLAY_AMOUNT")
            or PRICE_DISPLAY
        ).strip()
        or PRICE_DISPLAY,
        currency_label=(
            os.environ.get("TRISECURE_CURRENCY_LABEL")
            or os.environ.get("STRIPE_CURRENCY_LABEL")
            or "CAD"
        ).strip()
        or "CAD",
    )


def _post_json(url: str, body: dict) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def open_buy_trisecure(
    email: Optional[str] = None,
    config: Optional[CheckoutConfig] = None,
) -> Tuple[bool, str]:
    """
    Start purchase for one sweep ($29.99). Returns (ok, message_or_url).
    Prefer Payment Link (static-friendly); else Checkout Session via API.
    """
    cfg = config or checkout_config_from_env()

    if cfg.payment_link_url:
        webbrowser.open(cfg.payment_link_url)
        return True, cfg.payment_link_url

    if cfg.checkout_api_url:
        try:
            payload = _post_json(
                f"{cfg.checkout_api_url}/api/checkout/trisecure",
                {"email": email, "source": "in_app"},
            )
            url = payload.get("url")
            if not url:
                return False, payload.get("message") or "Checkout API returned no URL."
            webbrowser.open(url)
            return True, url
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", errors="replace")
            return False, f"Checkout API error {err.code}: {detail}"
        except Exception as err:  # noqa: BLE001 — surface to UI
            return False, f"Could not reach checkout API: {err}"

    # Last resort: product page on the live site
    webbrowser.open(f"{DEFAULT_SITE}/trisecure.html")
    return True, (
        f"Opened {DEFAULT_SITE}/trisecure.html — set TRISECURE_PAYMENT_LINK_URL "
        f"(same Stripe $29.99 Price as the website) for direct Checkout."
    )
