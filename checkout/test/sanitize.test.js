const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  sanitizeEmail,
  sanitizeSessionId,
  sanitizeOrderId,
  sanitizePositiveInt,
} = require("../lib/sanitize");

describe("sanitizeEmail", () => {
  it("accepts normal addresses", () => {
    assert.equal(sanitizeEmail("Info@T1Recon.com"), "info@t1recon.com");
  });
  it("rejects markup and blanks", () => {
    assert.equal(sanitizeEmail("<script>@x.com"), null);
    assert.equal(sanitizeEmail(""), null);
  });
});

describe("sanitizeSessionId", () => {
  it("accepts Stripe Checkout ids", () => {
    assert.equal(sanitizeSessionId("cs_test_aB12_xy"), "cs_test_aB12_xy");
  });
  it("rejects path traversal", () => {
    assert.equal(sanitizeSessionId("../etc/passwd"), null);
    assert.equal(sanitizeSessionId("cs_test/../x"), null);
  });
});

describe("sanitizeOrderId / ints", () => {
  it("allows safe order ids only", () => {
    assert.equal(sanitizeOrderId("ord-1:abc"), "ord-1:abc");
    assert.equal(sanitizeOrderId("bad id"), null);
  });
  it("clamps ints", () => {
    assert.equal(sanitizePositiveInt(10, { fallback: 1 }), 10);
    assert.equal(sanitizePositiveInt(0, { fallback: 7 }), 7);
  });
});
