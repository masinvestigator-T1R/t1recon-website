/**
 * Contact enquiry form — client-side sanitization for a static site.
 * Builds a mailto: link only after validating and cleaning fields.
 * No third-party scripts; keep integrity hash updated if this file changes.
 */
(function () {
  "use strict";

  var MAX = {
    name: 120,
    email: 254,
    phone: 40,
    message: 4000,
  };

  var CONTROL = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g;
  var EMAIL = /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$/;
  var PHONE = /^[0-9+()\-.\s]{7,40}$/;

  function clean(value, max) {
    return String(value || "")
      .replace(CONTROL, "")
      .replace(/[<>]/g, "")
      .trim()
      .slice(0, max);
  }

  function setError(el, msg) {
    var err = el.parentElement && el.parentElement.querySelector(".field-error");
    if (err) err.textContent = msg || "";
    el.setAttribute("aria-invalid", msg ? "true" : "false");
  }

  function validate(form) {
    var name = clean(form.name.value, MAX.name);
    var email = clean(form.email.value, MAX.email).toLowerCase();
    var phone = clean(form.phone.value, MAX.phone);
    var preferred = clean(form.preferred.value, 40);
    var message = clean(form.message.value, MAX.message);
    var ok = true;

    if (name.length < 2) {
      setError(form.name, "Please enter your name.");
      ok = false;
    } else setError(form.name, "");

    if (!EMAIL.test(email)) {
      setError(form.email, "Please enter a valid email address.");
      ok = false;
    } else setError(form.email, "");

    if (phone && !PHONE.test(phone)) {
      setError(form.phone, "Use digits and common phone punctuation only.");
      ok = false;
    } else setError(form.phone, "");

    if (message.length < 10) {
      setError(form.message, "Please include a short description (at least 10 characters).");
      ok = false;
    } else setError(form.message, "");

    return ok
      ? { name: name, email: email, phone: phone, preferred: preferred, message: message }
      : null;
  }

  function onSubmit(event) {
    event.preventDefault();
    var form = event.target;
    var data = validate(form);
    if (!data) return;

    var subject = "Confidential consultation request — " + data.name;
    var body = [
      "Name: " + data.name,
      "Email: " + data.email,
      "Phone: " + (data.phone || "(not provided)"),
      "Preferred contact: " + (data.preferred || "Email"),
      "",
      "Message:",
      data.message,
      "",
      "— Sent from the t1recon.com contact form (client-sanitized)",
    ].join("\n");

    var mailto =
      "mailto:info@t1recon.com" +
      "?subject=" +
      encodeURIComponent(subject) +
      "&body=" +
      encodeURIComponent(body);

    // Prefer opening the user's mail client; fallback copy instructions if blocked
    window.location.href = mailto;
  }

  function init() {
    var form = document.getElementById("enquiry-form");
    if (!form) return;
    form.addEventListener("submit", onSubmit);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
