#!/usr/bin/env python3
"""Generate Ed25519 keypair for TriSecure license signing."""

from __future__ import annotations

import argparse
import base64
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate TriSecure license keypair")
    parser.add_argument("--out-dir", default="keys")
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    private = Ed25519PrivateKey.generate()
    public = private.public_key()
    (out / "license_private.pem").write_bytes(
        private.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    pub_der = public.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    (out / "license_public.pem").write_bytes(
        public.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    (out / "license_public.b64").write_text(base64.b64encode(pub_der).decode() + "\n")
    print(base64.b64encode(pub_der).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
