# Maxam Guard — build and run

## Product

**Maxam Guard** is preventative data assessment software for systems the customer owns or administers. It runs a local posture scan and lists recommended hardening actions. It does not collect secrets and is not offensive tooling.

## Run from source

```bash
cd products/maxam-guard
python3 -m pip install -r requirements.txt
python3 -m app.main                 # GUI
python3 -m app.main --cli --out report.json
```

Activate a demo license (optional):

```bash
export MAXAM_GUARD_LICENSE_PATH=/tmp/mg-license.dat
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
cd products/maxam-guard
chmod +x tools/build.sh
./tools/build.sh
```

Artifacts (this environment produces Linux x86_64):

| File | Role |
|------|------|
| `dist/release/MaxamGuard-linux-x86_64` | GUI one-file binary |
| `dist/release/MaxamGuard-cli-linux-x86_64` | CLI one-file binary |
| `dist/release/SHA256SUMS.txt` | Download integrity checksums |

Website download mirror path: `/downloads/maxam-guard/`.

Windows and macOS builds require those hosts (or CI runners) plus Authenticode / notarization per `CODE_SIGNING_AND_LICENSING.md`.

## Scope reminder

Defensive recommendations only (MFA, patching, phishing awareness, least privilege, backups, share audits). No exploit code, payloads, or unauthorized-access tooling.
