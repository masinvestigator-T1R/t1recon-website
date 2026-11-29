/**
 * TriSecure — Stripe Checkout API (one-time $29.99; one sweep per payment)
 *
 * Same Stripe Product/Price as the in-app paywall and static Payment Link.
 *
 * Endpoints:
 *   GET  /api/config                 — publishable key + display ($29.99); no secrets
 *   POST /api/checkout/trisecure     — create Checkout Session (mode=payment)
 *   POST /api/checkout/top-tier      — alias (compat)
 *   POST /api/webhooks/stripe        — checkout.session.completed → one-sweep access key
 *   GET  /api/fulfillment/:id        — fetch fulfillment by session id
 *
 * Secrets only via environment. Prefer CAD; document USD if CA account unavailable.
 */
require("dotenv").config();
const express = require("express");
const cors = require("cors");
const Stripe = require("stripe");
const { fulfillCheckoutSession, readFulfillment } = require("./lib/fulfillment");

const PORT = Number(process.env.PORT || 4242);
const SITE_URL = (process.env.SITE_URL || "https://t1recon.com").replace(/\/$/, "");
const MODE = process.env.STRIPE_MODE || "test";
const DISPLAY_AMOUNT =
  (process.env.STRIPE_DISPLAY_AMOUNT ||
    process.env.STRIPE_TOP_TIER_DISPLAY_AMOUNT ||
    "$29.99").trim() || "$29.99";
const CURRENCY_LABEL = (process.env.STRIPE_CURRENCY_LABEL || "CAD").trim() || "CAD";

function requireEnv(name) {
  const v = process.env[name];
  if (!v) throw new Error(`Missing required env: ${name}`);
  return v;
}

/** Shared Price ID — website + in-app use the same one-time $29.99 Price. */
function priceId() {
  return (
    process.env.STRIPE_PRICE_ID ||
    process.env.STRIPE_PRICE_ID_TOP_TIER ||
    ""
  );
}

const app = express();
app.use(cors({ origin: true }));

app.post(
  "/api/webhooks/stripe",
  express.raw({ type: "application/json" }),
  async (req, res) => {
    const stripe = new Stripe(requireEnv("STRIPE_SECRET_KEY"));
    const sig = req.headers["stripe-signature"];
    let event;
    try {
      event = stripe.webhooks.constructEvent(
        req.body,
        sig,
        requireEnv("STRIPE_WEBHOOK_SECRET")
      );
    } catch (err) {
      console.error("Webhook signature verification failed:", err.message);
      return res.status(400).send(`Webhook Error: ${err.message}`);
    }

    if (event.type === "checkout.session.completed") {
      const session = event.data.object;
      try {
        const record = fulfillCheckoutSession(session);
        console.log(
          "Fulfilled TriSecure one-sweep key:",
          session.id,
          record.license.license_id
        );
      } catch (err) {
        console.error("Fulfillment failed:", err);
        return res.status(500).json({ error: "fulfillment_failed" });
      }
    }

    res.json({ received: true });
  }
);

app.use(express.json());

app.get("/api/health", (_req, res) => {
  res.json({
    ok: true,
    product: "trisecure",
    mode: MODE,
    amount: DISPLAY_AMOUNT,
    currency: CURRENCY_LABEL,
    purchase_model: "one_time_sweep_key",
  });
});

app.get("/api/config", (_req, res) => {
  const price = priceId();
  res.json({
    product: "trisecure",
    mode: MODE,
    publishableKey: process.env.STRIPE_PUBLISHABLE_KEY || "",
    displayAmount: DISPLAY_AMOUNT,
    currencyLabel: CURRENCY_LABEL,
    priceConfigured: Boolean(price),
    priceIdHint: price ? price.slice(0, 8) + "…" : "",
    purchaseModel: "one_time_sweep_key",
    sweepsPerPurchase: 1,
    reportExpires: false,
    paymentLinkUrl: process.env.STRIPE_PAYMENT_LINK_URL || "",
    ctaLabel: "Buy TriSecure",
  });
});

async function createTrisecureSession(req, res) {
  try {
    const stripe = new Stripe(requireEnv("STRIPE_SECRET_KEY"));
    const price = priceId();
    if (!price) {
      throw new Error(
        "Missing STRIPE_PRICE_ID (or STRIPE_PRICE_ID_TOP_TIER). Create the $29.99 one-time Price first."
      );
    }
    const email = (req.body && req.body.email) || undefined;
    const source = (req.body && req.body.source) || "website";

    const session = await stripe.checkout.sessions.create({
      mode: "payment",
      line_items: [{ price, quantity: 1 }],
      success_url: `${SITE_URL}/products/trisecure-success.html?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${SITE_URL}/trisecure.html?canceled=1`,
      customer_email: email,
      metadata: {
        product: "trisecure",
        purchase_model: "one_time_sweep_key",
        sweeps: "1",
        report_expires: "false",
        source: String(source),
      },
      payment_intent_data: {
        metadata: {
          product: "trisecure",
          purchase_model: "one_time_sweep_key",
          sweeps: "1",
          source: String(source),
        },
      },
    });

    res.json({
      id: session.id,
      url: session.url,
      mode: MODE,
      amount: DISPLAY_AMOUNT,
      currency: CURRENCY_LABEL,
    });
  } catch (err) {
    console.error("Checkout session error:", err.message);
    res.status(500).json({ error: "checkout_session_failed", message: err.message });
  }
}

app.post("/api/checkout/trisecure", createTrisecureSession);
app.post("/api/checkout/top-tier", createTrisecureSession);

app.get("/api/fulfillment/:sessionId", (req, res) => {
  const record = readFulfillment(req.params.sessionId);
  if (!record) {
    return res.status(404).json({
      error: "not_ready",
      message:
        "Fulfillment not found yet — webhook may still be processing. Refresh shortly.",
    });
  }
  res.json({
    product: record.product,
    purchase_model: record.purchase_model,
    sweeps: record.sweeps,
    report_expires: record.report_expires,
    email: record.email,
    license_id: record.license.license_id,
    token: record.license.token,
    expires_at: record.license.expires_at,
    download_path: record.download_path,
    packages: record.packages,
    note: record.note,
  });
});

app.post("/api/v1/licenses/issue", (req, res) => {
  try {
    const { issueLicense } = require("./lib/license");
    const body = req.body || {};
    if (body.product && body.product !== "trisecure") {
      return res.status(400).json({ error: "wrong_product" });
    }
    const license = issueLicense({
      label: body.customer_label,
      email: body.email,
      orderId: body.order_id,
      seats: body.seats || 1,
      sweeps: body.sweeps || 1,
    });
    res.status(201).json(license);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.listen(PORT, () => {
  console.log(`TriSecure checkout API on :${PORT} (mode=${MODE})`);
  console.log(`SITE_URL=${SITE_URL} amount=${DISPLAY_AMOUNT} ${CURRENCY_LABEL}`);
  console.log(`Price configured: ${Boolean(priceId())}`);
});
