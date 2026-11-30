"""
Sweep credit ledger for TriSecure.

One $29.99 payment → one unused sweep credit (access key).
Running a sweep consumes one credit and writes a permanent report
(reports are never deleted by this store; no expiry, no resubscription).
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional


def _config_root() -> Path:
    override = os.environ.get("TRISECURE_DATA_DIR")
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "trisecure"


@dataclass
class SweepCredit:
    license_id: str
    label: str = ""
    granted_at: int = 0
    source: str = "activate"  # activate | fulfillment


class SweepCreditStore:
    """Persists unused/used sweep credits and report index under ~/.config/trisecure/."""

    def __init__(self, root: Optional[Path] = None) -> None:
        self.root = root or _config_root()
        self.path = self.root / "sweep_credits.json"
        self.reports_dir = self.root / "reports"
        self.root.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {
                "unused": [],
                "used": [],
                "reports": [],
                "redeemed_license_ids": [],
            }
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {
                "unused": [],
                "used": [],
                "reports": [],
                "redeemed_license_ids": [],
            }

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    @property
    def unused_count(self) -> int:
        return len(self._data.get("unused") or [])

    def grant_from_license(
        self,
        license_id: str,
        label: str = "",
        sweeps: int = 1,
        source: str = "activate",
    ) -> int:
        """Idempotent: each license_id grants sweeps only once."""
        redeemed = set(self._data.get("redeemed_license_ids") or [])
        if not license_id or license_id in redeemed:
            return 0
        now = int(time.time())
        added = 0
        for _ in range(max(1, int(sweeps))):
            credit = SweepCredit(
                license_id=license_id,
                label=label,
                granted_at=now,
                source=source,
            )
            self._data.setdefault("unused", []).append(asdict(credit))
            added += 1
        redeemed.add(license_id)
        self._data["redeemed_license_ids"] = sorted(redeemed)
        self._save()
        return added

    def consume_for_sweep(self, report_path: str, summary: Optional[dict] = None) -> Optional[dict]:
        """Consume one unused credit; record permanent report. Returns used credit or None."""
        unused: List[dict] = list(self._data.get("unused") or [])
        if not unused:
            return None
        credit = unused.pop(0)
        used = {
            **credit,
            "used_at": int(time.time()),
            "report_path": report_path,
            "summary": summary or {},
        }
        self._data["unused"] = unused
        self._data.setdefault("used", []).append(used)
        self._data.setdefault("reports", []).append(
            {
                "path": report_path,
                "license_id": credit.get("license_id", ""),
                "saved_at": used["used_at"],
                "kept_forever": True,
            }
        )
        self._save()
        return used

    def list_reports(self) -> List[dict]:
        return list(self._data.get("reports") or [])

    def save_report_json(self, payload: dict, license_id: str = "") -> Path:
        """Write a permanent JSON report under reports/ (never auto-deleted)."""
        ts = time.strftime("%Y%m%d-%H%M%S")
        safe = (license_id or "sweep")[:24].replace("/", "_")
        path = self.reports_dir / f"sweep-{ts}-{safe}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return path
