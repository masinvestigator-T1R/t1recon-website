"""Signed license tokens for TriSecure (Ed25519, offline-capable).

Each paid token is one sweep’s access key ($29.99). exp=0 means perpetual —
the unlocked report is kept forever; additional sweeps need a new payment.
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
from typing import Any, Dict, Optional

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives import serialization


class LicenseStatus(str, Enum):
    VALID = "valid"
    MISSING = "missing"
    INVALID_SIGNATURE = "invalid_signature"
    EXPIRED = "expired"
    WRONG_PRODUCT = "wrong_product"
    TAMPERED = "tampered"


PRODUCT_ID = "trisecure"
LICENSE_FILENAME = "license.dat"

# Demo public key — rotate before live sales. Pair with products/trisecure/keys/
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
    sweeps: int = 1
    message: str = ""

    @property
    def ok(self) -> bool:
        return self.status == LicenseStatus.VALID


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


def load_public_key() -> Ed25519PublicKey:
    der = base64.b64decode(DEMO_PUBLIC_KEY_B64)
    return serialization.load_der_public_key(der)  # type: ignore[return-value]


def canonical_payload(claims: Dict[str, Any]) -> bytes:
    return json.dumps(claims, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_license(private_key, claims: Dict[str, Any]) -> str:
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

    if claims.get("product") != PRODUCT_ID:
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
            sweeps=int(claims.get("sweeps", 1)),
            message="License expired.",
        )

    return LicenseInfo(
        status=LicenseStatus.VALID,
        license_id=str(claims.get("lid", "")),
        customer_label=str(claims.get("label", "")),
        issued_at=int(claims.get("iat", 0)),
        expires_at=expires,
        seats=int(claims.get("seats", 1)),
        sweeps=int(claims.get("sweeps", claims.get("scans", 1))),
        message="Sweep access key active — one payment unlocks one sweep; report kept forever.",
    )


def license_store_path() -> Path:
    override = os.environ.get("TRISECURE_LICENSE_PATH")
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "trisecure" / LICENSE_FILENAME


class LicenseManager:
    def __init__(self) -> None:
        self.public_key = load_public_key()
        self.path = license_store_path()

    def current(self) -> LicenseInfo:
        if not self.path.exists():
            return LicenseInfo(status=LicenseStatus.MISSING, message="No sweep access key installed.")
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
        # Grant one sweep credit per unique license_id (idempotent)
        try:
            from ..billing.credits import SweepCreditStore

            added = SweepCreditStore().grant_from_license(
                license_id=info.license_id,
                label=info.customer_label,
                sweeps=info.sweeps or 1,
                source="activate",
            )
            if added:
                info.message = (
                    f"Access key activated — {added} sweep credit ready. "
                    "Run the sweep to unlock results; the report is kept forever."
                )
            else:
                info.message = (
                    "Access key already redeemed for a sweep credit. "
                    "Buy TriSecure again ($29.99) for another sweep."
                )
        except Exception:  # noqa: BLE001
            pass
        return info

    def machine_fingerprint(self) -> str:
        import platform
        import uuid

        raw = f"{platform.node()}|{uuid.getnode()}|{platform.system()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]
