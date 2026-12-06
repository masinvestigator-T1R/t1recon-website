#!/bin/bash
# Thin wrapper — same installer as the double-click file.
# Prefer downloading install-mac.command and double-clicking it.
# Safe paste (no history-expansion characters):
#   bash ~/Desktop/install-mac.command
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
exec bash "${DIR}/install-mac.command" "$@"
