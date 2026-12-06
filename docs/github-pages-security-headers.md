# Edge security headers for t1recon.com (GitHub Pages)

**Access rule:** Do not change passwords, API keys, GitHub login, registrar login, or Cloudflare login. DNS / CDN config only. Keep HSTS off until you choose to turn it on.

## What serves the site today (verified)

| Fact | Evidence |
|------|----------|
| Host | **GitHub Pages** (`main` / `/`), custom domain `t1recon.com` |
| Apex A | `185.199.108–111.153` (GitHub Pages anycast) |
| `www` | `CNAME` → `masinvestigator-t1r.github.io.` |
| DNS NS | `ns85.worldnic.com` / `ns86.worldnic.com` (**Network Solutions**) |
| Edge | `server: GitHub.com`, `via: 1.1 varnish`, `x-fastly-request-id` (**Fastly**, GitHub’s CDN — not Cloudflare) |
| Express | **Not** fronting the public site (`/api/health` → 404). Helmet never runs for visitors. |
| Repo `_headers` | Present but **ignored** by GitHub Pages |

## What visitors get today

**HTTP response headers (edge):** none of CSP, HSTS, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy.

**HTML body (works without edge headers):**

- `<meta http-equiv="Content-Security-Policy" …>` — browsers enforce most CSP directives from meta
- `<meta name="referrer" content="strict-origin-when-cross-origin">`
- `frame-ancestors` in a **meta** CSP is **ignored** by browsers (console warning only) — clickjacking denial needs a real header

## Why a repo-only PR cannot fix edge headers

GitHub Pages has no supported mechanism (`_headers`, `vercel.json`, `netlify.toml`, or Actions) to set custom response headers on `t1recon.com`. Those files only apply if you move/proxy the site to a host that reads them (Cloudflare Pages, Netlify, etc.) or put a CDN in front that injects headers.

---

## Maxam steps: Cloudflare proxy (recommended; no password changes)

Use your **existing** Cloudflare and Network Solutions logins. Do not reset passwords.

### A. Add the site to Cloudflare (DNS only)

1. Log into Cloudflare → **Add a site** → `t1recon.com`.
2. Choose a plan (Free is enough for header rules).
3. Cloudflare shows two nameservers (example shape: `ada.ns.cloudflare.com` / `bob.ns.cloudflare.com`) — copy **your** pair.
4. At **Network Solutions** (where `worldnic` NS live) → DNS / Nameservers → change NS to the Cloudflare pair Cloudflare showed you.
5. Wait until Cloudflare marks the zone **Active** (often minutes–hours). Apex should still resolve; GitHub Pages custom domain stays as-is.
6. In Cloudflare DNS, ensure records that point at GitHub Pages are **proxied** (orange cloud):
   - Apex `A` ×4 → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` (proxied), **or** follow Cloudflare’s GitHub Pages guidance if it offers CNAME flattening to `masinvestigator-t1r.github.io`
   - `www` `CNAME` → `masinvestigator-t1r.github.io` (proxied)

Do **not** delete the GitHub Pages custom domain or HTTPS cert in GitHub. Do **not** change GitHub account credentials.

### B. Response header transform (HSTS **off**)

Cloudflare → **Rules** → **Transform Rules** → **Modify Response Header** → Create rule:

- **Name:** `t1recon security headers (no HSTS)`
- **When:** `(http.host eq "t1recon.com") or (http.host eq "www.t1recon.com")`
- **Then** set these headers (exact values):

| Header name | Value |
|-------------|--------|
| `Content-Security-Policy` | `default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self' mailto:; img-src 'self' data:; font-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; upgrade-insecure-requests` |
| `X-Frame-Options` | `DENY` |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | `accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=(), interest-cohort=()` |
| `Cross-Origin-Opener-Policy` | `same-origin` |
| `Cross-Origin-Resource-Policy` | `same-origin` |

**Do not add `Strict-Transport-Security` yet.** GitHub Pages already enforces HTTPS (`https_enforced: true`); adding HSTS is optional later and can be reversed only slowly once browsers cache it.

### C. Verify (you or an agent)

```bash
curl -sI https://t1recon.com/ | tr -d '\r' | grep -iE 'content-security-policy|x-frame-options|x-content-type-options|referrer-policy|permissions-policy|strict-transport-security|cf-ray'
```

Expect CSP / X-Frame-Options / nosniff / Referrer-Policy / Permissions-Policy **present**, HSTS **absent**, and usually a `cf-ray` header once proxied.

### D. Optional later — HSTS (only when you choose)

After B+C look good for a while, add a **separate** rule setting:

`Strict-Transport-Security: max-age=31536000; includeSubDomains`

Omit `preload` unless you intentionally submit to the HSTS preload list.

---

## Alternatives (also Maxam-only)

| Option | Effect | Notes |
|--------|--------|-------|
| Stay on GitHub Pages alone | Meta CSP only | Current state; no edge headers possible from the repo |
| Move site to Cloudflare Pages | `_headers` in this repo would apply | Larger cutover; keep same GitHub repo source if desired |
| Move to Netlify | `_headers` / `netlify.toml` | Same: hosting change, Maxam console only |

## Express Helmet note

`checkout/` Helmet headers apply **only** when that Node process is the HTTP server for a request. The public marketing site is static GitHub Pages; Helmet does **not** protect `https://t1recon.com/` visitors.
