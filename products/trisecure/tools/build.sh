#!/usr/bin/env bash
# Build TriSecure distributables: installable Linux GUI + CLI scanner binaries.
# Product = runnable program that scans and shows findings — not a script pack.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="${HOME}/.local/bin:${PATH}"

python3 -m pip install -q -r requirements.txt

mkdir -p dist/release

# GUI scanner (windowed)
python3 -m PyInstaller --noconfirm --clean --onefile --windowed --name TriSecure \
  --hidden-import app \
  --hidden-import app.scanner.engine \
  --hidden-import app.licensing.license_core \
  --hidden-import app.billing.credits \
  --hidden-import app.billing.checkout \
  --hidden-import app.sweep.runner \
  --hidden-import app.ui.main_window \
  app/main.py

# CLI scanner (console)
python3 -m PyInstaller --noconfirm --onefile --name TriSecure-cli \
  --hidden-import app \
  --hidden-import app.scanner.engine \
  --hidden-import app.licensing.license_core \
  --hidden-import app.billing.credits \
  --hidden-import app.billing.checkout \
  --hidden-import app.sweep.runner \
  app/main.py

cp -f dist/TriSecure dist/release/TriSecure-linux-x86_64
cp -f dist/TriSecure-cli dist/release/TriSecure-cli-linux-x86_64

# Optional install helpers (not the product — document how to run the binary)
cat > dist/release/INSTALL-linux.txt <<'EOF'
TriSecure — Linux install (x86_64)

1. Download TriSecure-linux-x86_64 (desktop) or TriSecure-cli-linux-x86_64 (terminal).
2. Make it executable:  chmod +x TriSecure-linux-x86_64
3. Run it:              ./TriSecure-linux-x86_64
4. Click Buy TriSecure ($29.99) or paste your purchase code, then Run scan.
5. Findings appear in the app. Paid reports stay under ~/.config/trisecure/reports/.

CLI paid scan:
  ./TriSecure-cli-linux-x86_64 --cli --paid --out report.json

Windows and Mac installers are planned. Until then, use Linux x86_64 builds
or contact info@t1recon.com for platform status.

This product is an installable program — not a script, snippet, or code pack.
EOF

(
  cd dist/release
  sha256sum TriSecure-linux-x86_64 TriSecure-cli-linux-x86_64 INSTALL-linux.txt > SHA256SUMS.txt 2>/dev/null \
    || shasum -a 256 TriSecure-linux-x86_64 TriSecure-cli-linux-x86_64 INSTALL-linux.txt > SHA256SUMS.txt
)

echo "Packages:"
ls -la dist/release/
cat dist/release/SHA256SUMS.txt
