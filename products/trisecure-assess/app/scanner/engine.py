"""
Local preventative security scan engine.

Defensive only: inventories configuration posture on the customer's own machine
and emits risk categories + recommended hardening actions.

Never collects passwords, private keys, message contents, or file payloads.
Findings are anonymized category labels suitable for a local report.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, List, Optional


ProgressCallback = Callable[["ScanProgress"], None]


@dataclass
class Finding:
    category: str
    severity: str  # critical | high | medium | low | info
    title: str
    detail: str
    recommendation: str
    action_id: str


@dataclass
class ScanProgress:
    phase: str
    current: int
    total: int
    message: str


@dataclass
class ScanResult:
    product: str
    version: str
    scanned_at: str
    platform: str
    hostname_hash: str  # salted hash only — never raw hostname in exported report by default
    findings: List[Finding] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "product": self.product,
            "version": self.version,
            "scanned_at": self.scanned_at,
            "platform": self.platform,
            "hostname_fingerprint": self.hostname_hash,
            "summary": self.summary,
            "findings": [asdict(f) for f in self.findings],
            "privacy_note": (
                "This report contains risk categories and recommended actions only. "
                "No passwords, personal files, or secret material were collected."
            ),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


class ScanEngine:
    """Runs a local preventative posture sweep on modules the user selects."""

    PHASES = (
        ("system", "System & OS posture"),
        ("accounts", "Account & authentication hygiene"),
        ("network", "Network exposure basics"),
        ("software", "Software & update posture"),
        ("sharing", "Sharing & remote-access posture"),
        ("browser", "Browser & phishing readiness"),
        ("backup", "Backup & recovery readiness"),
    )

    def __init__(self, product: str = "TriSecure Assess", version: str = "1.0.0") -> None:
        self.product = product
        self.version = version

    def run(
        self,
        modules: Optional[Iterable[str]] = None,
        on_progress: Optional[ProgressCallback] = None,
    ) -> ScanResult:
        selected = set(modules) if modules else {p[0] for p in self.PHASES}
        phases = [p for p in self.PHASES if p[0] in selected]
        findings: List[Finding] = []
        total = max(len(phases), 1)

        for idx, (key, label) in enumerate(phases, start=1):
            if on_progress:
                on_progress(ScanProgress(phase=key, current=idx, total=total, message=label))
            findings.extend(self._run_phase(key))

        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        for f in findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1

        import hashlib

        try:
            user_token = os.getlogin()
        except OSError:
            user_token = os.environ.get("USER") or os.environ.get("USERNAME") or "user"

        host_fp = hashlib.sha256(
            f"trisecure-assess::{platform.node()}::{user_token}".encode()
        ).hexdigest()[:16]

        return ScanResult(
            product=self.product,
            version=self.version,
            scanned_at=datetime.now(timezone.utc).isoformat(),
            platform=f"{platform.system()} {platform.release()} ({platform.machine()})",
            hostname_hash=host_fp,
            findings=findings,
            summary={
                "modules_scanned": [p[0] for p in phases],
                "finding_counts": counts,
                "total_findings": len(findings),
                "recommended_priority": self._priority_actions(findings),
            },
        )

    def _priority_actions(self, findings: List[Finding]) -> List[str]:
        order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
        ranked = sorted(findings, key=lambda f: order.get(f.severity, 9))
        seen = set()
        out: List[str] = []
        for f in ranked:
            if f.action_id in seen:
                continue
            seen.add(f.action_id)
            out.append(f.recommendation)
            if len(out) >= 8:
                break
        return out

    def _run_phase(self, key: str) -> List[Finding]:
        dispatch = {
            "system": self._check_system,
            "accounts": self._check_accounts,
            "network": self._check_network,
            "software": self._check_software,
            "sharing": self._check_sharing,
            "browser": self._check_browser,
            "backup": self._check_backup,
        }
        fn = dispatch.get(key)
        return fn() if fn else []

    # --- Defensive check implementations (local posture only) ---

    def _check_system(self) -> List[Finding]:
        findings: List[Finding] = []
        system = platform.system()
        release = platform.release()

        findings.append(
            Finding(
                category="misconfiguration",
                severity="info",
                title="Operating system inventory",
                detail=f"Detected {system} {release}. Keep the OS on a currently supported release.",
                recommendation="Confirm this device is on a vendor-supported OS version and enable automatic security updates.",
                action_id="os-supported-updates",
            )
        )

        if system == "Linux":
            # Check if unattended upgrades / apt auto security updates appear configured
            auto = Path("/etc/apt/apt.conf.d")
            has_auto = False
            if auto.exists():
                for p in auto.glob("*"):
                    try:
                        text = p.read_text(errors="ignore")
                    except OSError:
                        continue
                    if "Unattended-Upgrade" in text or "Periodic" in text:
                        has_auto = True
                        break
            if not has_auto:
                findings.append(
                    Finding(
                        category="misconfiguration",
                        severity="high",
                        title="Automatic security updates not clearly enabled",
                        detail="No common unattended-upgrade configuration was detected under /etc/apt/apt.conf.d.",
                        recommendation="Enable unattended security updates (or your distro equivalent) so critical patches install promptly.",
                        action_id="enable-auto-updates",
                    )
                )
            else:
                findings.append(
                    Finding(
                        category="misconfiguration",
                        severity="info",
                        title="Automatic update configuration present",
                        detail="An unattended/periodic apt configuration was detected.",
                        recommendation="Periodically review update logs to confirm security patches are applying successfully.",
                        action_id="review-update-logs",
                    )
                )

            # Firewall presence (ufw / firewalld) — status only, no probing of others
            if shutil.which("ufw"):
                status = self._safe_cmd(["ufw", "status"], timeout=5)
                if status and "inactive" in status.lower():
                    findings.append(
                        Finding(
                            category="misconfiguration",
                            severity="high",
                            title="Host firewall appears inactive",
                            detail="ufw reported inactive. An inactive host firewall increases exposure if a service is misconfigured.",
                            recommendation="Enable and configure a host firewall (ufw or firewalld) with a default-deny inbound policy for unused ports.",
                            action_id="enable-host-firewall",
                        )
                    )
                elif status and "active" in status.lower():
                    findings.append(
                        Finding(
                            category="misconfiguration",
                            severity="info",
                            title="Host firewall is active",
                            detail="ufw reported an active firewall.",
                            recommendation="Review firewall allow rules quarterly and remove unused exceptions.",
                            action_id="review-firewall-rules",
                        )
                    )
            elif shutil.which("firewall-cmd"):
                status = self._safe_cmd(["firewall-cmd", "--state"], timeout=5)
                if status and "running" not in status.lower():
                    findings.append(
                        Finding(
                            category="misconfiguration",
                            severity="high",
                            title="Host firewall not running",
                            detail="firewalld did not report a running state.",
                            recommendation="Start and enable firewalld with a restrictive default zone appropriate for this device.",
                            action_id="enable-host-firewall",
                        )
                    )

        elif system == "Windows":
            findings.append(
                Finding(
                    category="misconfiguration",
                    severity="medium",
                    title="Confirm Windows Security baselines",
                    detail="On Windows, verify Defender real-time protection, SmartScreen, and automatic updates are enabled.",
                    recommendation="Open Windows Security and confirm Virus & threat protection, Firewall, and Windows Update are all On.",
                    action_id="windows-security-baseline",
                )
            )
        elif system == "Darwin":
            findings.append(
                Finding(
                    category="misconfiguration",
                    severity="medium",
                    title="Confirm macOS security baselines",
                    detail="On macOS, verify FileVault, Firewall, and automatic security updates are enabled.",
                    recommendation="Enable FileVault disk encryption, turn on the firewall in System Settings → Network, and allow automatic security responses.",
                    action_id="macos-security-baseline",
                )
            )

        # World-writable home check is too invasive; instead check umask guidance
        findings.append(
            Finding(
                category="misconfiguration",
                severity="low",
                title="Default file permissions hygiene",
                detail="Overly permissive umask or shared folders can expose local documents.",
                recommendation="Use a restrictive umask (e.g. 027/077) and avoid storing work documents in world-readable shared directories.",
                action_id="permission-hygiene",
            )
        )
        return findings

    def _check_accounts(self) -> List[Finding]:
        findings: List[Finding] = []
        findings.append(
            Finding(
                category="weak_mfa",
                severity="high",
                title="Multi-factor authentication coverage",
                detail="Account takeovers commonly succeed when passwords alone protect email, cloud, and banking logins.",
                recommendation="Enable MFA (preferably authenticator app or hardware key, not SMS alone) on email, password manager, cloud storage, banking, and work SSO.",
                action_id="enable-mfa-everywhere",
            )
        )
        findings.append(
            Finding(
                category="credential_stuffing",
                severity="high",
                title="Password reuse & credential stuffing exposure",
                detail="Reused passwords let breaches on one site unlock unrelated accounts.",
                recommendation="Use a reputable password manager, unique passwords per site, and check known-breach email alerts (e.g. haveibeenpwned) without pasting passwords into untrusted tools.",
                action_id="unique-passwords-manager",
            )
        )
        findings.append(
            Finding(
                category="weak_mfa",
                severity="medium",
                title="Recovery codes and account recovery",
                detail="Missing offline MFA recovery codes can lock you out or push you toward weaker recovery paths.",
                recommendation="Print or securely store MFA recovery codes offline; prefer hardware keys for highest-value accounts.",
                action_id="store-mfa-recovery",
            )
        )

        # Local: detect if running as root/admin — posture signal only
        try:
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                findings.append(
                    Finding(
                        category="misconfiguration",
                        severity="medium",
                        title="Session running with elevated privileges",
                        detail="This scan is running as root/administrator. Daily work as admin increases blast radius of malware.",
                        recommendation="Use a standard user account for daily work; elevate only when needed via sudo/UAC.",
                        action_id="least-privilege-daily",
                    )
                )
        except AttributeError:
            pass

        return findings

    def _check_network(self) -> List[Finding]:
        findings: List[Finding] = []
        findings.append(
            Finding(
                category="misconfiguration",
                severity="medium",
                title="Listening services awareness",
                detail="Unexpected services bound to all interfaces increase remote attack surface.",
                recommendation="Inventory listening ports with your OS tools (ss/netstat) and disable unused remote services. Prefer binding admin tools to localhost when possible.",
                action_id="inventory-listening-ports",
            )
        )

        # Non-invasive: check if common risky cleartext ports appear locally bound (localhost inventory)
        try:
            import psutil  # optional
        except ImportError:
            psutil = None  # type: ignore

        risky_cleartext = {21: "FTP", 23: "Telnet", 110: "POP3", 143: "IMAP"}
        if psutil:
            try:
                for conn in psutil.net_connections(kind="inet"):
                    if conn.status != "LISTEN":
                        continue
                    port = conn.laddr.port if conn.laddr else None
                    if port in risky_cleartext:
                        findings.append(
                            Finding(
                                category="misconfiguration",
                                severity="high",
                                title=f"Cleartext service listening: {risky_cleartext[port]}",
                                detail=f"Port {port} appears in LISTEN state. Cleartext protocols expose credentials in transit.",
                                recommendation=f"Disable {risky_cleartext[port]} or replace it with a TLS-protected alternative; restrict access if it must remain.",
                                action_id=f"disable-cleartext-{port}",
                            )
                        )
            except (PermissionError, OSError):
                findings.append(
                    Finding(
                        category="misconfiguration",
                        severity="info",
                        title="Could not enumerate listening ports",
                        detail="Insufficient permission to list all connections; skipped detailed port inventory.",
                        recommendation="Re-run as a privileged user only if you need a full local port inventory, or use your OS network tools manually.",
                        action_id="manual-port-inventory",
                    )
                )
        else:
            # Fallback without psutil: attempt ss -lnt if available
            out = self._safe_cmd(["ss", "-lnt"], timeout=5)
            if out:
                for port, name in risky_cleartext.items():
                    if f":{port} " in out or f":{port}\n" in out:
                        findings.append(
                            Finding(
                                category="misconfiguration",
                                severity="high",
                                title=f"Cleartext service may be listening: {name}",
                                detail=f"ss output suggests port {port} is in a listen state.",
                                recommendation=f"Confirm and disable {name} or migrate to encrypted alternatives.",
                                action_id=f"disable-cleartext-{port}",
                            )
                        )

        findings.append(
            Finding(
                category="phishing",
                severity="medium",
                title="Untrusted networks & DNS hygiene",
                detail="Public Wi-Fi and rogue DNS increase interception and phishing risk.",
                recommendation="Prefer trusted networks or a reputable VPN on public Wi-Fi; use encrypted DNS (DoH/DoT) where available; avoid entering credentials on captive portals that look abnormal.",
                action_id="network-dns-hygiene",
            )
        )
        return findings

    def _check_software(self) -> List[Finding]:
        findings: List[Finding] = []
        findings.append(
            Finding(
                category="misconfiguration",
                severity="high",
                title="Patch cadence for browsers and office apps",
                detail="Browsers and document readers are frequent malware delivery paths.",
                recommendation="Enable automatic updates for your browser, office suite, and PDF reader; remove unused browser extensions.",
                action_id="patch-browsers-office",
            )
        )

        # Python runtime note when running from source (info)
        findings.append(
            Finding(
                category="misconfiguration",
                severity="info",
                title="Application runtimes present",
                detail=f"Python {platform.python_version()} is available on this system.",
                recommendation="Keep language runtimes and package managers updated; avoid installing software from untrusted scripts.",
                action_id="runtime-update-hygiene",
            )
        )

        # Detect snap/flatpak as positive packaging signals (optional)
        if shutil.which("snap") or shutil.which("flatpak"):
            findings.append(
                Finding(
                    category="misconfiguration",
                    severity="info",
                    title="Sandboxed package managers detected",
                    detail="snap and/or flatpak appear available, which can reduce privilege of third-party apps.",
                    recommendation="Prefer sandboxed app stores for untrusted desktop software when practical.",
                    action_id="prefer-sandboxed-apps",
                )
            )

        findings.append(
            Finding(
                category="social_engineering",
                severity="medium",
                title="Software install trust boundary",
                detail="Malware often arrives as 'invoice', 'update', or 'shared document' installers.",
                recommendation="Install software only from vendor sites or trusted stores; verify publisher signatures before elevating privileges.",
                action_id="verify-software-publishers",
            )
        )
        return findings

    def _check_sharing(self) -> List[Finding]:
        findings: List[Finding] = []
        findings.append(
            Finding(
                category="unsafe_sharing",
                severity="high",
                title="Cloud share and link exposure",
                detail="'Anyone with the link' shares of sensitive folders are a common data leak path.",
                recommendation="Audit cloud drive shares (Google Drive, OneDrive, Dropbox); revoke public links; use expiry and least-privilege access.",
                action_id="audit-cloud-shares",
            )
        )
        findings.append(
            Finding(
                category="unsafe_sharing",
                severity="medium",
                title="Remote desktop / screen sharing posture",
                detail="Exposed RDP/VNC or always-on screen sharing expands remote takeover risk.",
                recommendation="Disable unused remote desktop; require VPN + MFA for any remote admin access; lock screens when stepping away.",
                action_id="harden-remote-access",
            )
        )

        home = Path.home()
        # Detect presence of common public/shared folders — names only, no file listing of contents
        public_candidates = [
            home / "Public",
            home / "public",
            Path("/Users/Shared") if platform.system() == "Darwin" else None,
        ]
        for p in public_candidates:
            if p and p.exists() and p.is_dir():
                findings.append(
                    Finding(
                        category="unsafe_sharing",
                        severity="low",
                        title="Public/shared folder present",
                        detail=f"A shared folder exists at {p.name}/ (path truncated for privacy).",
                        recommendation="Do not place confidential documents in Public/Shared folders; review sharing permissions.",
                        action_id="review-public-folders",
                    )
                )
                break

        return findings

    def _check_browser(self) -> List[Finding]:
        findings: List[Finding] = []
        findings.append(
            Finding(
                category="phishing",
                severity="critical",
                title="Phishing awareness baseline",
                detail="Credential theft via lookalike emails and fake login pages remains the top consumer compromise path.",
                recommendation="Treat unexpected login links with caution; navigate to sites via bookmarks; verify sender domains; never share one-time codes.",
                action_id="phishing-awareness",
            )
        )
        findings.append(
            Finding(
                category="phishing",
                severity="high",
                title="Email and messaging verification habits",
                detail="Business Email Compromise and gift-card/scam requests often bypass technical controls.",
                recommendation="Verify payment and credential requests out-of-band (known phone number); enable advanced phishing protection in your email provider.",
                action_id="out-of-band-verify",
            )
        )
        findings.append(
            Finding(
                category="credential_stuffing",
                severity="medium",
                title="Browser password storage",
                detail="Browser-saved passwords without a primary password / OS unlock are weaker than a dedicated manager.",
                recommendation="Prefer a dedicated password manager with MFA; enable browser/profile lock; turn on breach alerts.",
                action_id="password-manager-preferred",
            )
        )
        return findings

    def _check_backup(self) -> List[Finding]:
        findings: List[Finding] = []
        findings.append(
            Finding(
                category="ransomware_resilience",
                severity="high",
                title="Backup and recovery readiness",
                detail="Without tested offline/immutable backups, ransomware or device loss can be catastrophic.",
                recommendation="Maintain 3-2-1 style backups (3 copies, 2 media, 1 offline/offsite); test a restore quarterly.",
                action_id="tested-backups",
            )
        )
        findings.append(
            Finding(
                category="ransomware_resilience",
                severity="medium",
                title="Device encryption at rest",
                detail="Lost or stolen devices without full-disk encryption expose personal and work data.",
                recommendation="Enable BitLocker (Windows), FileVault (macOS), or LUKS/encrypted home (Linux) with a strong unlock secret.",
                action_id="enable-disk-encryption",
            )
        )
        return findings

    @staticmethod
    def _safe_cmd(cmd: List[str], timeout: int = 5) -> Optional[str]:
        try:
            completed = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return (completed.stdout or "") + (completed.stderr or "")
        except (OSError, subprocess.TimeoutExpired):
            return None
