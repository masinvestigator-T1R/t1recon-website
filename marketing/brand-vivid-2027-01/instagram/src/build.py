#!/usr/bin/env python3
"""Render the Brand Vivid Instagram set to PNG."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CHROME = "/opt/google/chrome/chrome"
PROFILE = "/tmp/chrome-ig-profile"

BOARDS = [
    ("profile", 1080, 1080, ROOT / "profile.png"),
    ("hl-services", 1080, 1920, ROOT / "highlights" / "01-services.png"),
    ("hl-how", 1080, 1920, ROOT / "highlights" / "02-how-it-works.png"),
    ("hl-court", 1080, 1920, ROOT / "highlights" / "03-court-ready.png"),
    ("hl-faq", 1080, 1920, ROOT / "highlights" / "04-faq.png"),
    ("hl-contact", 1080, 1920, ROOT / "highlights" / "05-contact.png"),
    ("post-01", 1080, 1350, ROOT / "posts" / "01-brand-intro.png"),
    ("post-02", 1080, 1350, ROOT / "posts" / "02-surveillance.png"),
    ("post-03", 1080, 1350, ROOT / "posts" / "03-confidential-inquiry.png"),
    ("post-04", 1080, 1350, ROOT / "posts" / "04-locates-skip-tracing.png"),
    ("post-05", 1080, 1350, ROOT / "posts" / "05-how-it-works.png"),
    ("post-06", 1080, 1350, ROOT / "posts" / "06-court-ready-documentation.png"),
    ("post-07", 1080, 1350, ROOT / "posts" / "07-process-serving.png"),
    ("post-08", 1080, 1350, ROOT / "posts" / "08-law-firms-insurers.png"),
    ("post-09", 1080, 1350, ROOT / "posts" / "09-drone-services.png"),
    ("car-01", 1080, 1350, ROOT / "carousel" / "01-title.png"),
    ("car-02", 1080, 1350, ROOT / "carousel" / "02-can-do.png"),
    ("car-03", 1080, 1350, ROOT / "carousel" / "03-cannot-do.png"),
    ("car-04", 1080, 1350, ROOT / "carousel" / "04-file-handling.png"),
    ("car-05", 1080, 1350, ROOT / "carousel" / "05-inquiry.png"),
    ("st-intro", 1080, 1920, ROOT / "stories" / "01-intro.png"),
    ("st-services", 1080, 1920, ROOT / "stories" / "02-services.png"),
    ("st-how", 1080, 1920, ROOT / "stories" / "03-how-it-works.png"),
    ("st-contact", 1080, 1920, ROOT / "stories" / "04-contact.png"),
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
        tmp.write_text(
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<link rel='stylesheet' href='instagram.css'>"
            "<style>"
            f"html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;background:#07090D}}"
            ".board{display:none !important}"
            f"#{board_id}{{display:block !important}}"
            f"#profile{{display:flex !important}}"
            "</style></head><body>"
            + body
            + "</body></html>"
        )
        # Profile uses flex; the rule above forces flex only when profile is shown.
        if board_id != "profile":
            text = tmp.read_text().replace("#profile{display:flex !important}", "")
            tmp.write_text(text)
        screenshot(tmp, out, width, height)
        im = Image.open(out)
        if im.size != (width, height):
            raise SystemExit(f"{out.name} rendered {im.size}, expected {(width, height)}")
        print("PNG", out.relative_to(ROOT), im.size)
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


def contact_sheet(paths: list[Path], out: Path, thumb_w: int, cols: int, title: str) -> None:
    thumbs = []
    for path in paths:
        im = Image.open(path).convert("RGB")
        h = round(im.height * thumb_w / im.width)
        thumbs.append(im.resize((thumb_w, h), Image.Resampling.LANCZOS))
    gap = 18
    title_h = 64
    rows = (len(thumbs) + cols - 1) // cols
    thumb_h = thumbs[0].height
    sheet = Image.new(
        "RGB",
        (cols * thumb_w + (cols + 1) * gap, title_h + rows * thumb_h + (rows + 1) * gap),
        (7, 9, 13),
    )
    draw = ImageDraw.Draw(sheet)
    draw.text((gap, 18), title, fill=(0, 194, 168), font=font(28, True))
    for i, thumb in enumerate(thumbs):
        r, c = divmod(i, cols)
        x = gap + c * (thumb_w + gap)
        y = title_h + gap + r * (thumb_h + gap)
        sheet.paste(thumb, (x, y))
    sheet.save(out)
    print("SHEET", out.relative_to(ROOT), sheet.size)


def grid_preview() -> None:
    posts = [ROOT / "posts" / name for name in [
        "01-brand-intro.png",
        "02-surveillance.png",
        "03-confidential-inquiry.png",
        "04-locates-skip-tracing.png",
        "05-how-it-works.png",
        "06-court-ready-documentation.png",
        "07-process-serving.png",
        "08-law-firms-insurers.png",
        "09-drone-services.png",
    ]]
    highlights = [
        ROOT / "highlights" / "01-services.png",
        ROOT / "highlights" / "02-how-it-works.png",
        ROOT / "highlights" / "03-court-ready.png",
        ROOT / "highlights" / "04-faq.png",
        ROOT / "highlights" / "05-contact.png",
    ]
    labels = ["Services", "How it works", "Court-ready", "FAQ", "Contact"]
    width = 1080
    header_h = 680
    gap = 6
    tile_w = (width - gap * 2) // 3
    tile_h = round(tile_w * 1350 / 1080)
    height = header_h + 3 * tile_h + gap * 2 + 36
    canvas = Image.new("RGB", (width, height), (7, 9, 13))
    draw = ImageDraw.Draw(canvas)

    avatar = circle_crop(Image.open(ROOT / "profile.png"), 168)
    canvas.paste(avatar, (36, 36), avatar)
    draw.text((230, 48), "t1recon", fill=(255, 255, 255), font=font(36, True))
    draw.text((230, 98), "TIER 1 RECON CORP.", fill=(0, 194, 168), font=font(22, True))
    draw.text((230, 136), "Toronto, Ontario", fill=(213, 220, 226), font=font(20))
    bio = "Licensed PI agency. Lawful investigations. Court-ready documentation."
    draw.text((36, 230), bio, fill=(213, 220, 226), font=font(22))
    draw.text((36, 266), "Follow @t1recon  ·  t1recon.com", fill=(240, 180, 41), font=font(22, True))
    draw.text((36, 304), "Licensed PI Agency, Ontario PSISA Licence #30000595", fill=(240, 180, 41), font=font(16, True))

    hx = 36
    for path, label in zip(highlights, labels):
        cover = Image.open(path).convert("RGB")
        # Centre square of the 1080x1920 cover, then circle-crop for the highlight mock.
        side = cover.width
        top = (cover.height - side) // 2
        square = cover.crop((0, top, side, top + side))
        circ = circle_crop(square, 132)
        canvas.paste(circ, (hx, 368), circ)
        tw = draw.textlength(label, font=font(16))
        draw.text((hx + (132 - tw) / 2, 512), label, fill=(213, 220, 226), font=font(16))
        hx += 204

    draw.rectangle((0, header_h - 8, width, header_h), fill=(20, 26, 34))
    for i, path in enumerate(posts):
        r, c = divmod(i, 3)
        tile = Image.open(path).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        x = c * (tile_w + gap)
        y = header_h + r * (tile_h + gap)
        canvas.paste(tile, (x, y))

    out = ROOT / "instagram-grid-preview.png"
    canvas.save(out)
    print("GRID", out.name, canvas.size)


def main() -> None:
    render_boards()
    contact_sheet(
        sorted((ROOT / "carousel").glob("*.png")),
        ROOT / "carousel-contact-sheet.png",
        280,
        5,
        "Carousel  ·  What a PI can and can't do in Ontario  ·  @t1recon",
    )
    contact_sheet(
        sorted((ROOT / "stories").glob("*.png")),
        ROOT / "stories-contact-sheet.png",
        240,
        4,
        "Stories  ·  intro, services, how it works, contact  ·  @t1recon",
    )
    grid_preview()
    print("done")


if __name__ == "__main__":
    main()
