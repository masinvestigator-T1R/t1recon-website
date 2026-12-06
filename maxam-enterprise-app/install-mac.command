#!/bin/bash
# Maxam Enterprise — single double-click installer for macOS (Finder)
# Download THIS one file only. Zero admin password. No Homebrew. No git required.
#
# Safe rules:
# - Never asks for an administrator password (never uses sudo)
# - Never stores, changes, or logs passwords
# - Never changes macOS security settings
# - Asks you to press Enter before any download or install
#
# If a browser download strips the executable bit, open Terminal once and run:
#   bash ~/Desktop/install-mac.command
# (that line uses only safe characters)

set -euo pipefail

REPO_OWNER="masinvestigator-T1R"
REPO_NAME="t1recon-website"
REPO_BRANCH="${MAXAM_INSTALL_BRANCH:-cursor/maxam-enterprise-app-a523}"
ZIP_URL="https://codeload.github.com/${REPO_OWNER}/${REPO_NAME}/zip/refs/heads/${REPO_BRANCH}"
DESKTOP="${HOME}/Desktop"
REPO_DIR="${DESKTOP}/t1recon-website"
APP_DIR="${REPO_DIR}/maxam-enterprise-app"
APP_BUNDLE_NAME="Maxam Enterprise.app"
MAXAM_HOME="${HOME}/.maxam"
NODE_ROOT="${MAXAM_HOME}/node"
ICON_SRC_JPG="${APP_DIR}/src/assets/maxam-enterprise-icon-1024.jpg"
WORK_DIR="${MAXAM_HOME}/install-tmp"
# Override targets for sandbox/dry verification (Linux CI)
APPS_SYSTEM_DIR="${MAXAM_APPS_SYSTEM_DIR:-/Applications}"
APPS_USER_DIR="${MAXAM_APPS_USER_DIR:-${HOME}/Applications}"
DRY_RUN="${MAXAM_INSTALL_DRY_RUN:-0}"
SKIP_PACK="${MAXAM_INSTALL_SKIP_PACK:-0}"
FORCE_UNAME_M="${MAXAM_FORCE_UNAME_M:-}"

INSTALLED_APP_PATH=""
USED_NODE_PATH=""

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  [ok] %s\n' "$*"; }
info() { printf '  --> %s\n' "$*"; }
warn() { printf '  [note] %s\n' "$*"; }

pause_end() {
  echo
  if [[ -t 0 && "${DRY_RUN}" != "1" ]]; then
    read -r -p "Press Return to close this window... " _ || true
  fi
}

fail() {
  printf '\n  [error] %s\n\n' "$*" >&2
  printf 'Nothing was done to your passwords or macOS security settings.\n'
  printf 'No administrator password was required or used.\n'
  pause_end
  exit 1
}

step() { printf '\n'; bold "Step $1 — $2"; }

on_exit() {
  code=$?
  if [[ "${code}" -ne 0 ]]; then
    echo
    warn "Install stopped (exit ${code})."
    warn "Nothing was done to your passwords or macOS security settings."
    pause_end
  fi
}
trap on_exit EXIT

uname_m() {
  if [[ -n "${FORCE_UNAME_M}" ]]; then
    printf '%s' "${FORCE_UNAME_M}"
  else
    uname -m
  fi
}

machine_arch() {
  local m
  m="$(uname_m)"
  case "${m}" in
    arm64|aarch64) printf 'arm64' ;;
    x86_64|amd64)  printf 'x64' ;;
    *)             printf '%s' "${m}" ;;
  esac
}

darwin_node_arch() {
  local a
  a="$(machine_arch)"
  if [[ "${a}" == "arm64" ]]; then
    printf 'darwin-arm64'
  elif [[ "${a}" == "x64" ]]; then
    printf 'darwin-x64'
  else
    fail "Unsupported Mac CPU architecture: $(uname_m). Need Apple Silicon (arm64) or Intel (x64)."
  fi
}

eb_arch_flag() {
  local a
  a="$(machine_arch)"
  if [[ "${a}" == "arm64" ]]; then
    printf '%s' '--arm64'
  else
    printf '%s' '--x64'
  fi
}

use_user_node_path() {
  if [[ -x "${NODE_ROOT}/bin/node" && -x "${NODE_ROOT}/bin/npm" ]]; then
    export PATH="${NODE_ROOT}/bin:${PATH}"
    USED_NODE_PATH="${NODE_ROOT}/bin/node"
  fi
}

system_node_ok() {
  command -v node >/dev/null 2>&1 || return 1
  command -v npm >/dev/null 2>&1 || return 1
  local major
  major="$(node -p "process.versions.node.split('.')[0]" 2>/dev/null || echo 0)"
  [[ "${major}" -ge 18 ]]
}

resolve_node() {
  use_user_node_path
  if system_node_ok; then
    USED_NODE_PATH="$(command -v node)"
    return 0
  fi
  return 1
}

latest_lts_version() {
  # Prefer current Node 22 LTS for Electron 33 compatibility; fall back to any LTS, then pin.
  local ver=""
  if command -v python3 >/dev/null 2>&1; then
    ver="$(
      curl -fsSL "https://nodejs.org/dist/index.json" \
        | python3 -c 'import json,sys
data=json.load(sys.stdin)
# Prefer v22 LTS line
for row in data:
    if row.get("lts") and str(row.get("version","")).startswith("v22."):
        print(row["version"])
        raise SystemExit
# Else first truthy LTS
for row in data:
    if row.get("lts"):
        print(row["version"])
        raise SystemExit
' 2>/dev/null || true
    )"
  fi
  if [[ -z "${ver}" ]]; then
    ver="v22.12.0"
    warn "Could not read latest LTS list. Using pinned Node ${ver}."
  fi
  printf '%s' "${ver}"
}

banner() {
  echo
  bold "===================================================="
  bold "  Maxam Enterprise — Mac installer"
  bold "  Operation Air Tight · for Maxam Scott"
  bold "===================================================="
  echo
  info "Double-click installer. No Terminal typing required."
  info "No administrator password. No Homebrew. No sudo."
  info "This will NOT change passwords or macOS security settings."
  if [[ "${DRY_RUN}" == "1" ]]; then
    warn "DRY RUN mode (MAXAM_INSTALL_DRY_RUN=1) — downloads/checks only where noted."
  fi
  echo
}

need_macos_or_sandbox() {
  local os
  os="$(uname -s)"
  if [[ "${os}" == "Darwin" ]]; then
    return 0
  fi
  if [[ "${DRY_RUN}" == "1" || -n "${MAXAM_APPS_SYSTEM_DIR:-}" ]]; then
    warn "Not macOS (${os}). Continuing only because sandbox/dry-run overrides are set."
    return 0
  fi
  fail "This installer is for macOS (iMac). Detected: ${os}"
}

confirm_plan() {
  step "1/7" "Confirm before any download or install"
  local arch node_arch
  arch="$(machine_arch)"
  node_arch="$(darwin_node_arch)"

  echo
  bold "Here is exactly what will happen (home folder + Applications):"
  echo
  echo "  1) If Node.js 18+ is already on this Mac, reuse it."
  echo "     If not, download the official Node.js macOS tarball for ${node_arch}"
  echo "     from nodejs.org, verify the published SHA256 checksum,"
  echo "     and unpack it into:"
  echo "       ${NODE_ROOT}"
  echo
  echo "  2) Download the Maxam Enterprise source zip from GitHub"
  echo "     (branch ${REPO_BRANCH}) via:"
  echo "       ${ZIP_URL}"
  echo "     then place or update the app at:"
  echo "       ${REPO_DIR}"
  echo "     (local extras kept; data under ~/.maxam is kept)"
  echo
  echo "  3) Run npm install inside the app folder (using that Node)."
  echo
  echo "  4) Build a real Maxam Enterprise.app (electron-builder, unsigned,"
  echo "     arch $(machine_arch), crest icon)."
  echo
  echo "  5) Install the .app into ${APPS_SYSTEM_DIR} if writable without a password."
  echo "     If not writable, fall back to ${APPS_USER_DIR} (still no sudo)."
  echo
  echo "  No Homebrew. No admin password. No system setting changes."
  echo
  if [[ -t 0 && "${DRY_RUN}" != "1" ]]; then
    read -r -p "Press Enter to continue, or press Ctrl-C to cancel... " _ || true
  else
    info "Non-interactive or dry-run — continuing."
  fi
  ok "Confirmed. Starting."
}

install_user_node_if_needed() {
  step "2/7" "Node.js (user-space, no admin)"
  use_user_node_path
  if system_node_ok; then
    ok "Using existing Node.js: $(node -v) / npm $(npm -v)"
    ok "Path: $(command -v node)"
    USED_NODE_PATH="$(command -v node)"
    return 0
  fi

  if [[ -x "${NODE_ROOT}/bin/node" ]]; then
    use_user_node_path
    if system_node_ok; then
      ok "Using previously installed user-space Node: $(node -v)"
      USED_NODE_PATH="$(command -v node)"
      return 0
    fi
  fi

  local ver node_arch name tarball url sums_url line expected actual
  ver="$(latest_lts_version)"
  case "${ver}" in
    v*) ;;
    *) ver="v${ver}" ;;
  esac
  node_arch="$(darwin_node_arch)"
  name="node-${ver}-${node_arch}"
  tarball="${name}.tar.gz"
  url="https://nodejs.org/dist/${ver}/${tarball}"
  sums_url="https://nodejs.org/dist/${ver}/SHASUMS256.txt"

  mkdir -p "${WORK_DIR}" "${MAXAM_HOME}"
  info "Downloading official Node.js ${ver} (${node_arch})..."
  info "From: ${url}"

  if [[ "${DRY_RUN}" == "1" && "${MAXAM_VERIFY_NODE_CHECKSUM:-1}" == "1" ]]; then
    # Honest Linux verification path: fetch SHASUMS and optionally sample the tarball header,
    # without requiring a full darwin unpack on Linux.
    curl -fsSL "${sums_url}" -o "${WORK_DIR}/SHASUMS256.txt" \
      || fail "Could not download Node.js checksums from ${sums_url}"
    line="$(grep "  ${tarball}\$" "${WORK_DIR}/SHASUMS256.txt" || true)"
    if [[ -z "${line}" ]]; then
      fail "Checksum entry for ${tarball} not found in SHASUMS256.txt"
    fi
    expected="$(printf '%s' "${line}" | awk '{print $1}')"
    ok "SHASUMS entry found for ${tarball}"
    info "Expected SHA256: ${expected}"
    if [[ "${MAXAM_VERIFY_DOWNLOAD_TARBALL:-0}" == "1" ]]; then
      info "Downloading full darwin tarball to verify checksum (large)..."
      curl -fL --progress-bar "${url}" -o "${WORK_DIR}/${tarball}" \
        || fail "Could not download Node.js tarball."
      actual="$(shasum -a 256 "${WORK_DIR}/${tarball}" | awk '{print $1}')"
      if [[ "${expected}" != "${actual}" ]]; then
        fail "Node.js checksum mismatch."
      fi
      ok "SHA256 checksum verified for darwin tarball."
    else
      # HEAD/range check that URL resolves
      curl -fsI "${url}" | head -n 1 | grep -E '200|302|301' >/dev/null \
        || fail "Node.js tarball URL did not resolve: ${url}"
      ok "Node.js tarball URL resolves (checksum entry verified; full tarball download skipped in this dry-run)."
    fi
    return 0
  fi

  curl -fL --progress-bar "${url}" -o "${WORK_DIR}/${tarball}" \
    || fail "Could not download Node.js. Check Wi-Fi and try again."

  info "Downloading published SHA256 list..."
  curl -fsSL "${sums_url}" -o "${WORK_DIR}/SHASUMS256.txt" \
    || fail "Could not download Node.js checksums."

  line="$(grep "  ${tarball}\$" "${WORK_DIR}/SHASUMS256.txt" || true)"
  if [[ -z "${line}" ]]; then
    fail "Checksum entry for ${tarball} not found in SHASUMS256.txt"
  fi
  expected="$(printf '%s' "${line}" | awk '{print $1}')"
  actual="$(shasum -a 256 "${WORK_DIR}/${tarball}" | awk '{print $1}')"
  if [[ "${expected}" != "${actual}" ]]; then
    fail "Node.js checksum mismatch. Download may be corrupted. Please re-run the installer."
  fi
  ok "SHA256 checksum verified."

  info "Unpacking into ${NODE_ROOT} ..."
  rm -rf "${NODE_ROOT}"
  mkdir -p "${MAXAM_HOME}"
  tar -xzf "${WORK_DIR}/${tarball}" -C "${MAXAM_HOME}"
  local extracted
  extracted="${MAXAM_HOME}/${name}"
  if [[ -d "${extracted}" ]]; then
    mv "${extracted}" "${NODE_ROOT}"
  else
    extracted="$(find "${MAXAM_HOME}" -maxdepth 1 -type d -name 'node-v*' | head -1 || true)"
    if [[ -n "${extracted}" && -d "${extracted}" ]]; then
      rm -rf "${NODE_ROOT}"
      mv "${extracted}" "${NODE_ROOT}"
    else
      fail "Could not find unpacked Node.js folder."
    fi
  fi

  use_user_node_path
  if system_node_ok; then
    ok "User-space Node ready: $(node -v) / npm $(npm -v)"
    ok "Location: ${NODE_ROOT}"
    USED_NODE_PATH="$(command -v node)"
  else
    fail "Node.js unpacked but not working. Please re-run the installer."
  fi
}

download_repo_zip() {
  step "3/7" "Download Maxam Enterprise source (zip, no git required)"
  mkdir -p "${WORK_DIR}" "${DESKTOP}"

  if [[ "${DRY_RUN}" == "1" && "${MAXAM_SKIP_ZIP:-0}" == "1" ]]; then
    warn "Skipping zip download (MAXAM_SKIP_ZIP=1)."
    if [[ -d "${APP_DIR}" ]]; then
      ok "Using existing app folder: ${APP_DIR}"
      return 0
    fi
    fail "DRY_RUN skip zip requested but ${APP_DIR} is missing."
  fi

  local zip_path extract_root
  zip_path="${WORK_DIR}/maxam-src.zip"
  info "Downloading branch zip..."
  info "From: ${ZIP_URL}"

  if curl -fL --progress-bar "${ZIP_URL}" -o "${zip_path}"; then
    ok "Zip downloaded."
  else
    warn "GitHub zip download failed (repo may be private, or Wi-Fi issue)."
    if command -v git >/dev/null 2>&1; then
      info "Falling back to git (already on this Mac) — still no admin password."
      if [[ -d "${REPO_DIR}/.git" ]]; then
        (
          cd "${REPO_DIR}"
          git fetch origin "${REPO_BRANCH}" || git fetch origin
          git checkout "${REPO_BRANCH}" 2>/dev/null || git checkout -B "${REPO_BRANCH}" "origin/${REPO_BRANCH}"
          git pull --ff-only origin "${REPO_BRANCH}" || git pull --ff-only
        ) || fail "git update failed. Check Wi-Fi and GitHub access."
        ok "Repo updated with git."
        return 0
      fi
      if [[ -e "${REPO_DIR}" ]]; then
        fail "Folder ${REPO_DIR} exists but is not a git repo, and zip download failed. Move or rename that folder, then run this installer again."
      fi
      git clone --branch "${REPO_BRANCH}" --single-branch "https://github.com/${REPO_OWNER}/${REPO_NAME}.git" "${REPO_DIR}" \
        || fail "git clone failed. If the repo is private, sign in to GitHub in a browser first, or ask for access."
      ok "Repo cloned with git."
      return 0
    fi
    fail "Could not download the app zip, and git is not available. Check Wi-Fi. If the GitHub repo is private, ask the owner for access, then run this again."
  fi

  info "Unzipping..."
  rm -rf "${WORK_DIR}/extract"
  mkdir -p "${WORK_DIR}/extract"
  if command -v unzip >/dev/null 2>&1; then
    unzip -q "${zip_path}" -d "${WORK_DIR}/extract" \
      || fail "unzip failed."
  else
    ditto -x -k "${zip_path}" "${WORK_DIR}/extract" 2>/dev/null \
      || python3 - <<PY || fail "Could not unzip the download."
import zipfile
zipfile.ZipFile("${zip_path}").extractall("${WORK_DIR}/extract")
PY
  fi

  extract_root="$(find "${WORK_DIR}/extract" -mindepth 1 -maxdepth 1 -type d | head -1 || true)"
  if [[ -z "${extract_root}" || ! -d "${extract_root}" ]]; then
    fail "Zip had no folder inside. Download may be wrong."
  fi

  info "Updating ${REPO_DIR} in place (keeps extra local files; ~/.maxam untouched)..."
  mkdir -p "${REPO_DIR}"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a "${extract_root}/" "${REPO_DIR}/"
  else
    cp -R "${extract_root}/." "${REPO_DIR}/"
  fi

  if [[ -d "${APP_DIR}" ]]; then
    ok "App folder ready: ${APP_DIR}"
  else
    fail "App folder missing after unzip: ${APP_DIR}"
  fi
}

npm_install_step() {
  step "4/7" "Installing app packages (npm install)"
  resolve_node || fail "Node.js is not available."
  info "Using Node: $(command -v node) ($(node -v))"
  if [[ "${DRY_RUN}" == "1" && "${MAXAM_SKIP_NPM:-0}" == "1" ]]; then
    warn "Skipping npm install (MAXAM_SKIP_NPM=1)."
    return 0
  fi
  info "This can take a few minutes the first time."
  (
    cd "${APP_DIR}"
    npm install
  ) || fail "npm install failed. Scroll up for details, then run this installer again."
  ok "npm install finished."
}

make_icns_from_jpg() {
  local dest_icns="$1"
  local work iconset
  work="$(mktemp -d /tmp/maxam-icon.XXXXXX)"
  iconset="${work}/AppIcon.iconset"
  mkdir -p "${iconset}"

  if [[ ! -f "${ICON_SRC_JPG}" ]]; then
    warn "Crest jpg missing; builder may use default icon."
    rm -rf "${work}"
    return 1
  fi
  if command -v sips >/dev/null 2>&1 && command -v iconutil >/dev/null 2>&1; then
    sips -s format png "${ICON_SRC_JPG}" --out "${work}/master.png" >/dev/null 2>&1 || {
      rm -rf "${work}"
      return 1
    }
    local size
    for size in 16 32 64 128 256 512 1024; do
      sips -z "${size}" "${size}" "${work}/master.png" --out "${iconset}/icon_${size}x${size}.png" >/dev/null 2>&1 || true
      if [[ "${size}" -lt 1024 ]]; then
        local d=$((size * 2))
        sips -z "${d}" "${d}" "${work}/master.png" --out "${iconset}/icon_${size}x${size}@2x.png" >/dev/null 2>&1 || true
      fi
    done
    if iconutil -c icns "${iconset}" -o "${dest_icns}" >/dev/null 2>&1; then
      ok "Built crest icon: ${dest_icns}"
      rm -rf "${work}"
      return 0
    fi
  fi
  # Linux/sandbox: copy jpg next to build as fallback (electron-builder may still accept png)
  if command -v python3 >/dev/null 2>&1; then
    python3 - <<PY 2>/dev/null || true
# no Pillow required — leave jpg for builder config
open("${dest_icns}.skip","w").write("no icns tools")
PY
  fi
  # Ensure a png exists for builders that accept it
  if command -v sips >/dev/null 2>&1; then
    sips -s format png "${ICON_SRC_JPG}" --out "${APP_DIR}/build/icon.png" >/dev/null 2>&1 || true
  else
    cp "${ICON_SRC_JPG}" "${APP_DIR}/build/icon.jpg" 2>/dev/null || true
  fi
  warn "Could not build .icns here (normal on non-Mac). Will use build/icon.* if present."
  rm -rf "${work}"
  return 1
}

find_built_app() {
  local dist="${APP_DIR}/dist"
  local found=""
  if [[ -d "${dist}" ]]; then
    found="$(find "${dist}" -maxdepth 3 -type d -name 'Maxam Enterprise.app' 2>/dev/null | head -1 || true)"
  fi
  printf '%s' "${found}"
}

package_app_bundle() {
  step "5/7" "Build real Maxam Enterprise.app (unsigned, local)"
  resolve_node || fail "Node.js is not available."

  if [[ "${SKIP_PACK}" == "1" ]]; then
    warn "Skipping electron packaging (MAXAM_INSTALL_SKIP_PACK=1)."
    return 0
  fi

  mkdir -p "${APP_DIR}/build"
  make_icns_from_jpg "${APP_DIR}/build/icon.icns" || true

  local arch_flag
  arch_flag="$(eb_arch_flag)"
  info "Packaging with electron-builder (dir target, no code signing)..."
  info "Arch flag: ${arch_flag} (from uname -m => $(uname_m) / $(machine_arch))"

  (
    cd "${APP_DIR}"
    export CSC_IDENTITY_AUTO_DISCOVERY=false
    # identity null disables signing attempt
    if [[ "$(uname -s)" == "Darwin" ]]; then
      npx electron-builder --mac dir ${arch_flag} \
        -c.mac.identity=null \
        -c.mac.hardenedRuntime=false \
        ${ICON_SRC_JPG:+} \
        $( [[ -f build/icon.icns ]] && echo '-c.mac.icon=build/icon.icns' ) \
        || npx electron-builder --mac dir ${arch_flag} -c.mac.identity=null
    else
      # Closest Linux verification: package for linux dir to prove the toolchain works.
      warn "Not Darwin — running electron-builder --linux dir as the closest packaging check."
      npx electron-builder --linux dir || fail "electron-builder linux dir packaging failed."
    fi
  ) || fail "Packaging failed. Scroll up for details."

  if [[ "$(uname -s)" == "Darwin" ]]; then
    local built
    built="$(find_built_app)"
    if [[ -z "${built}" || ! -d "${built}" ]]; then
      fail "Packaging finished but Maxam Enterprise.app was not found under dist/."
    fi
    ok "Built app bundle: ${built}"
    printf '%s' "${built}" > "${WORK_DIR}/built-app-path.txt"
  else
    ok "Linux packaging step completed (not a macOS .app — expected on this OS)."
  fi
}

choose_install_dir() {
  if [[ -d "${APPS_SYSTEM_DIR}" && -w "${APPS_SYSTEM_DIR}" ]]; then
    printf '%s' "${APPS_SYSTEM_DIR}"
    return 0
  fi
  # Also try creating a test file if dir exists but -w is wrong on some FS
  if [[ -d "${APPS_SYSTEM_DIR}" ]] && touch "${APPS_SYSTEM_DIR}/.maxam-write-test" 2>/dev/null; then
    rm -f "${APPS_SYSTEM_DIR}/.maxam-write-test" 2>/dev/null || true
    printf '%s' "${APPS_SYSTEM_DIR}"
    return 0
  fi
  mkdir -p "${APPS_USER_DIR}" 2>/dev/null || true
  printf '%s' "${APPS_USER_DIR}"
}

install_to_applications() {
  step "6/7" "Install into Applications (no sudo)"

  if [[ "${SKIP_PACK}" == "1" ]]; then
    warn "Skip pack set — creating a placeholder .app for install-path testing only."
    mkdir -p "${WORK_DIR}/fake-build/Maxam Enterprise.app/Contents/MacOS"
    printf '#!/bin/bash\necho maxam-placeholder\n' > "${WORK_DIR}/fake-build/Maxam Enterprise.app/Contents/MacOS/MaxamEnterprise"
    chmod +x "${WORK_DIR}/fake-build/Maxam Enterprise.app/Contents/MacOS/MaxamEnterprise"
    printf '%s' "${WORK_DIR}/fake-build/Maxam Enterprise.app" > "${WORK_DIR}/built-app-path.txt"
  fi

  local built="" dest_dir dest
  if [[ -f "${WORK_DIR}/built-app-path.txt" ]]; then
    built="$(cat "${WORK_DIR}/built-app-path.txt")"
  else
    built="$(find_built_app)"
  fi

  if [[ "$(uname -s)" != "Darwin" && "${SKIP_PACK}" != "1" && -z "${built}" ]]; then
    warn "No macOS .app on Linux after linux packaging — testing install-dir logic with a fake bundle."
    mkdir -p "${WORK_DIR}/fake-build/Maxam Enterprise.app/Contents/MacOS"
    echo '#!/bin/bash' > "${WORK_DIR}/fake-build/Maxam Enterprise.app/Contents/MacOS/MaxamEnterprise"
    echo 'echo maxam-placeholder' >> "${WORK_DIR}/fake-build/Maxam Enterprise.app/Contents/MacOS/MaxamEnterprise"
    chmod +x "${WORK_DIR}/fake-build/Maxam Enterprise.app/Contents/MacOS/MaxamEnterprise"
    built="${WORK_DIR}/fake-build/Maxam Enterprise.app"
  fi

  if [[ -z "${built}" || ! -d "${built}" ]]; then
    fail "No built Maxam Enterprise.app to install."
  fi

  dest_dir="$(choose_install_dir)"
  dest="${dest_dir}/${APP_BUNDLE_NAME}"

  if [[ "${dest_dir}" == "${APPS_SYSTEM_DIR}" ]]; then
    ok "${APPS_SYSTEM_DIR} is writable without a password."
  else
    warn "${APPS_SYSTEM_DIR} is not writable without admin rights."
    warn "This installer will NOT use sudo / ask for an administrator password."
    warn "Falling back to: ${APPS_USER_DIR}"
    info "You can later drag Maxam Enterprise into /Applications yourself in Finder if you want."
    mkdir -p "${APPS_USER_DIR}"
    dest="${APPS_USER_DIR}/${APP_BUNDLE_NAME}"
    dest_dir="${APPS_USER_DIR}"
  fi

  info "Installing to: ${dest}"
  if [[ -d "${dest}" ]]; then
    info "Replacing previous install safely..."
    rm -rf "${dest}.old-maxam" 2>/dev/null || true
    mv "${dest}" "${dest}.old-maxam" 2>/dev/null || rm -rf "${dest}"
  fi

  if command -v ditto >/dev/null 2>&1; then
    ditto "${built}" "${dest}" || fail "Could not copy app into ${dest_dir}."
  else
    cp -R "${built}" "${dest}" || fail "Could not copy app into ${dest_dir}."
  fi

  # Remove stale backup after successful copy
  rm -rf "${dest}.old-maxam" 2>/dev/null || true

  info "Clearing quarantine only on this locally built copy (not a random internet download)."
  info "Reason: electron-builder output can inherit a quarantine flag that blocks first launch;"
  info "we remove it only for the bundle we just built and copied on this Mac."
  if command -v xattr >/dev/null 2>&1; then
    xattr -dr com.apple.quarantine "${dest}" 2>/dev/null || true
    ok "Quarantine attribute cleared on local build (if present)."
  else
    warn "xattr not available — skipped quarantine clear (expected on non-Mac)."
  fi

  INSTALLED_APP_PATH="${dest}"
  ok "Installed: ${INSTALLED_APP_PATH}"

  # Desktop alias / helper (secondary). Primary is Applications.
  if [[ -d "${DESKTOP}" ]]; then
    cat > "${DESKTOP}/Open Maxam Enterprise.command" <<EOF
#!/bin/bash
open "${INSTALLED_APP_PATH}"
EOF
    chmod +x "${DESKTOP}/Open Maxam Enterprise.command" 2>/dev/null || true
    ok "Secondary Desktop helper: ${DESKTOP}/Open Maxam Enterprise.command"
  fi
}

launch_app() {
  step "7/7" "Launch Maxam Enterprise"
  if [[ -z "${INSTALLED_APP_PATH}" ]]; then
    warn "No installed app path — skip launch."
    return 0
  fi
  if [[ "$(uname -s)" != "Darwin" ]]; then
    warn "Not macOS — cannot launch .app here. Install path verified: ${INSTALLED_APP_PATH}"
    return 0
  fi
  info "Opening ${INSTALLED_APP_PATH}"
  open "${INSTALLED_APP_PATH}" || warn "open failed — double-click the app in Applications."
  ok "Launch requested."
}

cleanup_tmp() {
  rm -rf "${WORK_DIR}/extract" "${WORK_DIR}/maxam-src.zip" 2>/dev/null || true
}

main() {
  banner
  need_macos_or_sandbox
  confirm_plan
  install_user_node_if_needed
  download_repo_zip
  npm_install_step
  package_app_bundle
  install_to_applications
  launch_app
  cleanup_tmp

  echo
  bold "===================================================="
  bold "  Done — Maxam Enterprise is ready"
  bold "===================================================="
  echo
  ok "Source:     ${APP_DIR}"
  if [[ -n "${INSTALLED_APP_PATH}" ]]; then
    ok "App:        ${INSTALLED_APP_PATH}"
  fi
  if [[ -x "${NODE_ROOT}/bin/node" ]]; then
    ok "User Node:  ${NODE_ROOT}"
  fi
  echo
  info "Next time: open Maxam Enterprise from Applications (or Launchpad)."
  echo
  trap - EXIT
  pause_end
}

# Allow sourcing helpers in verification harness
if [[ "${MAXAM_INSTALL_SOURCE_ONLY:-0}" == "1" ]]; then
  return 0 2>/dev/null || true
fi

main "$@"
