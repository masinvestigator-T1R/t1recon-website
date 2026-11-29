/**
 * Persist fulfillment after checkout.session.completed.
 * One payment → one sweep access key; report kept forever (no expiry).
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
    seats: 1,
    sweeps: 1,
  });

  const record = {
    fulfilled_at: new Date().toISOString(),
    stripe_session_id: session.id,
    payment_status: session.payment_status,
    email,
    label,
    product: "trisecure",
    purchase_model: "one_time_sweep_key",
    sweeps: 1,
    report_expires: false,
    license,
    packages: [
      "TriSecure-linux-x86_64",
      "TriSecure-cli-linux-x86_64",
      "TriSecure-courseware.zip",
    ],
    download_path: "/downloads/trisecure/",
    success_page: "/products/trisecure-success.html",
    note:
      "One $29.99 payment → one sweep access key. Activate in TriSecure; run the sweep; keep the report forever. Email delivery is a stub.",
  };

  const file = path.join(fulfillmentDir(), `${session.id}.json`);
  fs.writeFileSync(file, JSON.stringify(record, null, 2) + "\n", { mode: 0o600 });
  return record;
}

function readFulfillment(sessionId) {
  const file = path.join(fulfillmentDir(), `${sessionId}.json`);
  if (!fs.existsSync(file)) return null;
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

module.exports = { fulfillCheckoutSession, readFulfillment, fulfillmentDir };
