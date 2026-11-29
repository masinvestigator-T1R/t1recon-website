#!/usr/bin/env python3
"""TriSecure Assess entry point — local preventative data assessment."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running from source: python -m app.main or python app/main.py
if __name__ == "__main__" and (__package__ is None or __package__ == ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "app"  # type: ignore[misc]


def _cli_scan(modules: list[str] | None, out: str | None) -> int:
    from . import __product__, __version__
    from .integrity import IntegrityChecker
    from .scanner import ScanEngine, ScanProgress

    integrity = IntegrityChecker().verify(soft=True)
    if not integrity.ok:
        print(f"Integrity check failed: {integrity.message}", file=sys.stderr)
        return 2

    def on_progress(p: ScanProgress) -> None:
        print(f"[{p.current}/{p.total}] {p.message}", flush=True)

    result = ScanEngine(product=__product__, version=__version__).run(
        modules=modules, on_progress=on_progress
    )
    payload = result.to_json()
    if out:
        Path(out).write_text(payload + "\n", encoding="utf-8")
        print(f"Wrote report: {out}")
    else:
        print(payload)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="TriSecure Assess — preventative data assessment (defensive, local only)."
    )
    parser.add_argument("--cli", action="store_true", help="Run headless CLI scan (no GUI).")
    parser.add_argument(
        "--modules",
        nargs="*",
        default=None,
        help="Modules: system accounts network software sharing browser backup",
    )
    parser.add_argument("--out", help="Write JSON report to this path (CLI mode).")
    parser.add_argument("--version", action="store_true", help="Print version and exit.")
    args = parser.parse_args(argv)

    if args.version:
        from . import __product__, __version__

        print(f"{__product__} {__version__}")
        return 0

    if args.cli:
        return _cli_scan(args.modules, args.out)

    from .ui.main_window import run_app

    run_app()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
