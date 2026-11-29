#!/usr/bin/env bash
# Build TriSecure Top Tier distributables (Linux GUI + CLI trainer + courseware zip).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="${HOME}/.local/bin:${PATH}"

python3 -m pip install -q -r requirements.txt

# Courseware export (JSON lessons for offline reading)
mkdir -p dist/release content
python3 - <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from app.lessons.catalog import LESSONS
Path("content/lessons.json").write_text(json.dumps(LESSONS, indent=2) + "\n", encoding="utf-8")
print("Wrote content/lessons.json")
PY

python3 -m PyInstaller --noconfirm --clean --onefile --windowed --name TriSecure \
  --hidden-import app --hidden-import app.lessons.catalog \
  --hidden-import app.licensing.license_core --hidden-import app.ui.main_window \
  app/main.py

python3 -m PyInstaller --noconfirm --onefile --name TriSecure-cli \
  --hidden-import app --hidden-import app.lessons.catalog \
  --hidden-import app.licensing.license_core \
  app/main.py

# Offline courseware zip (lessons + README)
rm -f dist/release/TriSecure-courseware.zip
(
  cd content
  printf '%s\n' \
    'TriSecure Top Tier — defensive fraud awareness courseware' \
    '' \
    'Recognition and prevention only. No offensive tooling.' \
    'Open lessons.json or use the TriSecure app/CLI trainer.' \
    > README.txt
  zip -q ../dist/release/TriSecure-courseware.zip lessons.json README.txt
)

mkdir -p dist/release
cp -f dist/TriSecure dist/release/TriSecure-linux-x86_64 2>/dev/null || true
cp -f dist/TriSecure-cli dist/release/TriSecure-cli-linux-x86_64 2>/dev/null || true

(
  cd dist/release
  sha256sum TriSecure-linux-x86_64 TriSecure-cli-linux-x86_64 TriSecure-courseware.zip > SHA256SUMS.txt 2>/dev/null \
    || shasum -a 256 TriSecure-linux-x86_64 TriSecure-cli-linux-x86_64 TriSecure-courseware.zip > SHA256SUMS.txt
)

echo "Packages:"
ls -la dist/release/
cat dist/release/SHA256SUMS.txt
