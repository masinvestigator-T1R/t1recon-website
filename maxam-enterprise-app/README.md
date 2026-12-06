# Maxam Enterprise

Defensive security command center for **Maxam Scott** (macOS / iMac).  
Part of **OPERATION AIR TIGHT**.

**Primary protections:** Anti-Malware + Anti-Spyware (first screens, launch quick scan, scheduled scans, real-time monitors).  
**Companion:** **Maxam Sentinel** — bundled background service, auto-installed on first launch as a `launchd` LaunchAgent (`KeepAlive` + `RunAtLoad`). Survives app quit/crashes.  
**Also includes:** Anti-Phishing, Anti-Hack, 360 Gate perimeter, content protection, asset registry, Transparency Center.

## Hard constraints

- Read-only monitoring by default  
- Never stores, requests, or changes passwords  
- Quarantine = move to vault **only after confirmation**, always reversible, **never delete**  
- Nothing that can lock you out of an account or device  
- No telemetry; Transparency Center logs every action  
- Network checks are offline-tolerant — you see **“Offline, using cached data”**, never raw connection errors  
- Core malware/spyware protection works fully offline (heuristics, persistence, TCC, codesign, bundled EICAR self-test)

## Easiest install on your iMac (no Terminal skills needed)

**Download URL (one file):**  
https://raw.githubusercontent.com/masinvestigator-T1R/t1recon-website/cursor/maxam-enterprise-app-a523/maxam-enterprise-app/install-mac.command

This installer **never** asks for an administrator password, **never** uses Homebrew or sudo, **never** changes passwords or macOS security settings. Everything it installs stays under your home folder plus Applications.

### Double-click steps (recommended — zero typing)

1. Open the download URL above in Safari (or GitHub → `maxam-enterprise-app` → `install-mac.command` → **Raw** → save).
2. Save the file to your **Desktop** as `install-mac.command`.
3. **Right-click** the file → **Open** (Gatekeeper may ask once — choose Open). Do not rely on a normal double-click the first time.
4. A Terminal window shows each step. Press **Enter** once to confirm before any download.
5. When finished you get:
   - Source under `~/Desktop/t1recon-website/maxam-enterprise-app`
   - A real **Maxam Enterprise.app** in **/Applications** (or `~/Applications` if `/Applications` is not writable without admin — the script will say so)
   - Optional secondary Desktop helper: `Open Maxam Enterprise.command`
6. Next time: open **Maxam Enterprise** from Applications / Launchpad.

If the browser stripped the executable bit and the file will not open, run this **one safe line** in Terminal (no special characters):

```bash
bash ~/Desktop/install-mac.command
```

### What the installer does (no admin)

1. Reuses Node 18+ if present; otherwise downloads the official nodejs.org macOS tarball (arm64/x64 from `uname -m`), verifies SHASUMS256, unpacks to `~/.maxam/node`.
2. Downloads the branch as a **zip** from GitHub codeload (no git required).
3. Runs `npm install`, then packages an unsigned `.app` with electron-builder (crest icon when macOS tools allow).
4. Copies the `.app` into `/Applications` if writable; otherwise falls back to `~/Applications` (never sudo).
5. Clears the quarantine flag **only** on that locally built copy, with an on-screen explanation.

### If macOS says the file can’t be opened

- Right-click the `.command` or `.app` → **Open** → confirm.
- Or: System Settings → Privacy & Security → **Open Anyway**.
- The installer does not change those settings for you.

---

## Quick start (already have Node + the repo)

```bash
cd maxam-enterprise-app
npm install
npm start
```

Mock / demo mode (no OAuth, rich sample findings):

```bash
npm run dev
# or
MAXAM_MOCK=1 npm start
```

Headless (no UI):

```bash
npm run headless:mock          # quick malware+spyware scan
node src/cli.js --mock --full  # full check + 360 Gate
node src/cli.js --mock --selftest
```

Tests:

```bash
npm test
```

Installer scripts (same folder): `install-mac.command` (double-click) and `install-mac.sh` (one-liner).

## Build a macOS .dmg

```bash
npm run dist
```

`electron-builder` packs the app with the Maxam Enterprise brand icon (`build/icon.*` / `src/assets`).  
Sentinel is **inside** the app bundle and is installed automatically on first launch — no separate setup.

### Optional ClamAV (recommended)

```bash
brew install clamav
# edit freshclam.conf as needed, then:
freshclam
```

Without ClamAV, Maxam still runs local heuristics, Gatekeeper/codesign, persistence, ransomware mass-change detection, and hash reputation when online.

Optional env (never commit secrets):

- `VIRUSTOTAL_API_KEY` — hash lookups only (never file contents)  
- `HIBP_API_KEY` — breach checks for configured addresses  
- `MAXAM_ENTERPRISE_DATA` — override local data directory  
- `MAXAM_MOCK=1` — force mock connectors / demo findings

## What you get

| Area | Behavior |
|------|----------|
| **Anti-Malware** | ClamAV if present, SHA-256 reputation (MalwareBazaar / optional VT), Gatekeeper/XProtect/notarization/quarantine xattrs, unsigned apps, persistence (LaunchAgents/Daemons, cron, profiles), processes/ports, ransomware-like mass change, download + LaunchAgent watchers |
| **Anti-Spyware** | TCC grants (Accessibility, Screen Recording, Input Monitoring, Camera, Mic, FDA), keylogger/stalkerware indicators, hidden agents, MDM/profiles, VNC/SSH/remote tools, camera/mic in-use, outbound review, browser extensions, iPhone checklist + MVT guidance |
| **Blueprint IDs** | `CHK-MAC-*` / related IDs from OPERATION AIR TIGHT blueprint kept in findings + Transparency log |
| **Maxam Sentinel** | Heartbeats, auto-restart intent, overdue-scan alerts, continuous self-tests (EICAR, spyware fixture, phishing fixture, connectivity loss/recovery, backup restore test), Protection Health JSON |
| **360 Gate** | Every entry point as a gate: websites, domains, email, social, Drive, network/ports, iMac, iPhone, GitHub/cloud, USB, Downloads — `guarded` / `open` / `breached` / `gap` |
| **Content protection** | Hash baselines, ransomware burst + snapshot, Time Machine status, optional app-managed encrypted backups with Sentinel restore tests, brand typosquat watch |
| **Anti-Phishing** | URL / `.eml` analysis, lookalikes, redirect/reputation (cached offline), brand impersonation watch |
| **Anti-Hack** | Listeners, firewall, connector mocks (forwarding/OAuth/public shares), optional HIBP |
| **Transparency Center** | Live feed, tamper-evident audit chain, permissions page, data-flow page (hashes only leave the Mac for listed lookups), schedules, explain-this-alert, one-click export |
| **Quarantine** | User-confirmed move to vault; one-click restore |

## First launch

1. Splash / brand avatar loads  
2. **Maxam Sentinel** LaunchAgent is installed and started automatically  
3. **Quick Scan** (malware + spyware) runs  
4. Open **Malware & Spyware**, **Protection Health**, **360 Gate**, and **Transparency**

## Uninstall Sentinel (optional)

```bash
node src/sentinel/sentinel.js --uninstall
```

Or remove `~/Library/LaunchAgents/com.maxam.enterprise.sentinel.plist` and unload via `launchctl`.

## Brand

- In-app avatar / splash / tray: `src/assets/brand-mark.svg`  
- 1024px source art: `src/assets/maxam-enterprise-icon-1024.jpg` (also under `/opt/cursor/artifacts/assets/`)  
- electron-builder uses `build/` icons for the `.app` / `.dmg`

## Safety reminder

Maxam Enterprise is **defensive**. It will not rotate credentials, revoke your only session, enable Lockdown/FileVault/MDM, or delete LaunchAgents for you. Gaps are shown so **you** can act carefully.
