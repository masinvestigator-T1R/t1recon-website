#!/usr/bin/env python3
"""Render the Brand Vivid Google Business Profile kit to PNG."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CHROME = "/opt/google/chrome/chrome"
PROFILE = "/tmp/chrome-gbp-profile"

BOARDS = [
    ("logo", 720, 720, ROOT / "logo-720.png"),
    ("cover", 1080, 608, ROOT / "cover-1080x608.png"),
    ("ph-services", 1200, 900, ROOT / "photos" / "01-services.png"),
    ("ph-surveillance", 1200, 900, ROOT / "photos" / "02-surveillance.png"),
    ("ph-locates", 1200, 900, ROOT / "photos" / "03-locates-skip-tracing.png"),
    ("ph-process", 1200, 900, ROOT / "photos" / "04-process-serving.png"),
    ("ph-drone", 1200, 900, ROOT / "photos" / "05-drone-services.png"),
    ("ph-how", 1200, 900, ROOT / "photos" / "06-how-it-works.png"),
    ("ph-court", 1200, 900, ROOT / "photos" / "07-court-ready-documentation.png"),
    ("ph-firms", 1200, 900, ROOT / "photos" / "08-law-firms-insurers.png"),
    ("ph-inquiry", 1200, 900, ROOT / "photos" / "09-confidential-inquiry.png"),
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


def render_boards() -> None:
    source = (SRC / "boards.html").read_text()
    body = source.split("<body>", 1)[1].rsplit("</body>", 1)[0]
    tmp = SRC / "_board.html"
    for board_id, width, height, out in BOARDS:
        display = "flex" if board_id == "logo" else "block"
        tmp.write_text(
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<link rel='stylesheet' href='gbp.css'>"
            "<style>"
            f"html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;background:#07090D}}"
            ".board{display:none !important}"
            f"#{board_id}{{display:{display} !important}}"
            "</style></head><body>"
            + body
            + "</body></html>"
        )
        screenshot(tmp, out, width, height)
        im = Image.open(out)
        if im.size != (width, height):
            raise SystemExit(f"{out.name} rendered {im.size}, expected {(width, height)}")
        size = out.stat().st_size
        if size < 10_240 or size > 5_000_000:
            raise SystemExit(f"{out.name} is {size} bytes; Google accepts 10 KB to 5 MB")
        print("PNG", out.relative_to(ROOT), im.size, size)
        time.sleep(0.05)
    tmp.unlink(missing_ok=True)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def circle_crop(im: Image.Image, size: int) -> Image.Image:
    im = im.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def fit(path: Path, width: int) -> Image.Image:
    im = Image.open(path).convert("RGB")
    height = round(im.height * width / im.width)
    return im.resize((width, height), Image.Resampling.LANCZOS)


def contact_sheet() -> None:
    photos = sorted((ROOT / "photos").glob("*.png"))
    labels = [
        "01 Services",
        "02 Surveillance",
        "03 Locates",
        "04 Process serving",
        "05 Drone",
        "06 How it works",
        "07 Court-ready",
        "08 Law firms and insurers",
        "09 Confidential inquiry",
    ]
    width = 1680
    gap = 22
    margin = 36
    canvas_h = 2800
    sheet = Image.new("RGB", (width, canvas_h), (7, 9, 13))
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 28), "TIER 1 RECON CORP.  ·  Google Business Profile kit", fill=(0, 194, 168), font=font(32, True))
    draw.text((margin, 72), "Logo, cover, and Photos section  ·  Brand Vivid 2027-01", fill=(213, 220, 226), font=font(20))

    logo = Image.open(ROOT / "logo-720.png").convert("RGB").resize((280, 280), Image.Resampling.LANCZOS)
    circ = circle_crop(Image.open(ROOT / "logo-720.png"), 280)
    sheet.paste(logo, (margin, 120))
    sheet.paste(circ, (margin + 310, 120), circ)
    draw.text((margin, 412), "Logo 720×720", fill=(213, 220, 226), font=font(18))
    draw.text((margin + 310, 412), "Circle crop preview", fill=(213, 220, 226), font=font(18))

    cover = fit(ROOT / "cover-1080x608.png", width - 2 * margin)
    cover_y = 456
    sheet.paste(cover, (margin, cover_y))
    draw.text((margin, cover_y + cover.height + 12), "Cover 1080×608  ·  centre safe area", fill=(213, 220, 226), font=font(18))

    thumb_w = 520
    top = cover_y + cover.height + 56
    for i, (path, label) in enumerate(zip(photos, labels)):
        r, c = divmod(i, 3)
        thumb = fit(path, thumb_w)
        x = margin + c * (thumb_w + gap)
        y = top + r * (thumb.height + 42)
        sheet.paste(thumb, (x, y))
        draw.text((x, y + thumb.height + 8), label, fill=(213, 220, 226), font=font(18))

    # Trim unused canvas below the last row.
    last_thumb_h = fit(photos[0], thumb_w).height
    used = top + 3 * (last_thumb_h + 42) + 16
    sheet = sheet.crop((0, 0, width, used))
    out = ROOT / "gbp-contact-sheet.png"
    sheet.save(out)
    print("SHEET", out.name, sheet.size)


def main() -> None:
    render_boards()
    contact_sheet()
    print("done")


if __name__ == "__main__":
    main()
