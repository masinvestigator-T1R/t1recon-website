"""
Run one preventative sweep after consuming a paid credit.

Uses the finished TriSecure Assess ScanEngine (sibling package) when available.
Reports are written permanently under the TriSecure credit store.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable, List, Optional

from .. import __product__, __version__
from ..billing.credits import SweepCreditStore


class SweepGateError(Exception):
    """Raised when a sweep cannot run (no credit / engine missing)."""


def _load_scan_engine():
    """Import ScanEngine from TriSecure Assess source tree (sibling product)."""
    assess_root = Path(__file__).resolve().parents[3] / "trisecure-assess"
    if assess_root.is_dir() and str(assess_root) not in sys.path:
        sys.path.insert(0, str(assess_root))
    try:
        from app.scanner import ScanEngine, ScanProgress  # type: ignore
    except ImportError as err:
        raise SweepGateError(
            "TriSecure Assess scanner not found beside this install. "
            "Ensure products/trisecure-assess is available."
        ) from err
    return ScanEngine, ScanProgress


def run_paid_sweep(
    modules: Optional[List[str]] = None,
    on_progress: Optional[Callable] = None,
    store: Optional[SweepCreditStore] = None,
) -> dict:
    """
    Require one unused $29.99 sweep credit, run the assessment, keep report forever.
    Returns { report_path, result, credit }.
    """
    credits = store or SweepCreditStore()
    if credits.unused_count < 1:
        raise SweepGateError(
            "No sweep credit available. Buy TriSecure ($29.99) for one sweep — "
            "same Stripe price as the website. Reports from past sweeps are kept forever."
        )

    ScanEngine, _ScanProgress = _load_scan_engine()
    engine = ScanEngine(product=__product__, version=__version__)
    result = engine.run(modules=modules, on_progress=on_progress)
    payload = result.to_dict()
    payload["purchase_model"] = "one_time_sweep_key"
    payload["price"] = "$29.99"
    payload["report_kept_forever"] = True

    # Reserve credit only after a successful run object exists
    # Write report first, then consume (if consume fails, report still on disk)
    report_path = credits.save_report_json(payload, license_id="pending")
    used = credits.consume_for_sweep(
        str(report_path),
        summary=payload.get("summary") or {},
    )
    if used is None:
        # Race: credit disappeared — do not expose unpaid results as "unlocked"
        try:
            report_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise SweepGateError(
            "Sweep credit was unavailable when finalizing. Buy TriSecure ($29.99) for one sweep."
        )

    # Re-save with license_id in filename index already recorded; keep payload enriched
    payload["sweep_license_id"] = used.get("license_id", "")
    report_path.write_text(
        __import__("json").dumps(payload, indent=2) + "\n", encoding="utf-8"
    )

    return {
        "report_path": str(report_path),
        "result": payload,
        "credit": used,
    }
