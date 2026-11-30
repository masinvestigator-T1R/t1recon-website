/**
 * TriSecure checkout config — PUBLIC OFFER UNPUBLISHED.
 *
 * HARD RULE (Maxam Scott / Tier One Recon): TriSecure must NEVER be shown or
 * offered as free, $0, complimentary, or a free trial on any public surface.
 * Do not paste a Payment Link, publish a product page, or enable a Buy CTA
 * until Maxam authorizes the paid offer.
 *
 * Never put secret keys (sk_… / whsec_…) here.
 */
window.TRISECURE_CHECKOUT = {
  productName: "TriSecure",
  publicOffer: false,
  unpublished: true,
  /** Never use free / $0 / complimentary — paid only when re-published */
  ctaLabel: "Buy TriSecure",
  displayAmount: "$29.99",
  currencyLabel: "CAD",
  currencyNote:
    "CAD preferred when the paid offer is re-enabled. Never set amount to free or $0.",
  purchaseModel: "one_time_scan",
  scansPerPurchase: 1,
  reportExpires: false,
  subscriptions: false,
  /** Leave empty while unpublished. Never invent or invent-past a Stripe link. */
  paymentLinkUrl: "",
  checkoutApiUrl: "",
  publishableKey: "",
  successPath: "",
  cancelPath: "",
};
