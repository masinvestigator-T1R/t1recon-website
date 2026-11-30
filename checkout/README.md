# TriSecure Stripe Checkout

**$29.99** one-time — same Stripe Product/Price for the **website** and the **in-app** paywall.

One payment → one scan → unlock results → **keep the report forever** (no expiry, no subscription).  
CTA: **Buy TriSecure**.

## Static-friendly (GitHub Pages)

1. Create Product **TriSecure** + one-time Price **$29.99** (prefer **CAD**; USD if CA account cannot present CAD).
2. Create a **Payment Link** on that Price; after-completion redirect:  
   `https://t1recon.com/products/trisecure-success.html?session_id={CHECKOUT_SESSION_ID}`
3. Paste the Payment Link into `assets/trisecure-checkout-config.js` → `paymentLinkUrl`  
   (Payment Links are public buy URLs — **not** secrets. Never put `sk_` / `whsec_` in the repo.)
4. **Buy TriSecure** on `/trisecure.html` opens that link with **no Node server** required.

Optional: run this `checkout/` API for Checkout Sessions + webhook purchase-code issuance.

## Create Product/Price via API (when `STRIPE_SECRET_KEY` is set)

```bash
cd checkout
cp .env.example .env   # fill STRIPE_SECRET_KEY=sk_test_…
npm install
npm run create-product
```

Prints Product ID, Price ID, Payment Link, and currency (CAD preferred, USD fallback).  
Do **not** use this script to change payout bank settings.

## Checkout API (test mode)

```bash
cd checkout
cp .env.example .env
# STRIPE_SECRET_KEY  STRIPE_PUBLISHABLE_KEY  STRIPE_WEBHOOK_SECRET
# STRIPE_PRICE_ID_TRISECURE=price_…   (same Price as Payment Link / in-app)
npm install
npm start
```

```bash
stripe listen --forward-to localhost:4242/api/webhooks/stripe
```

Serve the site: `python3 -m http.server 8000 --bind 127.0.0.1` → `/trisecure.html` → **Buy TriSecure**.

Price ID env: `STRIPE_PRICE_ID_TRISECURE` (also `STRIPE_PRICE_ID`; legacy `STRIPE_PRICE_ID_TOP_TIER` still accepted).

## In-app (same Price)

| Env | Purpose |
|-----|---------|
| `TRISECURE_PAYMENT_LINK_URL` or `STRIPE_PAYMENT_LINK_URL` | Open same Payment Link from the app |
| `TRISECURE_CHECKOUT_API_URL` or `CHECKOUT_PUBLIC_URL` | Optional session API |
| `STRIPE_SECRET_KEY` | **Server only** (`checkout/`) — never in the desktop app |

App flow: **Buy TriSecure** → enter purchase code → run one scan → keep report forever.

## Dashboard steps (no secret key / agents must not change Dashboard)

1. [Products](https://dashboard.stripe.com/products) → add **TriSecure**
2. One-time price **29.99** CAD (or USD) — not recurring
3. Payment Links → from that Price → after completion → success URL above
4. Webhooks (optional): `checkout.session.completed` → `/api/webhooks/stripe`
5. Put keys + `STRIPE_PRICE_ID_TRISECURE` in `checkout/.env` only
6. Paste Payment Link into `assets/trisecure-checkout-config.js`

## Payouts (void cheque only)

Maxam links the receiving account in **Stripe Dashboard → Settings → Payouts / Bank accounts and scheduling** using **transit (5) / institution (3) / account** from the TD void cheque (`docs/TDDocument_2_void-check.pdf` in the Project store).  

Do **not** use debit card or Access Card images. Do **not** put account numbers in git. Agents must **not** change Dashboard bank settings.
