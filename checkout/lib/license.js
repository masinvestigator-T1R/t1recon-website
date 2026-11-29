/**
 * Issue TriSecure license tokens (Ed25519) for Stripe fulfillment.
 * Uses Node crypto — private key from TRISECURE_LICENSE_PRIVATE_KEY_PATH.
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

function canonicalPayload(claims) {
  return Buffer.from(JSON.stringify(claims, Object.keys(claims).sort()), "utf8");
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
 * @param {{ label?: string, email?: string, days?: number, seats?: number, orderId?: string }} opts
 */
function issueLicense(opts = {}) {
  const days = opts.days ?? 365;
  const now = Math.floor(Date.now() / 1000);
  const claims = {
    exp: now + days * 86400,
    iat: now,
    label: opts.label || opts.email || "Customer",
    lid: opts.orderId || randomUUID(),
    product: PRODUCT_ID,
    seats: opts.seats ?? 1,
    tier: "top",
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
    expires_at: claims.exp,
    download_url: "/downloads/trisecure/",
    tier: "top",
  };
}

module.exports = { issueLicense, PRODUCT_ID };
