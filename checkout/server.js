/**
 * TriSecure — Stripe Checkout API (one-time purchase; no subscriptions)
 *
 * Endpoints:
 *   GET  /api/config                 — publishable key + display amount (no secrets)
 *   POST /api/checkout/trisecure     — create Checkout Session for TriSecure Price
 *   POST /api/webhooks/stripe        — checkout.session.completed → unlock + download record
 *   GET  /api/fulfillment/:id        — fetch fulfillment stub by session id (success page)
 *
 * Secrets only via environment variables. Default docs = test mode.
 *
 * Env (preferred): STRIPE_PRICE_ID_TRISECURE, STRIPE_TRISECURE_DISPLAY_AMOUNT
 * Legacy aliases still accepted: STRIPE_PRICE_ID_TOP_TIER, STRIPE_TOP_TIER_DISPLAY_AMOUNT
 */
require("dotenv").config();
const express = require("express");
const cors = require("cors");
const Stripe = require("stripe");
const { fulfillCheckoutSession, readFulfillment } = require("./lib/fulfillment");

const PORT = Number(process.env.PORT || 4242);
const SITE_URL = (process.env.SITE_URL || "https://t1recon.com").replace(/\/$/, "");
const MODE = process.env.STRIPE_MODE || "test";

function requireEnv(name) {
  const v = process.env[name];
  if (!v) throw new Error(`Missing required env: ${name}`);
  return v;
}

function envFirst(...names) {
  for (const name of names) {
    const v = process.env[name];
    if (v && String(v).trim()) return String(v).trim();
  }
  return "";
}

function trisecurePriceId() {
  return envFirst(
    "STRIPE_PRICE_ID_TRISECURE",
    "STRIPE_PRICE_ID",
    "STRIPE_PRICE_ID_TOP_TIER"
  );
}

function trisecureDisplayAmount() {
  return (
    envFirst(
      "STRIPE_TRISECURE_DISPLAY_AMOUNT",
      "STRIPE_DISPLAY_AMOUNT",
      "STRIPE_TOP_TIER_DISPLAY_AMOUNT"
    ) || "$29.99"
  );
}

function trisecureCurrencyLabel() {
  return envFirst("STRIPE_CURRENCY_LABEL") || "CAD";
}

function trisecurePaymentLink() {
  return envFirst("STRIPE_PAYMENT_LINK_URL");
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
  // Stripe Price ID remains env-only and must match this amount in Dashboard.
  // paymentLinkUrl is public (not a secret) and preferred for GitHub Pages.
  res.json({
    product: "trisecure",
    purchase_model: "one_time",
    scans_per_purchase: 1,
    report_expires: false,
    mode: MODE,
    publishableKey: process.env.STRIPE_PUBLISHABLE_KEY || "",
    displayAmount: trisecureDisplayAmount(),
    currencyLabel: trisecureCurrencyLabel(),
    paymentLinkUrl: trisecurePaymentLink(),
    priceConfigured: Boolean(trisecurePriceId() || trisecurePaymentLink()),
  });
});

async function createTriSecureCheckout(req, res) {
  try {
    const stripe = new Stripe(requireEnv("STRIPE_SECRET_KEY"));
    const price = trisecurePriceId();
    if (!price) {
      throw new Error("Missing required env: STRIPE_PRICE_ID_TRISECURE");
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
        purchase_model: "one_time_scan",
        scans: "1",
        report_expires: "false",
        source: String(source),
      },
      payment_intent_data: {
        metadata: {
          product: "trisecure",
          purchase_model: "one_time_scan",
          scans: "1",
          source: String(source),
        },
      },
    });

    res.json({
      id: session.id,
      url: session.url,
      mode: MODE,
      amount: trisecureDisplayAmount(),
      currency: trisecureCurrencyLabel(),
    });
  } catch (err) {
    console.error("Checkout session error:", err.message);
    res.status(500).json({ error: "checkout_session_failed", message: err.message });
  }
}

app.post("/api/checkout/trisecure", createTriSecureCheckout);
app.post("/api/checkout/top-tier", createTriSecureCheckout); // compat alias — same $29.99 Price

app.get("/api/fulfillment/:sessionId", (req, res) => {
  const record = readFulfillment(req.params.sessionId);
  if (!record) {
    return res.status(404).json({
      error: "not_ready",
      message: "Not ready yet — refresh in a moment.",
    });
  }
  // Return purchase code + download pointers (success page)
  res.json({
    product: record.product,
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
