/**
 * Issue TriSecure license tokens (Ed25519) for Stripe fulfillment.
 *
 * Product model: $29.99 one-time buys one sweep’s access key.
 * Unlocking that sweep’s results; the customer keeps the report forever
 * (exp=0 → no expiry; verifier treats falsy exp as perpetual).
 */
const crypto = require("crypto");
const fs = require("fs");
const { randomUUID } = require("crypto");

const PRODUCT_ID = "trisecure";

function b64url(buf) {
  return Buffer.from(buf)
    .toString("base64")
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/g, "");
}

function loadPrivateKey() {
  const path = process.env.TRISECURE_LICENSE_PRIVATE_KEY_PATH;
  if (!path) {
    throw new Error("TRISECURE_LICENSE_PRIVATE_KEY_PATH is not set");
  }
  const pem = fs.readFileSync(path);
  return crypto.createPrivateKey(pem);
}

/**
 * @param {{ label?: string, email?: string, seats?: number, orderId?: string, sweeps?: number }} opts
 */
function issueLicense(opts = {}) {
  const now = Math.floor(Date.now() / 1000);
  const sweeps = opts.sweeps ?? 1;
  const claims = {
    // 0 = perpetual — report/access key does not expire; no resubscription
    exp: 0,
    iat: now,
    label: opts.label || opts.email || "Customer",
    lid: opts.orderId || randomUUID(),
    product: PRODUCT_ID,
    seats: opts.seats ?? 1,
    sweeps,
    purchase_model: "one_time_sweep_key",
  };
  // Stable key order for signing (match Python sort_keys)
  const ordered = {};
  for (const k of Object.keys(claims).sort()) ordered[k] = claims[k];
  const payload = Buffer.from(JSON.stringify(ordered), "utf8");
  const key = loadPrivateKey();
  const sig = crypto.sign(null, payload, key);
  const token = `${b64url(payload)}.${b64url(sig)}`;
  return {
    license_id: claims.lid,
    token,
    product: PRODUCT_ID,
    expires_at: 0,
    sweeps,
    purchase_model: "one_time_sweep_key",
    note: "One sweep access key; report kept forever (no expiry).",
    download_url: "/downloads/trisecure/",
  };
}

module.exports = { issueLicense, PRODUCT_ID };
