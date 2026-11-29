"""
Signed license tokens for TriSecure Assess.

Offline validation: the app embeds a public key and verifies Ed25519
signatures over a compact JSON license payload. Online activation against
the stub license API is optional (refresh / revoke check).

Demo keys ship for development. Production replaces the public key and
signs tokens with the private key held only on the license server.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives import serialization


class LicenseStatus(str, Enum):
    VALID = "valid"
    MISSING = "missing"
    INVALID_SIGNATURE = "invalid_signature"
    EXPIRED = "expired"
    WRONG_PRODUCT = "wrong_product"
    TAMPERED = "tampered"


PRODUCT_ID = "trisecure-assess"
# Website + TriSecure app issue product="trisecure" for the shared $29.99 Price.
ACCEPTED_PRODUCT_IDS = frozenset({"trisecure", "trisecure-assess"})
LICENSE_FILENAME = "license.dat"

# Demo public key (DER SubjectPublicKeyInfo, base64). Paired with tools/gen_license.py demo private key.
# Replace for production — see docs/CODE_SIGNING_AND_LICENSING.md
DEMO_PUBLIC_KEY_B64 = (
    "MCowBQYDK2VwAyEAX2ET0VlQvivmiiBJix0fsxuiIDxyIAggIkUs6BJk810="
)


@dataclass
class LicenseInfo:
    status: LicenseStatus
    license_id: str = ""
    customer_label: str = ""
    issued_at: int = 0
    expires_at: int = 0
    seats: int = 1
    message: str = ""

    @property
    def ok(self) -> bool:
        return self.status == LicenseStatus.VALID


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


def load_public_key(raw: Optional[bytes] = None) -> Ed25519PublicKey:
    if raw is None:
        der = base64.b64decode(DEMO_PUBLIC_KEY_B64)
        return serialization.load_der_public_key(der)  # type: ignore[return-value]
    if len(raw) == 32:
        return Ed25519PublicKey.from_public_bytes(raw)
    return serialization.load_der_public_key(raw)  # type: ignore[return-value]


def canonical_payload(claims: Dict[str, Any]) -> bytes:
    return json.dumps(claims, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_license(private_key: Ed25519PrivateKey, claims: Dict[str, Any]) -> str:
    """Create a compact token: base64url(payload).base64url(signature)."""
    payload = canonical_payload(claims)
    sig = private_key.sign(payload)
    return f"{_b64url_encode(payload)}.{_b64url_encode(sig)}"


def verify_token(token: str, public_key: Ed25519PublicKey, now: Optional[int] = None) -> LicenseInfo:
    now = int(time.time()) if now is None else now
    try:
        parts = token.strip().split(".")
        if len(parts) != 2:
            return LicenseInfo(status=LicenseStatus.TAMPERED, message="Malformed license token.")
        payload = _b64url_decode(parts[0])
        signature = _b64url_decode(parts[1])
        public_key.verify(signature, payload)
        claims = json.loads(payload.decode("utf-8"))
    except (InvalidSignature, ValueError, json.JSONDecodeError, UnicodeDecodeError):
        return LicenseInfo(
            status=LicenseStatus.INVALID_SIGNATURE,
            message="License signature could not be verified.",
        )

    if claims.get("product") not in ACCEPTED_PRODUCT_IDS:
        return LicenseInfo(status=LicenseStatus.WRONG_PRODUCT, message="License is for a different product.")

    expires = int(claims.get("exp", 0))
    if expires and now > expires:
        return LicenseInfo(
            status=LicenseStatus.EXPIRED,
            license_id=str(claims.get("lid", "")),
            customer_label=str(claims.get("label", "")),
            issued_at=int(claims.get("iat", 0)),
            expires_at=expires,
            seats=int(claims.get("seats", 1)),
            message="License has expired. Buy TriSecure ($29.99) for another sweep.",
        )

    return LicenseInfo(
        status=LicenseStatus.VALID,
        license_id=str(claims.get("lid", "")),
        customer_label=str(claims.get("label", "")),
        issued_at=int(claims.get("iat", 0)),
        expires_at=expires,
        seats=int(claims.get("seats", 1)),
        message="Sweep access key active — $29.99 unlocks one sweep; report kept forever.",
    )


def license_store_path() -> Path:
    override = os.environ.get("TRISECURE_ASSESS_LICENSE_PATH")
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "trisecure-assess" / LICENSE_FILENAME


class LicenseManager:
    def __init__(self, public_key: Optional[Ed25519PublicKey] = None) -> None:
        self.public_key = public_key or load_public_key()
        self.path = license_store_path()

    def current(self) -> LicenseInfo:
        if not self.path.exists():
            return LicenseInfo(status=LicenseStatus.MISSING, message="No license key installed.")
        try:
            token = self.path.read_text(encoding="utf-8").strip()
        except OSError:
            return LicenseInfo(status=LicenseStatus.TAMPERED, message="Could not read license file.")
        return verify_token(token, self.public_key)

    def activate(self, token: str) -> LicenseInfo:
        info = verify_token(token.strip(), self.public_key)
        if not info.ok:
            return info
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(token.strip() + "\n", encoding="utf-8")
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass
        # Shared ledger with TriSecure app — one $29.99 payment → one sweep credit
        try:
            import sys
            from pathlib import Path

            trisecure_root = Path(__file__).resolve().parents[3] / "trisecure"
            if trisecure_root.is_dir() and str(trisecure_root) not in sys.path:
                sys.path.insert(0, str(trisecure_root))
            from app.billing.credits import SweepCreditStore  # type: ignore

            sweeps = 1
            try:
                parts = token.strip().split(".")
                if len(parts) == 2:
                    pad = "=" * (-len(parts[0]) % 4)
                    claims = json.loads(base64.urlsafe_b64decode(parts[0] + pad))
                    sweeps = int(claims.get("sweeps", claims.get("scans", 1)))
            except Exception:  # noqa: BLE001
                sweeps = 1
            added = SweepCreditStore().grant_from_license(
                license_id=info.license_id,
                label=info.customer_label,
                sweeps=sweeps,
                source="activate",
            )
            if added:
                info.message = (
                    f"Access key activated — {added} sweep credit ready ($29.99). "
                    "Run one sweep; keep the report forever."
                )
            else:
                info.message = (
                    "Access key already redeemed. Buy TriSecure again ($29.99) for another sweep."
                )
        except Exception:  # noqa: BLE001
            pass
        return info

    def machine_fingerprint(self) -> str:
        """Non-secret device fingerprint for optional online binding (hashed)."""
        import platform
        import uuid

        raw = f"{platform.node()}|{uuid.getnode()}|{platform.system()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]


def generate_demo_keypair() -> Tuple[Ed25519PrivateKey, Ed25519PublicKey]:
    private = Ed25519PrivateKey.generate()
    return private, private.public_key()
