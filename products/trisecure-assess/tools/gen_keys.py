#!/usr/bin/env python3
"""Generate Ed25519 keypair for TriSecure Assess license signing (demo / ops)."""

from __future__ import annotations

import argparse
import base64
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate TriSecure Assess license keypair")
    parser.add_argument("--out-dir", default="keys", help="Directory for private/public PEM")
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    private = Ed25519PrivateKey.generate()
    public = private.public_key()

    priv_pem = private.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_der = public.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    pub_pem = public.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    (out / "license_private.pem").write_bytes(priv_pem)
    (out / "license_public.pem").write_bytes(pub_pem)
    (out / "license_public.b64").write_text(base64.b64encode(pub_der).decode() + "\n")

    print("Wrote:")
    print(f"  {out / 'license_private.pem'}  (KEEP SECRET — license server only)")
    print(f"  {out / 'license_public.pem'}")
    print(f"  {out / 'license_public.b64'}  (embed in app DEMO_PUBLIC_KEY_B64)")
    print(base64.b64encode(pub_der).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
