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
const helmet = require("helmet");
const Stripe = require("stripe");
const { fulfillCheckoutSession, readFulfillment } = require("./lib/fulfillment");
const {
  sanitizeEmail,
  sanitizeSessionId,
  sanitizeLabel,
  sanitizeOrderId,
  sanitizePositiveInt,
} = require("./lib/sanitize");

const PORT = Number(process.env.PORT || 4242);
const SITE_URL = (process.env.SITE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const MODE = process.env.STRIPE_MODE || "test";
const ADMIN_TOKEN = (process.env.CHECKOUT_ADMIN_TOKEN || "").trim();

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

function allowedOrigins() {
  const extras = (process.env.CORS_ALLOWED_ORIGINS || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  return new Set([SITE_URL, "http://127.0.0.1:8000", "http://localhost:8000", ...extras]);
}

function requireAdmin(req, res, next) {
  if (!ADMIN_TOKEN) {
    return res.status(403).json({
      error: "admin_disabled",
      message: "Set CHECKOUT_ADMIN_TOKEN to enable this endpoint.",
    });
  }
  const provided = String(req.get("x-admin-token") || "").trim();
  if (!provided || provided !== ADMIN_TOKEN) {
    return res.status(401).json({ error: "unauthorized" });
  }
  return next();
}

const app = express();

app.disable("x-powered-by");

app.use(
  helmet({
    contentSecurityPolicy: {
      useDefaults: true,
      directives: {
        defaultSrc: ["'none'"],
        frameAncestors: ["'none'"],
      },
    },
    frameguard: { action: "deny" },
    referrerPolicy: { policy: "strict-origin-when-cross-origin" },
    hsts: {
      maxAge: 31536000,
      includeSubDomains: true,
      preload: true,
    },
    permittedCrossDomainPolicies: { permittedPolicies: "none" },
  })
);

app.use((req, res, next) => {
  res.setHeader(
    "Permissions-Policy",
    "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=(), interest-cohort=()"
  );
  next();
});

const origins = allowedOrigins();
app.use(
  cors({
    origin(origin, callback) {
      // Allow non-browser / same-origin tools with no Origin header
      if (!origin) return callback(null, true);
      if (origins.has(origin)) return callback(null, true);
      return callback(new Error("CORS origin denied"));
    },
    methods: ["GET", "POST"],
    allowedHeaders: ["Content-Type", "Stripe-Signature", "X-Admin-Token"],
  })
);

// Stripe webhook needs raw body
app.post(
  "/api/webhooks/stripe",
  express.raw({ type: "application/json", limit: "256kb" }),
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

app.use(express.json({ limit: "32kb" }));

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
    const rawEmail = req.body && req.body.email;
    const email = rawEmail == null || rawEmail === "" ? undefined : sanitizeEmail(rawEmail);
    if (rawEmail != null && rawEmail !== "" && !email) {
      return res.status(400).json({ error: "invalid_email" });
    }

    const session = await stripe.checkout.sessions.create({
      mode: "payment",
      line_items: [{ price, quantity: 1 }],
      success_url: `${SITE_URL}/products/trisecure-success.html?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${SITE_URL}/trisecure.html?canceled=1`,
      customer_email: email,
      metadata: {
        product: "trisecure",
      },
      payment_intent_data: {
        metadata: {
          product: "trisecure",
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
    res.status(500).json({ error: "checkout_session_failed" });
  }
}

app.post("/api/checkout/trisecure", createTriSecureCheckout);

app.get("/api/fulfillment/:sessionId", (req, res) => {
  const sessionId = sanitizeSessionId(req.params.sessionId);
  if (!sessionId) {
    return res.status(400).json({ error: "invalid_session_id" });
  }
  const record = readFulfillment(sessionId);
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

// Align with api/v1 license issue stub shape (server-side only; admin token required)
app.post("/api/v1/licenses/issue", requireAdmin, (req, res) => {
  try {
    const { issueLicense } = require("./lib/license");
    const body = req.body || {};
    if (body.product && body.product !== "trisecure") {
      return res.status(400).json({ error: "wrong_product" });
    }
    const email = body.email == null || body.email === "" ? undefined : sanitizeEmail(body.email);
    if (body.email != null && body.email !== "" && !email) {
      return res.status(400).json({ error: "invalid_email" });
    }
    const orderId = sanitizeOrderId(body.order_id);
    if (body.order_id != null && body.order_id !== "" && orderId == null) {
      return res.status(400).json({ error: "invalid_order_id" });
    }
    const license = issueLicense({
      label: sanitizeLabel(body.customer_label),
      email,
      orderId: orderId || undefined,
      days: sanitizePositiveInt(body.days, { min: 1, max: 3650, fallback: 365 }),
      seats: sanitizePositiveInt(body.seats, { min: 1, max: 50, fallback: 1 }),
    });
    res.status(201).json(license);
  } catch (err) {
    res.status(500).json({ error: "license_issue_failed" });
  }
});

app.use((err, _req, res, _next) => {
  if (err && err.message === "CORS origin denied") {
    return res.status(403).json({ error: "cors_denied" });
  }
  console.error(err);
  return res.status(500).json({ error: "server_error" });
});

app.listen(PORT, () => {
  console.log(`TriSecure checkout API on :${PORT} (mode=${MODE})`);
  console.log(`SITE_URL=${SITE_URL}`);
});
