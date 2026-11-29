#!/usr/bin/env python3
"""Issue a signed TriSecure one-sweep access key (exp=0 — report kept forever)."""

from __future__ import annotations

import argparse
import sys
import time
import uuid
from pathlib import Path

from cryptography.hazmat.primitives.serialization import load_pem_private_key

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.licensing.license_core import PRODUCT_ID, sign_license  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Sign a TriSecure one-sweep access key")
    parser.add_argument("--private-key", required=True)
    parser.add_argument("--label", default="Customer")
    parser.add_argument("--sweeps", type=int, default=1, help="Sweep credits (default 1)")
    parser.add_argument("--seats", type=int, default=1)
    parser.add_argument("--lid", default="")
    parser.add_argument("--out")
    args = parser.parse_args()
    private = load_pem_private_key(Path(args.private_key).read_bytes(), password=None)
    now = int(time.time())
    claims = {
        "product": PRODUCT_ID,
        "lid": args.lid or str(uuid.uuid4()),
        "label": args.label,
        "iat": now,
        "exp": 0,  # perpetual — unlocked report kept forever; extra sweeps need new payment
        "seats": args.seats,
        "sweeps": args.sweeps,
        "purchase_model": "one_time_sweep_key",
    }
    token = sign_license(private, claims)
    if args.out:
        Path(args.out).write_text(token + "\n", encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
