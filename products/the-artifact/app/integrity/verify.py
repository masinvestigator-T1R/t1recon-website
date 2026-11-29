"""
Verify SHA-256 manifests of bundled resources at startup.

Build pipeline writes resources/integrity.manifest.json containing
relative paths → hex digests. At launch, IntegrityChecker recomputes
hashes and refuses to continue (or warns in soft mode) on mismatch.
"""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


MANIFEST_NAME = "integrity.manifest.json"


@dataclass
class IntegrityResult:
    ok: bool
    checked: int = 0
    failures: List[str] = field(default_factory=list)
    message: str = ""


def resource_root() -> Path:
    """Resolve bundled resources whether running from source or PyInstaller."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "resources"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent / "resources"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(resources_dir: Path, exclude_names: Optional[set] = None) -> Dict[str, str]:
    exclude = exclude_names or {MANIFEST_NAME}
    entries: Dict[str, str] = {}
    for path in sorted(resources_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(resources_dir).as_posix()
        if path.name in exclude:
            continue
        entries[rel] = sha256_file(path)
    return entries


def write_manifest(resources_dir: Path) -> Path:
    manifest = build_manifest(resources_dir)
    out = resources_dir / MANIFEST_NAME
    out.write_text(json.dumps({"algorithm": "sha256", "files": manifest}, indent=2) + "\n", encoding="utf-8")
    return out


class IntegrityChecker:
    def __init__(self, root: Optional[Path] = None) -> None:
        self.root = root or resource_root()

    def verify(self, soft: bool = False) -> IntegrityResult:
        manifest_path = self.root / MANIFEST_NAME
        if not manifest_path.exists():
            # Source tree without built manifest — soft-pass with warning
            return IntegrityResult(
                ok=True if soft or not getattr(sys, "frozen", False) else False,
                checked=0,
                failures=[],
                message="Integrity manifest not present (development mode)."
                if not getattr(sys, "frozen", False)
                else "Integrity manifest missing from package.",
            )

        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            files: Dict[str, str] = data.get("files", {})
        except (OSError, json.JSONDecodeError) as exc:
            return IntegrityResult(ok=False, message=f"Corrupt integrity manifest: {exc}")

        failures: List[str] = []
        for rel, expected in files.items():
            path = self.root / rel
            if not path.is_file():
                failures.append(f"missing:{rel}")
                continue
            actual = sha256_file(path)
            if actual != expected:
                failures.append(f"mismatch:{rel}")

        ok = len(failures) == 0
        return IntegrityResult(
            ok=ok,
            checked=len(files),
            failures=failures,
            message="Integrity OK." if ok else "Bundled assets failed integrity verification.",
        )
