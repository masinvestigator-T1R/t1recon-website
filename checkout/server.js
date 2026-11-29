/**
 * TriSecure — Stripe Checkout API (one-time purchase; no subscriptions)
 *
 * Endpoints:
 *   GET  /api/config              — publishable key + display amount (no secrets)
 *   POST /api/checkout/top-tier   — create Checkout Session for STRIPE_PRICE_ID_TOP_TIER
 *                                    (route/env names kept for compatibility)
 *   POST /api/webhooks/stripe     — checkout.session.completed → license + download record
 *   GET  /api/fulfillment/:id     — fetch fulfillment stub by session id (success page)
 *
 * Secrets only via environment variables. Default docs = test mode.
 */
require("dotenv").config();
const express = require("express");
const cors = require("cors");
const Stripe = require("stripe");
const { fulfillCheckoutSession, readFulfillment } = require("./lib/fulfillment");

const PORT = Number(process.env.PORT || 4242);
const SITE_URL = (process.env.SITE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const MODE = process.env.STRIPE_MODE || "test";

function requireEnv(name) {
  const v = process.env[name];
  if (!v) throw new Error(`Missing required env: ${name}`);
  return v;
}

const app = express();
app.use(
  cors({
    origin: true,
  })
);

// Stripe webhook needs raw body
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
        console.log("Fulfilled TriSecure:", session.id, record.license.license_id);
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
  res.json({ ok: true, product: "trisecure", mode: MODE });
});

app.get("/api/config", (_req, res) => {
  // Display amount for the product page. Default $29.99 (one-time, single scan).
  // Stripe Price ID remains env-only (STRIPE_PRICE_ID_TOP_TIER) and must match this amount in Dashboard.
  const display =
    process.env.STRIPE_TOP_TIER_DISPLAY_AMOUNT &&
    process.env.STRIPE_TOP_TIER_DISPLAY_AMOUNT.trim()
      ? process.env.STRIPE_TOP_TIER_DISPLAY_AMOUNT.trim()
      : "$29.99";
  res.json({
    product: "trisecure",
    purchase_model: "one_time",
    scans_per_purchase: 1,
    mode: MODE,
    publishableKey: process.env.STRIPE_PUBLISHABLE_KEY || "",
    displayAmount: display,
    priceConfigured: Boolean(process.env.STRIPE_PRICE_ID_TOP_TIER),
  });
});

app.post("/api/checkout/top-tier", async (req, res) => {
  try {
    const stripe = new Stripe(requireEnv("STRIPE_SECRET_KEY"));
    const price = requireEnv("STRIPE_PRICE_ID_TOP_TIER");
    const email = (req.body && req.body.email) || undefined;

    const session = await stripe.checkout.sessions.create({
      mode: "payment",
      line_items: [{ price, quantity: 1 }],
      success_url: `${SITE_URL}/products/trisecure-success.html?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${SITE_URL}/trisecure.html?canceled=1`,
      customer_email: email,
      metadata: {
        product: "trisecure",
        tier: "top",
      },
      payment_intent_data: {
        metadata: {
          product: "trisecure",
          tier: "top",
        },
      },
    });

    res.json({
      id: session.id,
      url: session.url,
      mode: MODE,
    });
  } catch (err) {
    console.error("Checkout session error:", err.message);
    res.status(500).json({ error: "checkout_session_failed", message: err.message });
  }
});

app.get("/api/fulfillment/:sessionId", (req, res) => {
  const record = readFulfillment(req.params.sessionId);
  if (!record) {
    return res.status(404).json({
      error: "not_ready",
      message: "Fulfillment not found yet — webhook may still be processing. Refresh shortly.",
    });
  }
  // Return license token + download pointers (success page)
  res.json({
    product: record.product,
    tier: record.tier,
    email: record.email,
    license_id: record.license.license_id,
    token: record.license.token,
    expires_at: record.license.expires_at,
    download_path: record.download_path,
    packages: record.packages,
  });
});

// Align with api/v1 license issue stub shape (server-side only)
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
      days: body.days || 365,
      seats: body.seats || 1,
    });
    res.status(201).json(license);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.listen(PORT, () => {
  console.log(`TriSecure checkout API on :${PORT} (mode=${MODE})`);
  console.log(`SITE_URL=${SITE_URL}`);
});
