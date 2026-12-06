'use strict';

/**
 * Recommended fix steps for each check finding.
 * Read-only guidance only — never automates password changes or lockouts.
 */
const RECOMMENDATIONS = {
  website_down: {
    title: 'Website unreachable',
    severity: 'threat',
    steps: [
      'Confirm the URL is correct in the asset registry.',
      'Check GitHub Pages / hosting status for the site.',
      'Verify DNS A/AAAA/CNAME records still point to the intended host.',
      'Review recent deploys or DNS changes that could take the site offline.'
    ]
  },
  tls_expired: {
    title: 'TLS certificate expired or invalid',
    severity: 'threat',
    steps: [
      'Renew or re-issue the TLS certificate via your host or CDN.',
      'Confirm the certificate chain is complete (intermediate + leaf).',
      'Wait for CDN/edge cache propagation after renewal.'
    ]
  },
  tls_expiring_soon: {
    title: 'TLS certificate expiring soon',
    severity: 'warning',
    steps: [
      'Schedule certificate renewal before the expiry date.',
      'Enable auto-renewal (Let\'s Encrypt, host-managed certs, or CDN).'
    ]
  },
  security_headers_weak: {
    title: 'Security headers incomplete',
    severity: 'warning',
    steps: [
      'Add Strict-Transport-Security, Content-Security-Policy, X-Content-Type-Options, Referrer-Policy, and Permissions-Policy.',
      'For GitHub Pages static sites, set headers via hosting/CDN or _headers where supported.',
      'Retest after deploy with this dashboard\'s security headers check.'
    ]
  },
  content_changed: {
    title: 'Website content hash changed (possible defacement)',
    severity: 'threat',
    steps: [
      'Open the live site and visually verify content.',
      'Compare the latest deploy / commit against the last known-good version.',
      'If unauthorized changes are confirmed, restore from a clean backup while keeping your existing logins/sessions intact (do not reset passwords from an untrusted device).',
      'Update the baseline content hash in Maxam Enterprise after confirming the site is clean.'
    ]
  },
  spf_missing: {
    title: 'SPF record missing',
    severity: 'threat',
    steps: [
      'Add a single apex TXT: v=spf1 include:_spf.google.com ~all',
      'Do not remove existing verification TXT records.',
      'Do not publish two SPF records — merge senders into one string.',
      'Keep ~all (soft fail) until mail flow is verified.'
    ]
  },
  dmarc_missing: {
    title: 'DMARC record missing',
    severity: 'threat',
    steps: [
      'Add TXT at _dmarc: v=DMARC1; p=none; rua=mailto:<your-monitor-inbox>; fo=1',
      'Start with p=none (monitor only) — do not jump to reject until reports are clean.',
      'Review rua reports before tightening policy.'
    ]
  },
  dkim_missing: {
    title: 'DKIM selector not published',
    severity: 'warning',
    steps: [
      'In Google Admin → Gmail → Authenticate email, generate/copy the DKIM TXT.',
      'Publish google._domainkey (or your selector) as TXT at the DNS host.',
      'Click Start authentication in Google Admin after DNS propagates.',
      'Never invent a DKIM public key — only publish what Google provides.'
    ]
  },
  mx_missing: {
    title: 'No MX records',
    severity: 'threat',
    steps: [
      'Confirm the domain should receive mail.',
      'For Google mail, MX should point to smtp.google.com (or Google\'s published MX set).',
      'Avoid deleting existing MX while editing — add/verify before removing.'
    ]
  },
  domain_expiring: {
    title: 'Domain registration expiring soon',
    severity: 'warning',
    steps: [
      'Log into the registrar and renew the domain.',
      'Enable auto-renew and ensure payment method is valid.',
      'Enable registrar lock / transfer lock after renewing.'
    ]
  },
  domain_expired: {
    title: 'Domain registration expired or not found',
    severity: 'threat',
    steps: [
      'Contact the registrar immediately to recover/renew.',
      'Monitor WHOIS/RDAP for unauthorized transfer activity.'
    ]
  },
  reputation_listed: {
    title: 'Domain or host on a public blocklist',
    severity: 'threat',
    steps: [
      'Confirm the listing is for your domain (false positives happen).',
      'Request delisting from the listing source after remediation.',
      'Check for compromised hosts, open relays, or malware serving.'
    ]
  },
  social_suspicious_login: {
    title: 'Suspicious social login activity (connector)',
    severity: 'threat',
    steps: [
      'Review recent login locations in the platform security settings.',
      'Revoke unknown sessions — keep your current trusted session active.',
      'Enable MFA / passkeys if not already on.',
      'Do not change the password from an untrusted device.'
    ]
  },
  gmail_forwarding: {
    title: 'Unexpected forwarding rule detected',
    severity: 'threat',
    steps: [
      'Open Gmail Settings → Forwarding and filters; remove unknown forwards.',
      'Check Google Account → Security → Third-party access.',
      'Keep your current session signed in while revoking unknown access.'
    ]
  },
  gmail_oauth_grant: {
    title: 'New or risky OAuth grant',
    severity: 'warning',
    steps: [
      'Visit Google Account → Security → Third-party apps with account access.',
      'Remove apps you do not recognize.',
      'Prefer passkeys / security keys for the account going forward.'
    ]
  },
  drive_public_share: {
    title: 'Public Google Drive share detected',
    severity: 'warning',
    steps: [
      'Open Drive → Shared with → Manage access for flagged files.',
      'Change "Anyone with the link" to restricted / specific people.',
      'Audit Shared drives and link-sharing defaults.'
    ]
  },
  impersonation_account: {
    title: 'Possible impersonation account',
    severity: 'threat',
    steps: [
      'Document the lookalike handle/URL with screenshots.',
      'Report the account via the platform\'s impersonation/abuse form.',
      'Warn trusted contacts; do not engage the impersonator directly.'
    ]
  },
  connector_disconnected: {
    title: 'OAuth connector not connected',
    severity: 'warning',
    steps: [
      'Open Settings → Connectors and complete read-only OAuth setup.',
      'Tokens stay in local app storage only — never commit secrets.',
      'Until connected, enable Mock data mode to demonstrate the UI.'
    ]
  },
  'CHK-MAC-01': {
    title: 'Gatekeeper assessments disabled',
    severity: 'threat',
    steps: [
      'Open System Settings → Privacy & Security and enable Gatekeeper assessments.',
      'Do not toggle Gatekeeper via CLI on macOS Sequoia+.'
    ]
  },
  'CHK-MAC-02': {
    title: 'System Integrity Protection disabled',
    severity: 'threat',
    steps: [
      'Reboot to Recovery Mode and run csrutil enable.',
      'Do not disable SIP from this app.'
    ]
  },
  'CHK-MAC-04': {
    title: 'Unexpected persistence item',
    severity: 'warning',
    steps: [
      'Review the LaunchAgent/Daemon path shown in the finding.',
      'Do not delete plists automatically from Maxam — remove only what you recognize as malicious.'
    ]
  },
  'CHK-MAC-07': {
    title: 'Sensitive TCC grant for non-Apple client',
    severity: 'threat',
    steps: [
      'Open System Settings → Privacy & Security and review the listed service.',
      'Remove apps you do not trust. Never revoke TCC via SQL.'
    ]
  },
  'CHK-MAC-09': {
    title: 'ClamAV not installed',
    severity: 'warning',
    steps: ['Install with Homebrew: brew install clamav && freshclam', 'Core offline heuristics still run without ClamAV.']
  },
  malware_clamav_missing: {
    title: 'ClamAV not installed',
    severity: 'warning',
    steps: ['brew install clamav && freshclam', 'Maxam continues with local heuristics meanwhile.']
  },
  malware_unsigned_persistence: {
    title: 'Unsigned persistence binary',
    severity: 'threat',
    steps: [
      'Inspect the LaunchAgent Program path.',
      'Quarantine the binary via Maxam only after confirmation if you believe it is malicious.',
      'Do not delete system files blindly.'
    ]
  },
  spyware_tcc_unknown: {
    title: 'Unknown app holds a sensitive privacy permission',
    severity: 'threat',
    steps: [
      'System Settings → Privacy & Security → review Accessibility / Screen Recording / Input Monitoring / FDA / Camera / Mic.',
      'Remove unknown apps. Keep your current trusted session intact.'
    ]
  },
  gate_gap: {
    title: '360 Gate gap — no verified control',
    severity: 'warning',
    steps: [
      'Connect the read-only connector or complete the checklist for this gate.',
      'Until verified, treat the gate as an explicit perimeter gap.'
    ]
  },
  content_integrity_change: {
    title: 'Unexpected content hash change',
    severity: 'threat',
    steps: [
      'Compare the file to the last known-good version / snapshot.',
      'If ransomware is suspected, disconnect external shares and restore from Time Machine or Maxam encrypted backup.',
      'Update the baseline only after you confirm the new content is legitimate.'
    ]
  }
};

function getRecommendation(code) {
  return RECOMMENDATIONS[code] || {
    title: code || 'Finding',
    severity: 'warning',
    steps: [
      'Review the finding details in the threat view.',
      'Apply only read-only investigation steps until the cause is clear.',
      'Never rotate passwords or revoke your only admin session from an untrusted device.'
    ]
  };
}

module.exports = { RECOMMENDATIONS, getRecommendation };
