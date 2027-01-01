#!/usr/bin/env python3
"""Render the Brand Vivid LinkedIn kit to PNG."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CHROME = "/opt/google/chrome/chrome"
PROFILE = "/tmp/chrome-linkedin-profile"

BOARDS = [
    ("banner", 1584, 396, ROOT / "banner-1584x396.png"),
    ("company-logo", 400, 400, ROOT / "company-logo-400.png"),
    ("company-cover", 1128, 191, ROOT / "company-cover-1128x191.png"),
]


def screenshot(html: Path, out: Path, width: int, height: int) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--user-data-dir={PROFILE}",
            "--force-device-scale-factor=1",
            f"--window-size={width},{height}",
            f"--screenshot={out}",
            html.resolve().as_uri(),
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def render_board(board_id: str, width: int, height: int, out: Path, display: str) -> None:
    source = (SRC / "boards.html").read_text()
    body = source.split("<body>", 1)[1].rsplit("</body>", 1)[0]
    tmp = SRC / "_board.html"
    tmp.write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<link rel='stylesheet' href='linkedin.css'>"
        "<style>"
        f"html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;background:#07090D}}"
        ".board{display:none !important}"
        f"#{board_id}{{display:{display} !important}}"
        "</style></head><body>"
        + body
        + "</body></html>"
    )
    screenshot(tmp, out, width, height)
    tmp.unlink(missing_ok=True)
    im = Image.open(out)
    if im.size != (width, height):
        raise SystemExit(f"{out.name} rendered {im.size}, expected {(width, height)}")
    print("PNG", out.relative_to(ROOT), im.size, out.stat().st_size)


def render_preview() -> None:
    source = (SRC / "boards.html").read_text()
    body = source.split("<body>", 1)[1].rsplit("</body>", 1)[0]
    tmp = SRC / "_board.html"
    width, height = 1128, 1760
    tmp.write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<link rel='stylesheet' href='linkedin.css'>"
        "<style>"
        f"html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;background:#f4f2ee}}"
        ".board{display:none !important}"
        "#preview{display:block !important; min-height:0 !important}"
        "</style></head><body>"
        + body
        + "</body></html>"
    )
    raw = ROOT / "_preview-raw.png"
    screenshot(tmp, raw, width, height)
    tmp.unlink(missing_ok=True)
    im = Image.open(raw).convert("RGB")
    # Crop unused canvas below the last non-background row.
    bg = (244, 242, 238)
    pixels = im.load()
    last = 0
    for y in range(im.height - 1, -1, -1):
        if any(pixels[x, y] != bg for x in range(0, im.width, 4)):
            last = y
            break
    cropped = im.crop((0, 0, im.width, min(im.height, last + 28)))
    out = ROOT / "linkedin-preview.png"
    cropped.save(out)
    raw.unlink(missing_ok=True)
    print("PNG", out.relative_to(ROOT), cropped.size, out.stat().st_size)


def assert_logo_unwarped() -> None:
    lockup = Image.open(ROOT.parent / "assets" / "logo.png")
    mark = Image.open(ROOT.parent / "assets" / "logo-mark-dark.png")
    if lockup.size != (1019, 430):
        raise SystemExit(f"logo.png is {lockup.size}, expected (1019, 430)")
    if mark.size != (396, 376):
        raise SystemExit(f"logo-mark-dark.png is {mark.size}, expected (396, 376)")
    print("LOGO", "logo.png", lockup.size, "logo-mark-dark.png", mark.size)


def main() -> None:
    assert_logo_unwarped()
    for board_id, width, height, out in BOARDS:
        display = "flex" if board_id == "company-logo" else "block"
        render_board(board_id, width, height, out, display)
        time.sleep(0.05)
    render_preview()
    print("done")


if __name__ == "__main__":
    main()
