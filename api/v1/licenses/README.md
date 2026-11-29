# License API contract (stub)

Static website today; these JSON shapes document the future license server Tier 1 Recon can host (Cloudflare Worker, small backend, etc.). **No live issuance server ships in this PR.**

## POST `/api/v1/licenses/issue`

Server-only. Called after a confirmed purchase webhook. Never expose the Ed25519 private key to the browser.

Request:

```json
{
  "product": "trisecure-assess",
  "order_id": "ord_123",
  "customer_label": "Acme Inc",
  "email": "buyer@example.com",
  "seats": 1,
  "days": 365
}
```

Response `201`:

```json
{
  "license_id": "uuid",
  "token": "base64url.payload.base64url.sig",
  "product": "trisecure-assess",
  "expires_at": 1827527022,
  "download_url": "/api/v1/downloads/trisecure-assess?license_id=uuid"
}
```

Pricing fields are intentionally absent from this contract.

## POST `/api/v1/licenses/activate`

Optional online bind. Client may still activate offline by pasting the token.

Request:

```json
{
  "token": "…",
  "machine_fingerprint": "hex32"
}
```

Response `200`: `{ "status": "valid", "license_id": "…", "expires_at": 0 }`

## POST `/api/v1/licenses/validate`

Request: `{ "token": "…", "machine_fingerprint": "…" }`  
Response: `{ "status": "valid"|"expired"|"revoked"|"invalid_signature", "message": "…" }`

## Client behaviour

1. Customer purchases on site (commerce TBD; no price shown yet).
2. Server issues signed token via `/issue` and emails it.
3. Customer downloads the package from `/api/v1/downloads/trisecure-assess` (or static `/downloads/trisecure-assess/`).
4. Customer pastes token into TriSecure Assess → Activate license (offline verify with embedded public key).
5. Optional later: periodic `/validate` for revocation.
