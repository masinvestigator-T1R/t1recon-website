#!/usr/bin/env bash
# Build Maxam Guard distributable (one-file PyInstaller binary).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="${HOME}/.local/bin:${PATH}"

python3 tools/build_manifest.py

# Optional light obfuscation: compile package to bytecode before bundling is
# handled by PyInstaller (PYZ archive). Additional string wrapping is avoided
# so the product remains maintainable and defensive-scope clear.

python3 -m PyInstaller --noconfirm --clean maxam-guard.spec

# Also produce a CLI-capable sibling by re-running with console for ops verification
python3 -m PyInstaller --noconfirm --onefile --name MaxamGuard-cli \
  --add-data "app/resources:resources" \
  --hidden-import app --hidden-import app.scanner.engine \
  --hidden-import app.licensing.license_core --hidden-import app.integrity.verify \
  app/main.py

mkdir -p dist/release
cp -f dist/MaxamGuard dist/release/MaxamGuard-linux-x86_64 2>/dev/null || true
cp -f dist/MaxamGuard-cli dist/release/MaxamGuard-cli-linux-x86_64 2>/dev/null || true

# Checksums for download portal
(
  cd dist/release
  sha256sum MaxamGuard-linux-x86_64 MaxamGuard-cli-linux-x86_64 > SHA256SUMS.txt 2>/dev/null || \
    shasum -a 256 MaxamGuard-linux-x86_64 MaxamGuard-cli-linux-x86_64 > SHA256SUMS.txt
)

echo "Artifacts:"
ls -la dist/release/
cat dist/release/SHA256SUMS.txt
