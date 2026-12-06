/**
 * Persist fulfillment records after checkout.session.completed.
 * Stub: writes JSON under FULFILLMENT_DIR; production would email the token.
 */
const fs = require("fs");
const path = require("path");
const { issueLicense } = require("./license");

function fulfillmentDir() {
  const dir = process.env.FULFILLMENT_DIR || path.join(__dirname, "..", "data", "fulfillments");
  fs.mkdirSync(dir, { recursive: true });
  return dir;
}

/**
 * @param {import('stripe').Stripe.Checkout.Session} session
 */
function fulfillCheckoutSession(session) {
  const email = session.customer_details?.email || session.customer_email || "";
  const label = session.customer_details?.name || email || "Customer";
  const orderId = session.id;
  const license = issueLicense({
    label,
    email,
    orderId,
    days: 365,
    seats: 1,
  });

  const record = {
    fulfilled_at: new Date().toISOString(),
    stripe_session_id: session.id,
    payment_status: session.payment_status,
    email,
    label,
    product: "trisecure",
    license,
    packages: [
      "TriSecure-linux-x86_64",
      "TriSecure-cli-linux-x86_64",
      "TriSecure-courseware.zip",
    ],
    download_path: "/downloads/trisecure/",
    success_page: "/products/trisecure-success.html",
    note: "Email delivery is a stub — token stored for operator retrieval / future mailer.",
  };

  const file = path.join(fulfillmentDir(), `${session.id}.json`);
  fs.writeFileSync(file, JSON.stringify(record, null, 2) + "\n", { mode: 0o600 });
  return record;
}

function readFulfillment(sessionId) {
  // Defensive: only allow Stripe Checkout session id shape (no path separators)
  if (typeof sessionId !== "string" || !/^cs_[a-zA-Z0-9_]+$/.test(sessionId)) {
    return null;
  }
  const dir = fulfillmentDir();
  const file = path.join(dir, `${sessionId}.json`);
  const resolved = path.resolve(file);
  if (!resolved.startsWith(path.resolve(dir) + path.sep)) {
    return null;
  }
  if (!fs.existsSync(resolved)) return null;
  return JSON.parse(fs.readFileSync(resolved, "utf8"));
}

module.exports = { fulfillCheckoutSession, readFulfillment, fulfillmentDir };
