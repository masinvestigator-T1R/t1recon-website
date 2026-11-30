/**
 * TriSecure public checkout config (safe to commit).
 * Paste the Stripe Payment Link URL after creating the $29.99 one-time Price.
 * Never put secret keys (sk_… / whsec_…) here.
 *
 * Currency: prefer CAD on a Canadian Stripe account; use USD only if CAD
 * presentment is unavailable — then set currencyLabel accordingly.
 */
window.TRISECURE_CHECKOUT = {
  productName: "TriSecure",
  ctaLabel: "Buy TriSecure",
  /** Shown on the product page */
  displayAmount: "$29.99",
  currencyLabel: "CAD",
  currencyNote:
    "CAD preferred. If the Stripe account cannot present CAD, use USD and update currencyLabel.",
  /** One-time; unlocks one scan; report kept forever */
  purchaseModel: "one_time_scan",
  scansPerPurchase: 1,
  reportExpires: false,
  subscriptions: false,
  /**
   * Stripe Payment Link for THIS product/price only (buy.stripe.com/… or
   * checkout.stripe.com/c/pay/…). Leave empty until the operator pastes the live/test link.
   * Payment Links are public buy URLs — not secrets.
   *
   * Success URL in Stripe Dashboard / Payment Link settings must be:
   *   https://t1recon.com/products/trisecure-success.html?session_id={CHECKOUT_SESSION_ID}
   */
  paymentLinkUrl: "",
  /** Optional hosted Checkout API (Node checkout/). Not required when paymentLinkUrl is set. */
  checkoutApiUrl: "",
  /** Optional pk_test_… / pk_live_… (publishable; OK in front-end). Not required for Payment Links. */
  publishableKey: "",
  successPath: "/products/trisecure-success.html",
  cancelPath: "/trisecure.html?canceled=1",
};
