# Applying HTTP security headers on GitHub Pages

GitHub Pages serves static files and does **not** honour a repo-root `_headers` file by itself. This repository still ships `_headers` for Cloudflare Pages / Netlify-compatible frontends, and every HTML page includes a CSP meta fallback.

## Recommended: Cloudflare in front of t1recon.com

1. Proxy `t1recon.com` through Cloudflare (orange-cloud DNS).
2. Add a **Configuration Rule** or **Transform Rule → Modify Response Header** that sets:

| Header | Value |
|--------|--------|
| `Content-Security-Policy` | Match `_headers` (see repo root) |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload` |
| `X-Frame-Options` | `DENY` |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | `accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=(), interest-cohort=()` |

3. Enable **Always Use HTTPS** and consider HSTS preload after verifying subdomains.

Without a CDN or custom host that injects these headers, browsers still get CSP + referrer policy from HTML meta tags; HSTS, `X-Frame-Options`, and `Permissions-Policy` require real HTTP response headers.
