# TriSecure Stripe Checkout — unpublished

**Public offer status: not available on t1recon.com.**

TriSecure has been pulled from the public website until Maxam Scott authorizes a paid launch.

Hard rule: TriSecure must **never** be shown or offered as free, $0, complimentary, or a free trial.

This `checkout/` API is for operator/dev use when the paid offer is ready. Do not wire a live Payment Link or Buy CTA on the public site until authorized. Never invent Stripe links or put secret keys in the repo.

Price ID env (when re-enabled): `STRIPE_PRICE_ID_TRISECURE` (also `STRIPE_PRICE_ID`; legacy `STRIPE_PRICE_ID_TOP_TIER` still accepted). Display amount must remain a real paid price — never $0.

## Security notes (no password rotation / no lockout by default)

This hardening does **not** change Stripe keys, license signing keys, GitHub/Pages credentials, or any existing password.

| Control | Default (existing access kept) | Opt-in tighten |
|---------|--------------------------------|----------------|
| CORS | Empty `CORS_ALLOWED_ORIGINS` → same permissive reflect as before | Set `CORS_ALLOWED_ORIGINS` to a comma list |
| License issue auth | Empty `CHECKOUT_ADMIN_TOKEN` → route stays open as before | Set token; callers send `X-Admin-Token` |
| HSTS | Off (`ENABLE_HSTS` unset/false) | `ENABLE_HSTS=true` behind HTTPS only |

Also: Helmet CSP/frame denial/nosniff/referrer + Permissions-Policy; input sanitization in `lib/sanitize.js`; fulfillment reads reject non-`cs_*` ids. Run `npm audit` after dependency changes. Never commit secrets.
