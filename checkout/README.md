# TriSecure Stripe Checkout

Hosted Stripe Checkout for **TriSecure**. Pay **$29.99** once. Get one scan on the installable TriSecure program. See findings. Keep the report forever. No monthly plan. Button: **Buy TriSecure**.

For GitHub Pages, prefer a public Stripe **Payment Link** in `assets/trisecure-checkout-config.js` (`paymentLinkUrl`) — no Node server required. Optional: this `checkout/` API creates Checkout Sessions for the same Price.

Price ID env: `STRIPE_PRICE_ID_TRISECURE` (also `STRIPE_PRICE_ID`; legacy `STRIPE_PRICE_ID_TOP_TIER` still accepted).

## Quick start (test mode)

```bash
cd checkout
cp .env.example .env
# Fill STRIPE_SECRET_KEY=sk_test_…  STRIPE_PUBLISHABLE_KEY=pk_test_…
# STRIPE_WEBHOOK_SECRET=whsec_…  STRIPE_PRICE_ID_TRISECURE=price_…  (one-time Price)
# Optional: STRIPE_PAYMENT_LINK_URL=https://buy.stripe.com/…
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
