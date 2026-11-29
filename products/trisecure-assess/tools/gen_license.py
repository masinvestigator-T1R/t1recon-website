#!/usr/bin/env python3
"""Issue a signed TriSecure Assess license token (ops / demo). No pricing embedded."""

from __future__ import annotations

import argparse
import sys
import time
import uuid
from pathlib import Path

from cryptography.hazmat.primitives.serialization import load_pem_private_key

# Allow import from app package
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.licensing.license_core import PRODUCT_ID, sign_license  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Sign a TriSecure Assess license token")
    parser.add_argument("--private-key", required=True, help="Path to PEM private key")
    parser.add_argument("--label", default="Customer", help="Customer label (non-secret)")
    parser.add_argument("--days", type=int, default=365, help="Validity period in days")
    parser.add_argument("--seats", type=int, default=1)
    parser.add_argument("--lid", default="", help="License id (default: random)")
    parser.add_argument("--out", help="Write token to file")
    args = parser.parse_args()

    pem = Path(args.private_key).read_bytes()
    private = load_pem_private_key(pem, password=None)
    now = int(time.time())
    claims = {
        "product": PRODUCT_ID,
        "lid": args.lid or str(uuid.uuid4()),
        "label": args.label,
        "iat": now,
        "exp": now + args.days * 86400,
        "seats": args.seats,
    }
    token = sign_license(private, claims)  # type: ignore[arg-type]
    if args.out:
        Path(args.out).write_text(token + "\n", encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
