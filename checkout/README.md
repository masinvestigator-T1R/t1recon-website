# TriSecure Stripe Checkout

Hosted Stripe Checkout for **TriSecure** (fraud-awareness trainer). One-time purchase **$29.99**; one scan per purchase; no subscriptions or multiple tiers. CTA: **Buy TriSecure**. Stripe Price ID via `STRIPE_PRICE_ID_TOP_TIER`; display defaults to `$29.99`.

## Quick start (test mode)

```bash
cd checkout
cp .env.example .env
# Fill STRIPE_SECRET_KEY=sk_test_…  STRIPE_PUBLISHABLE_KEY=pk_test_…
# STRIPE_WEBHOOK_SECRET=whsec_…  STRIPE_PRICE_ID_TOP_TIER=price_…  (one-time Price)
npm install
npm start
```

Forward webhooks locally:

```bash
stripe listen --forward-to localhost:4242/api/webhooks/stripe
```

Serve the static site (another terminal):

```bash
cd .. && python3 -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/trisecure.html` → **Buy TriSecure**.

## Live mode

Replace test keys with `sk_live_…` / `pk_live_…`, set `STRIPE_MODE=live`, create a live one-time Price, and point the webhook endpoint at your deployed `/api/webhooks/stripe`.

## Payouts

Link the receiving bank in **Stripe Dashboard → Settings → Payouts / Bank accounts**. Do not put bank numbers in this repo. See Project store `docs/stripe-setup-trisecure.md`.
