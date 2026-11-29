#!/usr/bin/env python3
"""Write integrity.manifest.json for bundled resources."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.integrity.verify import write_manifest  # noqa: E402


def main() -> int:
    resources = ROOT / "app" / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    path = write_manifest(resources)
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
