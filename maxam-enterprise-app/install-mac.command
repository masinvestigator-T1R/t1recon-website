#!/bin/bash
# Maxam Enterprise — double-click installer for macOS Finder
# Opens Terminal, runs the same safe installer as the one-liner.
# Does NOT change passwords or system security settings.
# Does NOT install Node/Git silently — it tells you how if they are missing.

set -euo pipefail

cd "$(dirname "$0")"
export MAXAM_KEEP_OPEN=1

echo
echo "Starting Maxam Enterprise installer…"
echo "A Terminal window will show each step."
echo

# Prefer the sibling .sh (same folder in the repo). If this .command was
# downloaded alone to Desktop, fall back to curling the branch script.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INSTALL_SH="${SCRIPT_DIR}/install-mac.sh"

if [[ -f "${INSTALL_SH}" ]]; then
  chmod +x "${INSTALL_SH}" 2>/dev/null || true
  exec bash "${INSTALL_SH}"
fi

# Standalone .command dropped on Desktop without the repo yet
RAW_URL="https://raw.githubusercontent.com/masinvestigator-T1R/t1recon-website/cursor/maxam-enterprise-app-a523/maxam-enterprise-app/install-mac.sh"
echo "Local install-mac.sh not found next to this file."
echo "Downloading the official installer from GitHub…"
echo "  ${RAW_URL}"
echo
TMP="$(mktemp /tmp/maxam-install.XXXXXX.sh)"
if ! curl -fsSL "${RAW_URL}" -o "${TMP}"; then
  echo
  echo "❌ Could not download the installer. Check Wi‑Fi and try again."
  echo "   Or open Terminal and paste the one-liner from the README."
  echo
  read -r -p "Press Return to close…" _
  exit 1
fi
chmod +x "${TMP}"
exec bash "${TMP}"
