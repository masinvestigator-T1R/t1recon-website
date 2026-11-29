# TriSecure Stripe Checkout

**$29.99** one-time — same Stripe Product/Price for the **website** and the **in-app** paywall.

One payment → one sweep access key → unlock that sweep’s results → **keep the report forever** (no expiry, no subscription).

## Static-friendly (GitHub Pages)

1. Create Product **TriSecure** + one-time Price **$29.99** (prefer **CAD**; USD if CA account cannot present CAD).
2. Create a **Payment Link** on that Price; set after-completion redirect to  
   `https://t1recon.com/products/trisecure-success.html`
3. Paste the Payment Link into `assets/trisecure-checkout-config.js` → `paymentLinkUrl`  
   (Payment Links are public buy URLs — not secrets.)
4. **Buy TriSecure** on `/trisecure.html` opens that link with no Node server required.

Optional: run this `checkout/` API for session creation + webhook license issuance.

## Create Product/Price via API (when `STRIPE_SECRET_KEY` is set)

```bash
cd checkout
cp .env.example .env   # fill STRIPE_SECRET_KEY=sk_test_…
npm install
node scripts/create-stripe-product.js
```

Prints Product ID, Price ID, Payment Link, and currency used (CAD preferred, USD fallback).

## Checkout API (test mode)

```bash
cd checkout
cp .env.example .env
# STRIPE_SECRET_KEY  STRIPE_PUBLISHABLE_KEY  STRIPE_WEBHOOK_SECRET
# STRIPE_PRICE_ID=price_…   (same Price as Payment Link / in-app)
npm install
npm start
```

```bash
stripe listen --forward-to localhost:4242/api/webhooks/stripe
```

Serve the site: `python3 -m http.server 8000 --bind 127.0.0.1` → `/trisecure.html` → **Buy TriSecure**.

## In-app (same Price)

Set env on the operator machine / packaging (never commit secrets):

| Env | Purpose |
|-----|---------|
| `TRISECURE_PAYMENT_LINK_URL` or `STRIPE_PAYMENT_LINK_URL` | Open same Payment Link from the app |
| `TRISECURE_CHECKOUT_API_URL` or `CHECKOUT_PUBLIC_URL` | Optional session API |
| `STRIPE_SECRET_KEY` | **Server only** (`checkout/`) — never in the desktop app |

App flow: **Buy TriSecure** → activate access key → **Run preventative sweep** (consumes one credit) → report saved forever.

## Dashboard steps (no secret key in this environment)

1. [Stripe Dashboard → Products](https://dashboard.stripe.com/products) → Add product **TriSecure**
2. One-time price **29.99** CAD (or USD) — not recurring
3. Payment Links → create from that Price → after completion →  
   `https://t1recon.com/products/trisecure-success.html`
4. Developers → Webhooks → `checkout.session.completed` → your `/api/webhooks/stripe` (if using the Node fulfiller)
5. Put `STRIPE_PRICE_ID`, keys, and webhook secret in `checkout/.env` only
6. Paste Payment Link into `assets/trisecure-checkout-config.js`

## Payouts

Link the bank in **Stripe → Settings → Payouts**. Never put bank numbers in this repo.
