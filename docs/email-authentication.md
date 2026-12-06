# Email authentication for t1recon.com (SPF / DKIM / DMARC)

**Purpose:** Reduce phishing and spoofing of `@t1recon.com` addresses (for example `info@`, `mscott@`, `security@`). DNS records are set at the domain registrar / DNS host — they are not deployed by this GitHub Pages repo.

Recommended posture: **SPF + DKIM + DMARC** with a gradually tightening DMARC policy (`none` → `quarantine` → `reject`).

## 1. SPF (Sender Policy Framework)

Publishes which servers may send mail for the domain.

Suggested TXT record at the zone apex (`t1recon.com`):

```txt
v=spf1 include:_spf.google.com ~all
```

Adjust `include:` mechanisms to match your real outbound providers (Google Workspace, Microsoft 365, transactional mailer, etc.). Use a single SPF TXT record; nest additional providers with `include:`. Prefer `~all` (soft fail) while validating, then harden to `-all` once all legitimate senders are listed.

## 2. DKIM (DomainKeys Identified Mail)

Signs outbound messages so receivers can verify they were authorized by the domain owner.

1. Enable DKIM in your mail provider (Google Admin → Apps → Gmail → Authenticate email, or equivalent).
2. Publish the provider’s CNAME or TXT records (often `google._domainkey.t1recon.com` or similar).
3. Confirm headers on a test message include a passing `DKIM-Signature` for `t1recon.com`.

## 3. DMARC (Domain-based Message Authentication)

Tells receivers what to do when SPF/DKIM fail alignment, and where to send aggregate reports.

Start with monitoring only:

```txt
; Name: _dmarc.t1recon.com
; Type: TXT
v=DMARC1; p=none; rua=mailto:dmarc@t1recon.com; ruf=mailto:dmarc@t1recon.com; fo=1; adkim=s; aspf=s; pct=100
```

After reports look clean for a period of normal mail:

```txt
v=DMARC1; p=quarantine; rua=mailto:dmarc@t1recon.com; fo=1; adkim=s; aspf=s; pct=100
```

Then, when ready for strong anti-spoofing:

```txt
v=DMARC1; p=reject; rua=mailto:dmarc@t1recon.com; fo=1; adkim=s; aspf=s; pct=100
```

Create the `dmarc@t1recon.com` mailbox (or forwarder) before enabling `rua`/`ruf`.

## 4. Related hardening

| Item | Recommendation |
|------|----------------|
| BIMI (optional) | After DMARC `quarantine`/`reject`, consider a verified mark certificate for brand logos in supporting clients. |
| MTA-STS / TLS-RPT | Optional further transport security for inbound SMTP. |
| Display-name spoofing | Train staff; DMARC does not stop lookalike domains (`t1recon-secure.com`). Monitor lookalikes separately. |
| `security@t1recon.com` | Create and monitor; listed in `/.well-known/security.txt`. |

## 5. Verification checklist

1. [ ] SPF TXT present; `dig TXT t1recon.com` shows one SPF policy.
2. [ ] DKIM enabled; test message DKIM = pass.
3. [ ] DMARC TXT at `_dmarc.t1recon.com`; start at `p=none`.
4. [ ] Aggregate reports arriving at `rua`.
5. [ ] Tighten to `quarantine`, then `reject`.
6. [ ] Confirm Google Postmaster / MX Toolbox / mail-tester scores are clean.

## 6. Operator note

Until these DNS records are published at the live DNS host for `t1recon.com`, spoofed mail claiming to be from the domain can still be delivered by receivers that do not enforce authentication. Treat DNS publish as a required follow-up for OPERATION AIR TIGHT.
