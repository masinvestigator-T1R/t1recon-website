/**
 * Defensive input sanitization for checkout API payloads.
 * Strips control characters, limits length, and validates shapes.
 */

const EMAIL_RE = /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$/;
const STRIPE_SESSION_RE = /^cs_[a-zA-Z0-9_]+$/;
const CONTROL_RE = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g;

function stripControls(value) {
  return String(value).replace(CONTROL_RE, "");
}

function sanitizeString(value, { max = 256, allowEmpty = false } = {}) {
  if (value == null) return allowEmpty ? "" : null;
  const cleaned = stripControls(value).trim().slice(0, max);
  if (!cleaned && !allowEmpty) return null;
  return cleaned;
}

function sanitizeEmail(value) {
  const email = sanitizeString(value, { max: 254 });
  if (!email) return null;
  if (!EMAIL_RE.test(email)) return null;
  return email.toLowerCase();
}

function sanitizeSessionId(value) {
  const id = sanitizeString(value, { max: 256 });
  if (!id || !STRIPE_SESSION_RE.test(id)) return null;
  return id;
}

function sanitizeLabel(value) {
  return sanitizeString(value, { max: 120, allowEmpty: true }) || "";
}

function sanitizeOrderId(value) {
  const id = sanitizeString(value, { max: 128, allowEmpty: true });
  if (!id) return "";
  // Allow Stripe/session-like ids and UUIDs only
  if (!/^[a-zA-Z0-9._:-]+$/.test(id)) return null;
  return id;
}

function sanitizePositiveInt(value, { min = 1, max = 3650, fallback = null } = {}) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  const i = Math.trunc(n);
  if (i < min || i > max) return fallback;
  return i;
}

module.exports = {
  sanitizeString,
  sanitizeEmail,
  sanitizeSessionId,
  sanitizeLabel,
  sanitizeOrderId,
  sanitizePositiveInt,
  EMAIL_RE,
  STRIPE_SESSION_RE,
};
