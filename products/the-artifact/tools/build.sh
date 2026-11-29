#!/usr/bin/env bash
# Build The Artifact distributables: secure Linux GUI + tri-secure CLI.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="${HOME}/.local/bin:${PATH}"

python3 tools/build_manifest.py

# PyInstaller packs bytecode into a one-file archive (tamper-resistant packaging).
python3 -m PyInstaller --noconfirm --clean the-artifact.spec

# Tri-secure CLI (console) for scripted Linux assessments
python3 -m PyInstaller --noconfirm --onefile --name TheArtifact-tri-secure-cli \
  --add-data "app/resources:resources" \
  --hidden-import app --hidden-import app.scanner.engine \
  --hidden-import app.licensing.license_core --hidden-import app.integrity.verify \
  app/main.py

mkdir -p dist/release
cp -f dist/TheArtifact "dist/release/TheArtifact-linux-x86_64" 2>/dev/null || true
cp -f dist/TheArtifact-tri-secure-cli "dist/release/TheArtifact-tri-secure-cli-linux-x86_64" 2>/dev/null || true

(
  cd dist/release
  sha256sum TheArtifact-linux-x86_64 TheArtifact-tri-secure-cli-linux-x86_64 > SHA256SUMS.txt 2>/dev/null || \
    shasum -a 256 TheArtifact-linux-x86_64 TheArtifact-tri-secure-cli-linux-x86_64 > SHA256SUMS.txt
)

echo "Artifacts:"
ls -la dist/release/
cat dist/release/SHA256SUMS.txt
