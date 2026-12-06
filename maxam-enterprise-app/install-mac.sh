#!/usr/bin/env bash
# Maxam Enterprise — one-click / one-line macOS installer
# Safe: never changes passwords, never changes system security settings,
# never installs software silently. Prints every step clearly.
set -euo pipefail

REPO_HTTPS="https://github.com/masinvestigator-T1R/t1recon-website.git"
REPO_BRANCH="${MAXAM_INSTALL_BRANCH:-cursor/maxam-enterprise-app-a523}"
DESKTOP="${HOME}/Desktop"
REPO_DIR="${DESKTOP}/t1recon-website"
APP_DIR="${REPO_DIR}/maxam-enterprise-app"
LAUNCHER_APP="${DESKTOP}/Maxam Enterprise.app"
ICON_SRC_JPG="${APP_DIR}/src/assets/maxam-enterprise-icon-1024.jpg"
ICON_SRC_SVG="${APP_DIR}/src/assets/brand-mark.svg"

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  ✅ %s\n' "$*"; }
info() { printf '  → %s\n' "$*"; }
warn() { printf '  ⚠️  %s\n' "$*"; }
fail() { printf '\n  ❌ %s\n\n' "$*" >&2; exit 1; }
step() { printf '\n'; bold "Step $1 — $2"; }

pause_if_double_click() {
  # When opened via Finder (.command), keep the window open on failure/success.
  if [[ "${MAXAM_KEEP_OPEN:-}" == "1" ]] || [[ "${TERM_PROGRAM:-}" == "Apple_Terminal" && -t 0 ]]; then
    echo
    read -r -p "Press Return to close this window… " _ || true
  fi
}

trap 'code=$?; if [[ $code -ne 0 ]]; then echo; warn "Install stopped (exit $code). Nothing was done to your passwords or macOS security settings."; pause_if_double_click; fi' EXIT

clear_banner() {
  echo
  bold "════════════════════════════════════════════════════"
  bold "  Maxam Enterprise — Mac installer"
  bold "  Operation Air Tight · for Maxam Scott"
  bold "════════════════════════════════════════════════════"
  echo
  info "This installer only: checks tools, downloads the app to your Desktop,"
  info "runs npm install, creates a Desktop launcher, and starts the app."
  info "It will NOT change passwords, Firewall, FileVault, SIP, or TCC."
  echo
}

need_macos() {
  if [[ "$(uname -s)" != "Darwin" ]]; then
    fail "This installer is for macOS (iMac). You're on: $(uname -s)"
  fi
}

check_git() {
  step "1/6" "Checking for Git"
  if command -v git >/dev/null 2>&1; then
    ok "Git found: $(git --version)"
    return 0
  fi
  warn "Git is not installed."
  echo
  bold "How to install Git (you choose one):"
  echo "  A) Install Xcode Command Line Tools (Apple):"
  echo "       Open Terminal and run:  xcode-select --install"
  echo "     Then click Install in the popup and re-run this installer."
  echo
  echo "  B) Install from https://git-scm.com/download/mac"
  echo
  fail "Git is required. Install it with one of the options above, then run this again."
}

check_node() {
  step "2/6" "Checking for Node.js"
  if command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
    local ver major
    ver="$(node -v 2>/dev/null || true)"
    major="$(node -p "process.versions.node.split('.')[0]" 2>/dev/null || echo 0)"
    ok "Node.js found: ${ver}"
    ok "npm found: $(npm -v 2>/dev/null || echo unknown)"
    if [[ "${major}" -lt 18 ]]; then
      warn "Node.js 18+ is recommended (you have ${ver})."
      echo "  Update from https://nodejs.org (LTS) — do not use a silent installer from this script."
      fail "Please install Node.js 18 or newer, then run this again."
    fi
    return 0
  fi
  warn "Node.js / npm is not installed."
  echo
  bold "How to install Node.js (you choose one — nothing is installed for you):"
  echo "  A) Recommended: download the macOS LTS installer from"
  echo "       https://nodejs.org"
  echo "     Open the .pkg, follow the screens, then re-run this installer."
  echo
  echo "  B) If you use Homebrew and already have it:"
  echo "       brew install node"
  echo "     (This script will not run brew for you.)"
  echo
  fail "Node.js is required. Install it, then run this again."
}

clone_or_update() {
  step "3/6" "Getting Maxam Enterprise onto your Desktop"
  mkdir -p "${DESKTOP}"
  if [[ -d "${REPO_DIR}/.git" ]]; then
    info "Found existing copy: ${REPO_DIR}"
    info "Updating branch ${REPO_BRANCH}…"
    (
      cd "${REPO_DIR}"
      git fetch origin "${REPO_BRANCH}" || git fetch origin
      git checkout "${REPO_BRANCH}" 2>/dev/null || git checkout -b "${REPO_BRANCH}" "origin/${REPO_BRANCH}"
      git pull --ff-only origin "${REPO_BRANCH}" || git pull --ff-only
    ) || fail "Could not update the repo. Check your internet connection and try again."
    ok "Repo updated."
  else
    if [[ -e "${REPO_DIR}" ]]; then
      fail "Something already exists at ${REPO_DIR} but it is not a git repo. Move or rename it, then try again."
    fi
    info "Cloning into ${REPO_DIR}"
    info "Branch: ${REPO_BRANCH}"
    git clone --branch "${REPO_BRANCH}" --single-branch "${REPO_HTTPS}" "${REPO_DIR}" \
      || fail "Clone failed. Check Wi‑Fi and that the GitHub repo is reachable, then try again."
    ok "Cloned to Desktop."
  fi

  if [[ ! -d "${APP_DIR}" ]]; then
    fail "App folder missing after download: ${APP_DIR}"
  fi
  ok "App folder ready: ${APP_DIR}"
}

npm_install() {
  step "4/6" "Installing app packages (npm install)"
  info "This can take a few minutes the first time. Visible progress below."
  (
    cd "${APP_DIR}"
    npm install
  ) || fail "npm install failed. Scroll up for the error. Often fixed by updating Node.js from https://nodejs.org and retrying."
  ok "npm install finished."
}

build_launcher_icon() {
  local resources="$1"
  local work iconset icns
  work="$(mktemp -d /tmp/maxam-icon.XXXXXX)"
  iconset="${work}/AppIcon.iconset"
  icns="${resources}/AppIcon.icns"
  mkdir -p "${iconset}" "${resources}"

  local src=""
  if [[ -f "${ICON_SRC_JPG}" ]]; then
    src="${ICON_SRC_JPG}"
  elif [[ -f "${ICON_SRC_SVG}" ]] && command -v sips >/dev/null 2>&1; then
    # sips may not read SVG well; prefer jpg
    src="${ICON_SRC_SVG}"
  fi

  if [[ -z "${src}" ]] || ! command -v sips >/dev/null 2>&1; then
    warn "Could not build crest .icns (sips/icon missing). Launcher will use the default icon."
    rm -rf "${work}"
    return 0
  fi

  # Master PNG
  sips -s format png "${src}" --out "${work}/master.png" >/dev/null 2>&1 || {
    warn "Icon convert failed; launcher will use the default icon."
    rm -rf "${work}"
    return 0
  }

  local size
  for size in 16 32 64 128 256 512 1024; do
    sips -z "${size}" "${size}" "${work}/master.png" --out "${iconset}/icon_${size}x${size}.png" >/dev/null 2>&1 || true
    if [[ "${size}" -lt 1024 ]]; then
      local d=$((size * 2))
      sips -z "${d}" "${d}" "${work}/master.png" --out "${iconset}/icon_${size}x${size}@2x.png" >/dev/null 2>&1 || true
    fi
  done

  if command -v iconutil >/dev/null 2>&1; then
    if iconutil -c icns "${iconset}" -o "${icns}" >/dev/null 2>&1; then
      ok "Crest icon attached to Desktop launcher."
    else
      warn "iconutil failed; launcher will use the default icon."
    fi
  else
    warn "iconutil not available; launcher will use the default icon."
  fi
  rm -rf "${work}"
}

create_desktop_launcher() {
  step "5/6" "Creating Desktop launcher with Maxam crest"
  local macos_dir contents resources
  contents="${LAUNCHER_APP}/Contents"
  macos_dir="${contents}/MacOS"
  resources="${contents}/Resources"

  rm -rf "${LAUNCHER_APP}"
  mkdir -p "${macos_dir}" "${resources}"

  cat > "${macos_dir}/MaxamEnterprise" <<EOF
#!/bin/bash
# Maxam Enterprise Desktop launcher — starts the app only.
cd "${APP_DIR}" || {
  osascript -e 'display alert "Maxam Enterprise" message "Could not find the app folder at ${APP_DIR}. Run the installer again." as critical'
  exit 1
}
export MAXAM_MOCK="\${MAXAM_MOCK:-1}"
# Prefer npx/electron from local install
if [[ -x "./node_modules/.bin/electron" ]]; then
  exec ./node_modules/.bin/electron . --mock
fi
exec npm run dev
EOF
  chmod +x "${macos_dir}/MaxamEnterprise"

  cat > "${contents}/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Maxam Enterprise</string>
  <key>CFBundleDisplayName</key><string>Maxam Enterprise</string>
  <key>CFBundleIdentifier</key><string>com.maxam.enterprise.launcher</string>
  <key>CFBundleVersion</key><string>1.0.0</string>
  <key>CFBundleShortVersionString</key><string>1.0.0</string>
  <key>CFBundleExecutable</key><string>MaxamEnterprise</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST

  build_launcher_icon "${resources}"

  # Also drop a simple .command next to it (backup if Gatekeeper blocks .app from unsigned script)
  cat > "${DESKTOP}/Maxam Enterprise.command" <<EOF
#!/bin/bash
cd "${APP_DIR}" || { echo "Missing ${APP_DIR}"; read -r; exit 1; }
export MAXAM_MOCK="\${MAXAM_MOCK:-1}"
if [[ -x "./node_modules/.bin/electron" ]]; then
  exec ./node_modules/.bin/electron . --mock
fi
exec npm run dev
EOF
  chmod +x "${DESKTOP}/Maxam Enterprise.command"

  ok "Launcher created: ${LAUNCHER_APP}"
  ok "Backup double-click file: ${DESKTOP}/Maxam Enterprise.command"
}

launch_app() {
  step "6/6" "Launching Maxam Enterprise"
  info "Opening the Desktop launcher…"
  if [[ -d "${LAUNCHER_APP}" ]]; then
    open "${LAUNCHER_APP}" || {
      warn "open .app failed — starting with npm instead."
      ( cd "${APP_DIR}" && MAXAM_MOCK=1 npm run dev ) &
    }
  else
    ( cd "${APP_DIR}" && MAXAM_MOCK=1 npm run dev ) &
  fi
  ok "Launch requested. The Maxam Enterprise window should appear shortly."
}

main() {
  clear_banner
  need_macos
  check_git
  check_node
  clone_or_update
  npm_install
  create_desktop_launcher
  launch_app

  echo
  bold "════════════════════════════════════════════════════"
  bold "  Done — Maxam Enterprise is ready"
  bold "════════════════════════════════════════════════════"
  echo
  ok "App files:  ${APP_DIR}"
  ok "Launcher:   ${LAUNCHER_APP}"
  ok "Also:       ${DESKTOP}/Maxam Enterprise.command"
  echo
  info "Next time: double-click “Maxam Enterprise” on your Desktop."
  info "Mock demo mode is on by default for first runs (MAXAM_MOCK=1)."
  echo
  pause_if_double_click
  trap - EXIT
}

main "$@"
