# TriSecure Assess — build and run

## Product

**TriSecure Assess** is secure, tri-secure preventative data assessment software for systems the customer owns or administers. It runs a local posture scan (Linux-ready) and lists recommended hardening actions. It does not collect secrets and is not offensive tooling.

## Run from source

```bash
cd products/trisecure-assess
python3 -m pip install -r requirements.txt
python3 -m app.main                 # secure GUI
python3 -m app.main --cli --out report.json   # tri-secure CLI mode
```

Activate a demo license (optional):

```bash
export TRISECURE_ASSESS_LICENSE_PATH=/tmp/trisecure-assess-license.dat
python3 -c "
from pathlib import Path
import sys
sys.path.insert(0,'.')
from app.licensing import LicenseManager
LicenseManager().activate(Path('keys/demo_license.token').read_text())
print(LicenseManager().current())
"
```

## Build distributable

```bash
cd products/trisecure-assess
chmod +x tools/build.sh
./tools/build.sh
```

Packages (this environment produces Linux x86_64):

| File | Role |
|------|------|
| `dist/release/TriSecureAssess-linux-x86_64` | Secure GUI one-file binary |
| `dist/release/TriSecureAssess-cli-linux-x86_64` | Tri-secure CLI one-file binary |
| `dist/release/SHA256SUMS.txt` | Download integrity checksums |

Website download mirror path: `/downloads/trisecure-assess/`.

Windows and macOS builds require those hosts (or CI runners) plus Authenticode / notarization per `CODE_SIGNING_AND_LICENSING.md`.

## Scope reminder

Defensive recommendations only (MFA, patching, phishing awareness, least privilege, backups, share audits). No exploit code, payloads, or unauthorized-access tooling.
