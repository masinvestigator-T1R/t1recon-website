#!/usr/bin/env node
/**
 * Create TriSecure Stripe Product + one-time $29.99 Price (+ Payment Link).
 *
 * Usage (from checkout/ with .env loaded):
 *   node scripts/create-stripe-product.js
 *
 * Prefers CAD; falls back to USD if the account rejects CAD.
 * Prints IDs — paste Price ID / Payment Link into .env and
 * assets/trisecure-checkout-config.js (paymentLinkUrl is not a secret).
 *
 * Requires STRIPE_SECRET_KEY. Does not commit anything.
 */
require("dotenv").config();
const Stripe = require("stripe");

const AMOUNT_CENTS = 2999;
const SITE = (process.env.SITE_URL || "https://t1recon.com").replace(/\/$/, "");
const SUCCESS = `${SITE}/products/trisecure-success.html?session_id={CHECKOUT_SESSION_ID}`;
const CANCEL = `${SITE}/trisecure.html?canceled=1`;

async function createPrice(stripe, productId, currency) {
  return stripe.prices.create({
    product: productId,
    unit_amount: AMOUNT_CENTS,
    currency,
    // One-time only — never recurring
  });
}

async function main() {
  const key = process.env.STRIPE_SECRET_KEY;
  if (!key) {
    console.error(
      "STRIPE_SECRET_KEY is not set.\n" +
        "Create the Product/Price in Dashboard instead — see checkout/README.md\n" +
        "or copy checkout/.env.example → .env and re-run."
    );
    process.exit(1);
  }

  const stripe = new Stripe(key);

  const product = await stripe.products.create({
    name: "TriSecure",
    description:
      "One-time purchase: one sweep access key for TriSecure fraud-spotting awareness training and preventative assessment. Unlocks that sweep’s results; the customer keeps the report forever. No subscription.",
    metadata: {
      product: "trisecure",
      purchase_model: "one_time_sweep_key",
      sweeps_per_purchase: "1",
      report_expires: "false",
    },
  });

  let currency = "cad";
  let price;
  try {
    price = await createPrice(stripe, product.id, "cad");
  } catch (err) {
    console.warn("CAD price failed (" + err.message + "); trying USD…");
    currency = "usd";
    price = await createPrice(stripe, product.id, "usd");
  }

  const paymentLink = await stripe.paymentLinks.create({
    line_items: [{ price: price.id, quantity: 1 }],
    after_completion: {
      type: "redirect",
      redirect: { url: SUCCESS },
    },
    metadata: {
      product: "trisecure",
      purchase_model: "one_time_sweep_key",
      sweeps_per_purchase: "1",
    },
  });

  console.log("\n=== TriSecure Stripe objects created ===");
  console.log("Product ID:      ", product.id);
  console.log("Price ID:        ", price.id);
  console.log("Currency:        ", currency.toUpperCase(), "($29.99 one-time)");
  console.log("Payment Link:    ", paymentLink.url);
  console.log("Payment Link ID: ", paymentLink.id);
  console.log("Success URL:     ", SUCCESS);
  console.log("Cancel (site):   ", CANCEL);
  console.log("\nNext:");
  console.log("  1. Put Price ID in checkout/.env as STRIPE_PRICE_ID=… (and STRIPE_PRICE_ID_TOP_TIER=… for compat)");
  console.log("  2. Paste Payment Link into assets/trisecure-checkout-config.js → paymentLinkUrl");
  console.log("  3. Set STRIPE_TOP_TIER_DISPLAY_AMOUNT=$29.99 and currencyLabel to", currency.toUpperCase());
  console.log("  4. Never commit sk_ / whsec_ secrets");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
