#!/usr/bin/env python3
"""TriSecure entry — installable GUI + CLI preventative security scanner."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__" and (__package__ is None or __package__ == ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "app"  # type: ignore[misc]


def _cli_scan(modules: list[str] | None, out: str | None, paid: bool) -> int:
    from . import __product__, __version__
    from .scanner import ScanEngine, ScanProgress

    def on_progress(p: ScanProgress) -> None:
        print(f"[{p.current}/{p.total}] {p.message}", flush=True)

    if paid:
        from .sweep import SweepGateError, run_paid_sweep

        try:
            outcome = run_paid_sweep(modules=modules, on_progress=on_progress)
        except SweepGateError as err:
            print(str(err), file=sys.stderr)
            return 3
        payload = json.dumps(outcome["result"], indent=2)
        print(f"Report kept forever: {outcome['report_path']}", flush=True)
        if out:
            Path(out).write_text(payload + "\n", encoding="utf-8")
            print(f"Also wrote: {out}")
        else:
            print(payload)
        return 0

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
        description=(
            "TriSecure — installable preventative security scanner. "
            "Runs a local scan and shows findings (susceptibility to hacking/scams). "
            "Not a script pack."
        )
    )
    parser.add_argument("--cli", action="store_true", help="Run headless CLI scan (no GUI).")
    parser.add_argument(
        "--modules",
        nargs="*",
        default=None,
        help="Modules: system accounts network software sharing browser backup",
    )
    parser.add_argument("--out", help="Write JSON report to this path (CLI mode).")
    parser.add_argument(
        "--paid",
        action="store_true",
        help="Consume one paid scan credit and keep the report forever.",
    )
    parser.add_argument("--version", action="store_true")
    args = parser.parse_args(argv)

    if args.version:
        from . import __product__, __version__

        print(f"{__product__} {__version__}")
        return 0

    if args.cli or args.out or args.paid:
        return _cli_scan(args.modules, args.out, args.paid)

    from .ui.main_window import run_app

    run_app()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
