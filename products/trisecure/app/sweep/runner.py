"""
Run one preventative scan after consuming a paid credit.

Uses the bundled TriSecure ScanEngine. Reports are written permanently
under the TriSecure credit store (~/.config/trisecure/reports/).
"""

from __future__ import annotations

import json
from typing import Callable, List, Optional

from .. import __product__, __version__
from ..billing.credits import SweepCreditStore
from ..scanner import ScanEngine


class SweepGateError(Exception):
    """Raised when a scan cannot run (no credit)."""


def run_paid_sweep(
    modules: Optional[List[str]] = None,
    on_progress: Optional[Callable] = None,
    store: Optional[SweepCreditStore] = None,
) -> dict:
    """
    Require one unused $29.99 scan credit, run the assessment, keep report forever.
    Returns { report_path, result, credit }.
    """
    credits = store or SweepCreditStore()
    if credits.unused_count < 1:
        raise SweepGateError(
            "No scan credit available. Buy TriSecure ($29.99) for one scan — "
            "reports from past scans are kept forever."
        )

    engine = ScanEngine(product=__product__, version=__version__)
    result = engine.run(modules=modules, on_progress=on_progress)
    payload = result.to_dict()
    payload["purchase_model"] = "one_time_scan"
    payload["price"] = "$29.99"
    payload["report_kept_forever"] = True

    report_path = credits.save_report_json(payload, license_id="pending")
    used = credits.consume_for_sweep(
        str(report_path),
        summary=payload.get("summary") or {},
    )
    if used is None:
        try:
            report_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise SweepGateError(
            "Scan credit was unavailable when finalizing. Buy TriSecure ($29.99) for one scan."
        )

    payload["sweep_license_id"] = used.get("license_id", "")
    report_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    return {
        "report_path": str(report_path),
        "result": payload,
        "credit": used,
    }
