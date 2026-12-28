/**
 * Client intake form — client-side sanitization for a static site.
 * Builds a structured mailto: to info@t1recon.com after validating fields.
 * Also offers copy and print of the same summary. No third-party scripts.
 * Keep the integrity hash on intake.html updated if this file changes.
 */
(function () {
  "use strict";

  var MAX = {
    name: 120,
    organization: 160,
    email: 254,
    phone: 40,
    area: 120,
    deadline: 120,
    objective: 4000,
    subject: 2000,
  };

  var SERVICES = [
    "Corporate Surveillance",
    "Skip Tracing",
    "Difficult Process Serving",
    "Undercover Surveillance for Businesses",
    "Mobile & Static Surveillance",
  ];

  var CONTACT = ["Email", "Phone"];
  var WINDOWS = ["Morning", "Afternoon", "Evening", "Anytime"];
  var URGENCY = ["Standard", "Soon", "Time-sensitive"];
  var BUDGET = [
    "To be discussed",
    "Under $2,000 CAD",
    "$2,000–$5,000 CAD",
    "$5,000–$10,000 CAD",
    "Over $10,000 CAD",
  ];

  var CONTROL = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g;
  var EMAIL = /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$/;
  var PHONE = /^[0-9+()\-.\s]{7,40}$/;
  var RESTRICTED = [
    { re: /\b\d{3}[-\s]?\d{3}[-\s]?\d{3}\b/, msg: "Please remove social insurance numbers from this form." },
    { re: /\b(?:\d[ -]*?){13,19}\b/, msg: "Please remove payment card numbers from this form." },
    { re: /\b(?:sin|social insurance|bank(?:ing)? account|routing number|transit number|iban|cvv|cvc|credit card|debit card|mto record|driver'?s licence number|drivers license number)\b/i, msg: "Please remove SINs, banking or payment details, and restricted government or MTO records." },
  ];

  function clean(value, max) {
    return String(value || "")
      .replace(CONTROL, "")
      .replace(/[<>]/g, "")
      .trim()
      .slice(0, max);
  }

  function oneOf(value, allowed) {
    return allowed.indexOf(value) !== -1;
  }

  function controlEl(el) {
    if (!el) return null;
    if (typeof el.length === "number" && el[0] && !el.tagName) return el[0];
    return el;
  }

  function fieldBox(el) {
    var node = controlEl(el);
    if (!node) return null;
    return (node.closest && node.closest(".field")) || node.parentElement;
  }

  function setError(el, msg) {
    var node = controlEl(el);
    var box = fieldBox(el);
    var err = box && box.querySelector(".field-error");
    var i;
    if (err) err.textContent = msg || "";
    if (el && typeof el.length === "number" && el[0] && !el.tagName) {
      for (i = 0; i < el.length; i += 1) {
        if (el[i] && el[i].setAttribute) el[i].setAttribute("aria-invalid", msg ? "true" : "false");
      }
      return;
    }
    if (node && node.setAttribute) node.setAttribute("aria-invalid", msg ? "true" : "false");
  }

  function restrictedMessage(text) {
    var i;
    for (i = 0; i < RESTRICTED.length; i += 1) {
      if (RESTRICTED[i].re.test(text)) return RESTRICTED[i].msg;
    }
    return "";
  }

  function validate(form) {
    var name = clean(form.name.value, MAX.name);
    var organization = clean(form.organization.value, MAX.organization);
    var email = clean(form.email.value, MAX.email).toLowerCase();
    var phone = clean(form.phone.value, MAX.phone);
    var preferred = clean(form.preferred.value, 40);
    var callback = clean(form.callback.value, 40);
    var service = clean(form.service.value, 80);
    var objective = clean(form.objective.value, MAX.objective);
    var area = clean(form.area.value, MAX.area);
    var deadline = clean(form.deadline.value, MAX.deadline);
    var urgency = clean(form.urgency.value, 40);
    var budget = clean(form.budget.value, 40);
    var subject = clean(form.subject.value, MAX.subject);
    var acknowledged = !!(form.ack && form.ack.checked);
    var ok = true;
    var notes;

    if (name.length < 2) {
      setError(form.name, "Please enter your full name.");
      ok = false;
    } else setError(form.name, "");

    setError(form.organization, "");

    if (!EMAIL.test(email)) {
      setError(form.email, "Please enter a valid email address.");
      ok = false;
    } else setError(form.email, "");

    if (!phone) {
      setError(form.phone, "Please enter a phone number.");
      ok = false;
    } else if (!PHONE.test(phone)) {
      setError(form.phone, "Use digits and common phone punctuation only.");
      ok = false;
    } else setError(form.phone, "");

    if (!oneOf(preferred, CONTACT)) {
      setError(form.preferred, "Please choose a preferred contact method.");
      ok = false;
    } else setError(form.preferred, "");

    if (!oneOf(callback, WINDOWS)) {
      setError(form.callback, "Please choose a preferred callback window.");
      ok = false;
    } else setError(form.callback, "");

    if (!oneOf(service, SERVICES)) {
      setError(form.service, "Please choose one of the listed services.");
      ok = false;
    } else setError(form.service, "");

    if (objective.length < 10) {
      setError(form.objective, "Please include a brief summary (at least 10 characters).");
      ok = false;
    } else {
      notes = restrictedMessage(objective);
      if (notes) {
        setError(form.objective, notes);
        ok = false;
      } else setError(form.objective, "");
    }

    if (area.length < 2) {
      setError(form.area, "Please enter a general area or city, such as GTA or Ontario.");
      ok = false;
    } else setError(form.area, "");

    if (deadline.length < 2) {
      setError(form.deadline, "Please enter a target start date or deadline.");
      ok = false;
    } else setError(form.deadline, "");

    if (!oneOf(urgency, URGENCY)) {
      setError(form.urgency, "Please choose an urgency level.");
      ok = false;
    } else setError(form.urgency, "");

    if (!oneOf(budget, BUDGET)) {
      setError(form.budget, "Please choose an estimated budget range.");
      ok = false;
    } else setError(form.budget, "");

    notes = restrictedMessage(subject);
    if (notes) {
      setError(form.subject, notes);
      ok = false;
    } else setError(form.subject, "");

    if (!acknowledged) {
      setError(form.ack, "Please confirm the confidentiality and legal-scope acknowledgement.");
      ok = false;
    } else setError(form.ack, "");

    return ok
      ? {
          name: name,
          organization: organization,
          email: email,
          phone: phone,
          preferred: preferred,
          callback: callback,
          service: service,
          objective: objective,
          area: area,
          deadline: deadline,
          urgency: urgency,
          budget: budget,
          subject: subject,
        }
      : null;
  }

  function summaryText(data) {
    return [
      "Tier 1 Recon Corp — client intake",
      "Ontario PSIS Agency Licence #30000595",
      "",
      "CLIENT CONTACT",
      "Full name: " + data.name,
      "Company / law firm / insurer: " + (data.organization || "(not provided)"),
      "Email: " + data.email,
      "Phone: " + data.phone,
      "Preferred contact: " + data.preferred,
      "Preferred callback window: " + data.callback,
      "",
      "SERVICE REQUESTED",
      data.service,
      "",
      "MATTER DETAILS",
      "Objective / summary:",
      data.objective,
      "",
      "General area / city: " + data.area,
      "Target start date or deadline: " + data.deadline,
      "Urgency: " + data.urgency,
      "Estimated budget range: " + data.budget,
      "",
      "SUBJECT BASICS (optional high-level notes)",
      data.subject || "(not provided)",
      "",
      "ACKNOWLEDGEMENT",
      "The sender confirmed: inquiries are confidential; Tier 1 Recon Corp operates strictly within Ontario PSISA regulations; submitting this form does not create a retainer or guarantee outcomes or court admissibility; work begins only after a signed retainer and written confirmation.",
      "",
      "— Sent from the t1recon.com client intake form (client-sanitized)",
    ].join("\n");
  }

  function mailtoHref(data, body) {
    var subject = "Client intake — " + data.service + " — " + data.name;
    return (
      "mailto:info@t1recon.com" +
      "?subject=" +
      encodeURIComponent(subject) +
      "&body=" +
      encodeURIComponent(body)
    );
  }

  function showSummary(form, text) {
    var panel = document.getElementById("intake-summary");
    var pre = document.getElementById("intake-summary-text");
    var mail = document.getElementById("intake-mailto");
    if (pre) pre.textContent = text;
    if (mail && form._mailto) mail.setAttribute("href", form._mailto);
    if (panel) {
      panel.hidden = false;
      panel.focus();
    }
  }

  function copySummary() {
    var pre = document.getElementById("intake-summary-text");
    var status = document.getElementById("intake-copy-status");
    var text = pre ? pre.textContent : "";
    if (!text) return;

    function done(ok) {
      if (status) {
        status.textContent = ok
          ? "Summary copied. You can paste it into an email to info@t1recon.com."
          : "Copy did not complete. Select the summary and copy it manually.";
      }
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () { done(true); },
        function () { done(false); }
      );
    } else {
      done(false);
    }
  }

  function onSubmit(event) {
    event.preventDefault();
    var form = event.target;
    var data = validate(form);
    var body;
    if (!data) return;

    body = summaryText(data);
    form._mailto = mailtoHref(data, body);
    showSummary(form, body);
    window.location.href = form._mailto;
  }

  function init() {
    var form = document.getElementById("intake-form");
    var copyBtn = document.getElementById("intake-copy");
    var printBtn = document.getElementById("intake-print");
    if (!form) return;
    form.addEventListener("submit", onSubmit);
    if (copyBtn) copyBtn.addEventListener("click", copySummary);
    if (printBtn) {
      printBtn.addEventListener("click", function () {
        window.print();
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
