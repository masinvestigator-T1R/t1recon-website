# TriSecure Stripe Checkout — unpublished

**Public offer status: not available on t1recon.com.**

TriSecure has been pulled from the public website until Maxam Scott authorizes a paid launch.

Hard rule: TriSecure must **never** be shown or offered as free, $0, complimentary, or a free trial.

This `checkout/` API is for operator/dev use when the paid offer is ready. Do not wire a live Payment Link or Buy CTA on the public site until authorized. Never invent Stripe links or put secret keys in the repo.

Price ID env (when re-enabled): `STRIPE_PRICE_ID_TRISECURE` (also `STRIPE_PRICE_ID`; legacy `STRIPE_PRICE_ID_TOP_TIER` still accepted). Display amount must remain a real paid price — never $0.

## Security notes

- Responses use Helmet (CSP, HSTS, frame denial, nosniff, referrer policy) plus a Permissions-Policy header.
- Browser CORS is allowlisted to `SITE_URL` (and optional `CORS_ALLOWED_ORIGINS`). Do not set `origin: true`.
- `POST /api/v1/licenses/issue` is disabled until `CHECKOUT_ADMIN_TOKEN` is set; callers must send `X-Admin-Token`.
- Emails and Stripe session ids are sanitized (`lib/sanitize.js`). Fulfillment reads reject non-`cs_*` ids.
- Run `npm audit` after dependency changes. Never commit secrets.
