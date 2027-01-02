#!/usr/bin/env python3
"""Premium Brand Vivid banner set for TIER 1 RECON CORP.

Logos are composited from the existing Brand Vivid files at native aspect ratio.
The standing-profile mark is cropped from logo.png; it is not redrawn.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT.parent
ASSETS = BRAND / "assets"
FONTS = BRAND / "commercials" / "src" / "fonts"
PNG = ROOT / "png"
SVG = ROOT / "svg"
MARKS = ROOT / "assets"

INK = (7, 9, 13)
GRAPHITE = (20, 26, 34)
SLATE = (36, 48, 64)
LOGO_GREY = (108, 108, 108)
MARK_DARK = (28, 28, 28)
MIST = (213, 220, 226)
PAPER = (243, 239, 230)
IVORY = (251, 250, 247)
TEAL = (0, 194, 168)
COBALT = (31, 107, 255)
EMBER = (255, 90, 31)
GOLD = (240, 180, 41)
WHITE = (255, 255, 255)

LEGAL = "TIER 1 RECON CORP."
TAGLINE = "Investigative Solutions. Precision. Stealth. Results."
LICENCE = "Licensed PI Agency, Ontario PSISA Licence #30000595"
SITE = "t1recon.com"


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def head(size: int, weight: str = "bold") -> ImageFont.FreeTypeFont:
    files = {
        "medium": "BarlowCondensed-Medium.ttf",
        "semibold": "BarlowCondensed-SemiBold.ttf",
        "bold": "BarlowCondensed-Bold.ttf",
        "extrabold": "BarlowCondensed-ExtraBold.ttf",
    }
    return font(files[weight], size)


def body(size: int, weight: str = "regular") -> ImageFont.FreeTypeFont:
    files = {
        "regular": "Inter-Regular.ttf",
        "medium": "Inter-Medium.ttf",
        "semibold": "Inter-SemiBold.ttf",
        "bold": "Inter-Bold.ttf",
    }
    return font(files[weight], size)


def load_lockup() -> Image.Image:
    return Image.open(ASSETS / "logo.png").convert("RGBA")


def load_mark_dark() -> Image.Image:
    return Image.open(ASSETS / "logo-mark-dark.png").convert("RGBA")


def load_mark_grey() -> Image.Image:
    """Standing-profile mark, cropped from the official lockup. Not redrawn."""
    logo = load_lockup()
    mark = logo.crop((16, 14, 392, 416))
    bbox = mark.getchannel("A").getbbox()
    return mark.crop(bbox)


def export_marks() -> None:
    MARKS.mkdir(parents=True, exist_ok=True)
    load_mark_grey().save(MARKS / "mark-standing-grey.png")
    load_mark_dark().save(MARKS / "mark-standing-dark.png")


def scale_to_height(im: Image.Image, height: int) -> Image.Image:
    h = max(1, int(height))
    w = max(1, int(round(im.width * (h / im.height))))
    return im.resize((w, h), Image.Resampling.LANCZOS)


def paste(canvas: Image.Image, src: Image.Image, xy: tuple[int, int], alpha: float = 1.0) -> None:
    layer = src
    if alpha < 0.999:
        layer = src.copy()
        a = layer.getchannel("A").point(lambda p: int(p * alpha))
        layer.putalpha(a)
    canvas.paste(layer, xy, layer)


def grain(im: Image.Image, seed: int, amount: int = 6) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.asarray(im).astype(np.int16)
    noise = rng.integers(-amount, amount + 1, (im.height, im.width, 1), dtype=np.int16)
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8), "RGB")


def vignette(im: Image.Image, strength: float = 0.38) -> Image.Image:
    yy, xx = np.ogrid[: im.height, : im.width]
    cy, cx = im.height / 2, im.width / 2
    ny = (yy - cy) / (im.height * 0.62)
    nx = (xx - cx) / (im.width * 0.62)
    r = np.sqrt(nx * nx + ny * ny)
    vig = np.clip((r - 0.28) / 0.9, 0, 1) ** 1.3
    arr = np.asarray(im).astype(np.float32)
    arr *= 1.0 - strength * vig[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def wash(w: int, h: int, light: bool = False) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w]
    if light:
        base = np.zeros((h, w, 3), dtype=np.float32)
        base[:] = IVORY
        glow = np.clip(1 - np.sqrt(((xx - w * 0.72) / (w * 0.7)) ** 2 + ((yy - h * 0.4) / (h * 0.8)) ** 2), 0, 1)
        base += glow[:, :, None] * np.array([8, 6, 2], dtype=np.float32)
        teal = np.clip(1 - np.sqrt(((xx - w * 0.18) / (w * 0.55)) ** 2 + ((yy - h * 0.8) / (h * 0.7)) ** 2), 0, 1)
        base[:, :, 1] += teal * 6
        return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:] = INK
    teal = np.clip(1 - np.sqrt(((xx - w * 0.78) / (w * 0.55)) ** 2 + ((yy - h * 0.28) / (h * 0.7)) ** 2), 0, 1)
    cobalt = np.clip(1 - np.sqrt(((xx - w * 0.12) / (w * 0.5)) ** 2 + ((yy - h * 0.82) / (h * 0.65)) ** 2), 0, 1)
    ember = np.clip(1 - np.sqrt(((xx - w * 0.62) / (w * 0.4)) ** 2 + ((yy - h * 0.9) / (h * 0.45)) ** 2), 0, 1)
    base[:, :, 1] += teal * 18
    base[:, :, 2] += teal * 14
    base[:, :, 2] += cobalt * 16
    base[:, :, 0] += ember * 10
    base[:, :, 1] += ember * 3
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def draw_grid(draw: ImageDraw.ImageDraw, w: int, h: int, step: int, color: tuple[int, int, int, int]) -> None:
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=color, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=color, width=1)


def draw_rings(draw: ImageDraw.ImageDraw, cx: float, cy: float, radii: list[int], color: tuple[int, int, int, int]) -> None:
    for r in radii:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=2)


def accent_rule(draw: ImageDraw.ImageDraw, x: int, y: int, width: int = 188) -> None:
    draw.rectangle([x, y, x + width, y + 4], fill=TEAL)
    draw.rectangle([x + width - 46, y, x + width, y + 4], fill=GOLD)
    draw.rectangle([x + width - 18, y, x + width, y + 4], fill=EMBER)


def text(draw: ImageDraw.ImageDraw, xy, value: str, fnt, fill, anchor: str = "lt") -> None:
    draw.text(xy, value, font=fnt, fill=fill, anchor=anchor)


def finish(im: Image.Image, seed: int, light: bool = False) -> Image.Image:
    im = vignette(im, 0.18 if light else 0.36)
    return grain(im, seed, 4 if light else 6)


def save_png(im: Image.Image, name: str) -> Path:
    PNG.mkdir(parents=True, exist_ok=True)
    path = PNG / name
    im.save(path, "PNG", optimize=True)
    return path


def svg_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def write_svg(name: str, w: int, h: int, body_xml: str) -> None:
    SVG.mkdir(parents=True, exist_ok=True)
    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
  <title>{svg_escape(LEGAL)} — {svg_escape(name)}</title>
  <desc>{svg_escape(TAGLINE)}</desc>
  <defs>
    <linearGradient id="rule" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#00C2A8"/>
      <stop offset="0.72" stop-color="#00C2A8"/>
      <stop offset="0.72" stop-color="#F0B429"/>
      <stop offset="0.9" stop-color="#F0B429"/>
      <stop offset="0.9" stop-color="#FF5A1F"/>
      <stop offset="1" stop-color="#FF5A1F"/>
    </linearGradient>
  </defs>
{body_xml}
</svg>
'''
    (SVG / name).write_text(svg)


def banner_instagram_profile() -> None:
    w = h = 1080
    im = wash(w, h)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    draw_rings(d, 540, 500, [430, 392], (*TEAL, 210))
    d.ellipse([148, 108, 932, 892], fill=(*IVORY, 255))
    d.ellipse([168, 128, 912, 872], outline=(*MARK_DARK, 255), width=10)
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    mark = scale_to_height(load_mark_dark(), 400)
    paste(im, mark, ((w - mark.width) // 2, 188))
    d = ImageDraw.Draw(im)
    text(d, (540, 648), TAGLINE, body(22, "medium"), MARK_DARK, anchor="mt")
    im = finish(im, 11, light=False)
    save_png(im, "01-instagram-profile-1080.png")
    write_svg(
        "01-instagram-profile-1080.svg",
        w,
        h,
        f'''  <rect width="1080" height="1080" fill="#07090D"/>
  <circle cx="540" cy="500" r="430" fill="none" stroke="#00C2A8" stroke-width="2" opacity="0.85"/>
  <circle cx="540" cy="500" r="392" fill="#FBFAF7"/>
  <circle cx="540" cy="500" r="372" fill="none" stroke="#1C1C1C" stroke-width="10"/>
  <image xlink:href="../../assets/logo-mark-dark.png" x="{(w - int(round(396 * 400 / 376))) // 2}" y="188" width="{int(round(396 * 400 / 376))}" height="400" preserveAspectRatio="xMidYMid meet"/>
  <text x="540" y="670" text-anchor="middle" font-family="Inter, sans-serif" font-size="22" font-weight="500" fill="#1C1C1C">{svg_escape(TAGLINE)}</text>''',
    )


def banner_instagram_story() -> None:
    w, h = 1080, 1920
    im = wash(w, h)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    draw_grid(d, w, h, 72, (*SLATE, 70))
    draw_rings(d, 820, 1280, [260, 340, 430], (*TEAL, 50))
    d.polygon([(720, 0), (1080, 0), (1080, 520)], fill=(*GRAPHITE, 90))
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    lockup = scale_to_height(load_lockup(), 168)
    paste(im, lockup, (72, 120))
    mark = scale_to_height(load_mark_grey(), 520)
    paste(im, mark, ((w - mark.width) // 2, 430), alpha=0.92)
    d = ImageDraw.Draw(im)
    accent_rule(d, 72, 1040, 220)
    text(d, (72, 1080), LEGAL, head(64, "bold"), WHITE)
    text(d, (72, 1164), TAGLINE, body(28, "medium"), GOLD)
    text(d, (72, 1548), LICENCE, body(24, "medium"), MIST)
    text(d, (72, 1600), SITE, head(40, "semibold"), TEAL)
    im = finish(im, 22)
    save_png(im, "02-instagram-story-1080x1920.png")
    lw = int(round(1019 * 168 / 430))
    mw = int(round(376 * 520 / 358))
    write_svg(
        "02-instagram-story-1080x1920.svg",
        w,
        h,
        f'''  <rect width="1080" height="1920" fill="#07090D"/>
  <image xlink:href="../../assets/logo.png" x="72" y="120" width="{lw}" height="168" preserveAspectRatio="xMidYMid meet"/>
  <image xlink:href="../assets/mark-standing-grey.png" x="{(w - mw) // 2}" y="430" width="{mw}" height="520" preserveAspectRatio="xMidYMid meet" opacity="0.92"/>
  <rect x="72" y="1040" width="220" height="4" fill="url(#rule)"/>
  <text x="72" y="1136" font-family="Barlow Condensed, sans-serif" font-size="64" font-weight="700" fill="#FFFFFF">{svg_escape(LEGAL)}</text>
  <text x="72" y="1192" font-family="Inter, sans-serif" font-size="28" font-weight="500" fill="#F0B429">{svg_escape(TAGLINE)}</text>
  <text x="72" y="1572" font-family="Inter, sans-serif" font-size="24" font-weight="500" fill="#D5DCE2">{svg_escape(LICENCE)}</text>
  <text x="72" y="1632" font-family="Barlow Condensed, sans-serif" font-size="40" font-weight="600" fill="#00C2A8">{svg_escape(SITE)}</text>''',
    )


def banner_instagram_feed() -> None:
    w, h = 1080, 1350
    im = wash(w, h)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    draw_grid(d, w, h, 68, (*SLATE, 64))
    draw_rings(d, 860, 980, [220, 300], (*COBALT, 55))
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    lockup = scale_to_height(load_lockup(), 150)
    paste(im, lockup, (72, 88))
    mark = scale_to_height(load_mark_grey(), 360)
    paste(im, mark, (w - mark.width - 56, 400), alpha=0.9)
    d = ImageDraw.Draw(im)
    accent_rule(d, 72, 430, 200)
    text(d, (72, 470), "LAWFUL", head(92, "extrabold"), WHITE)
    text(d, (72, 566), "INVESTIGATION.", head(92, "extrabold"), WHITE)
    text(d, (72, 820), TAGLINE, body(26, "medium"), GOLD)
    text(d, (72, 1188), LICENCE, body(22, "medium"), MIST)
    text(d, (72, 1236), SITE, head(36, "semibold"), TEAL)
    im = finish(im, 33)
    save_png(im, "03-instagram-feed-1080x1350.png")
    lw = int(round(1019 * 150 / 430))
    write_svg(
        "03-instagram-feed-1080x1350.svg",
        w,
        h,
        f'''  <rect width="1080" height="1350" fill="#07090D"/>
  <image xlink:href="../../assets/logo.png" x="72" y="88" width="{lw}" height="150" preserveAspectRatio="xMidYMid meet"/>
  <image xlink:href="../assets/mark-standing-grey.png" x="{w - int(round(376 * 360 / 358)) - 56}" y="400" width="{int(round(376 * 360 / 358))}" height="360" preserveAspectRatio="xMidYMid meet" opacity="0.9"/>
  <rect x="72" y="430" width="200" height="4" fill="url(#rule)"/>
  <text x="72" y="548" font-family="Barlow Condensed, sans-serif" font-size="92" font-weight="800" fill="#FFFFFF">LAWFUL</text>
  <text x="72" y="644" font-family="Barlow Condensed, sans-serif" font-size="92" font-weight="800" fill="#FFFFFF">INVESTIGATION.</text>
  <text x="72" y="846" font-family="Inter, sans-serif" font-size="26" font-weight="500" fill="#F0B429">{svg_escape(TAGLINE)}</text>
  <text x="72" y="1210" font-family="Inter, sans-serif" font-size="22" font-weight="500" fill="#D5DCE2">{svg_escape(LICENCE)}</text>
  <text x="72" y="1268" font-family="Barlow Condensed, sans-serif" font-size="36" font-weight="600" fill="#00C2A8">{svg_escape(SITE)}</text>''',
    )


def banner_web_hero(name: str, w: int, h: int, seed: int, light: bool = False) -> None:
    im = wash(w, h, light=light)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    grid_c = (*SLATE, 40) if light else (*SLATE, 70)
    draw_grid(d, w, h, 80, grid_c)
    ring_c = (*TEAL, 70) if not light else (*TEAL, 90)
    draw_rings(d, int(w * 0.82), int(h * 0.48), [int(h * 0.28), int(h * 0.38), int(h * 0.5)], ring_c)
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    mark_src = load_mark_dark() if light else load_mark_grey()
    mark_h = int(h * 0.62)
    mark = scale_to_height(mark_src, mark_h)
    paste(im, mark, (w - mark.width - int(w * 0.07), (h - mark.height) // 2), alpha=0.94)
    lockup = scale_to_height(load_lockup() if not light else load_mark_dark(), 118 if h >= 900 else 96)
    if light:
        # Light hero uses the dark mark plus typeset legal name; lockup grey is for dark fields.
        paste(im, lockup, (96, 88 if h >= 900 else 64))
    else:
        paste(im, scale_to_height(load_lockup(), 132 if h >= 900 else 104), (96, 72 if h >= 900 else 52))
    d = ImageDraw.Draw(im)
    ink_text = MARK_DARK if light else WHITE
    mist_text = SLATE if light else MIST
    y = 280 if h >= 1000 else (230 if h >= 900 else 190)
    accent_rule(d, 96, y, 210)
    text(d, (96, y + 28), LEGAL, head(72 if h >= 900 else 58, "bold"), ink_text)
    text(d, (96, y + 118), TAGLINE, body(30 if h >= 900 else 24, "medium"), GOLD if not light else MARK_DARK)
    text(d, (96, h - 118), LICENCE, body(22, "medium"), mist_text)
    text(d, (96, h - 78), SITE, head(36, "semibold"), TEAL)
    im = finish(im, seed, light=light)
    save_png(im, name)
    svg_name = name.replace(".png", ".svg")
    mark_href = "../assets/mark-standing-dark.png" if light else "../assets/mark-standing-grey.png"
    lock_href = "../../assets/logo-mark-dark.png" if light else "../../assets/logo.png"
    lock_h = 118 if light else (132 if h >= 900 else 104)
    lock_w = int(round((396 if light else 1019) * lock_h / (376 if light else 430)))
    mw = int(round(mark_src.width * mark_h / mark_src.height))
    write_svg(
        svg_name,
        w,
        h,
        f'''  <rect width="{w}" height="{h}" fill="{"#FBFAF7" if light else "#07090D"}"/>
  <image xlink:href="{lock_href}" x="96" y="{88 if light else (72 if h >= 900 else 52)}" width="{lock_w}" height="{lock_h}" preserveAspectRatio="xMidYMid meet"/>
  <image xlink:href="{mark_href}" x="{w - mw - int(w * 0.07)}" y="{(h - mark_h) // 2}" width="{mw}" height="{mark_h}" preserveAspectRatio="xMidYMid meet"/>
  <rect x="96" y="{y}" width="210" height="4" fill="url(#rule)"/>
  <text x="96" y="{y + 88}" font-family="Barlow Condensed, sans-serif" font-size="{72 if h >= 900 else 58}" font-weight="700" fill="{"#1C1C1C" if light else "#FFFFFF"}">{svg_escape(LEGAL)}</text>
  <text x="96" y="{y + 148}" font-family="Inter, sans-serif" font-size="{30 if h >= 900 else 24}" font-weight="500" fill="{"#1C1C1C" if light else "#F0B429"}">{svg_escape(TAGLINE)}</text>
  <text x="96" y="{h - 96}" font-family="Inter, sans-serif" font-size="22" font-weight="500" fill="{"#243040" if light else "#D5DCE2"}">{svg_escape(LICENCE)}</text>
  <text x="96" y="{h - 48}" font-family="Barlow Condensed, sans-serif" font-size="36" font-weight="600" fill="#00C2A8">{svg_escape(SITE)}</text>''',
    )


def banner_google(name: str, w: int, h: int, seed: int) -> None:
    im = wash(w, h)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    draw_grid(d, w, h, max(48, w // 24), (*SLATE, 60))
    draw_rings(d, int(w * 0.86), int(h * 0.22), [int(h * 0.42), int(h * 0.58)], (*COBALT, 60))
    # diagonal cinematic slash
    d.polygon([(0, int(h * 0.18)), (w, int(h * 0.02)), (w, int(h * 0.08)), (0, int(h * 0.26))], fill=(*TEAL, 40))
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    lock_h = int(h * 0.28)
    lockup = scale_to_height(load_lockup(), lock_h)
    paste(im, lockup, ((w - lockup.width) // 2, int(h * 0.12)))
    d = ImageDraw.Draw(im)
    accent_rule(d, (w - 188) // 2, int(h * 0.48), 188)
    text(d, (w // 2, int(h * 0.54)), TAGLINE, body(max(18, int(h * 0.038)), "medium"), GOLD, anchor="mt")
    text(d, (w // 2, int(h * 0.68)), LICENCE, body(max(16, int(h * 0.032)), "medium"), MIST, anchor="mt")
    text(d, (w // 2, int(h * 0.78)), SITE, head(max(28, int(h * 0.055)), "semibold"), TEAL, anchor="mt")
    im = finish(im, seed)
    save_png(im, name)
    lw = int(round(1019 * lock_h / 430))
    write_svg(
        name.replace(".png", ".svg"),
        w,
        h,
        f'''  <rect width="{w}" height="{h}" fill="#07090D"/>
  <image xlink:href="../../assets/logo.png" x="{(w - lw) // 2}" y="{int(h * 0.12)}" width="{lw}" height="{lock_h}" preserveAspectRatio="xMidYMid meet"/>
  <rect x="{(w - 188) // 2}" y="{int(h * 0.48)}" width="188" height="4" fill="url(#rule)"/>
  <text x="{w // 2}" y="{int(h * 0.58)}" text-anchor="middle" font-family="Inter, sans-serif" font-size="{max(18, int(h * 0.038))}" font-weight="500" fill="#F0B429">{svg_escape(TAGLINE)}</text>
  <text x="{w // 2}" y="{int(h * 0.72)}" text-anchor="middle" font-family="Inter, sans-serif" font-size="{max(16, int(h * 0.032))}" font-weight="500" fill="#D5DCE2">{svg_escape(LICENCE)}</text>
  <text x="{w // 2}" y="{int(h * 0.84)}" text-anchor="middle" font-family="Barlow Condensed, sans-serif" font-size="{max(28, int(h * 0.055))}" font-weight="600" fill="#00C2A8">{svg_escape(SITE)}</text>''',
    )


def contact_sheet() -> None:
    files = sorted(PNG.glob("*.png"))
    thumbs = []
    for path in files:
        im = Image.open(path).convert("RGB")
        im.thumbnail((420, 280), Image.Resampling.LANCZOS)
        thumbs.append((path.stem, im))
    cols = 2
    rows = math.ceil(len(thumbs) / cols)
    pad = 28
    cell_w, cell_h = 460, 340
    sheet = Image.new("RGB", (pad + cols * cell_w, 110 + rows * cell_h), INK)
    d = ImageDraw.Draw(sheet)
    text(d, (pad, 28), LEGAL, head(36, "bold"), WHITE)
    text(d, (pad, 72), "Brand Vivid banners", body(20, "medium"), TEAL)
    for i, (label, thumb) in enumerate(thumbs):
        c, r = i % cols, i // cols
        x = pad + c * cell_w
        y = 110 + r * cell_h
        sheet.paste(thumb, (x, y))
        text(d, (x, y + thumb.height + 8), label, body(16, "medium"), GOLD)
    sheet.save(ROOT / "contact-sheet.png", "PNG", optimize=True)


def main() -> None:
    PNG.mkdir(parents=True, exist_ok=True)
    SVG.mkdir(parents=True, exist_ok=True)
    export_marks()
    banner_instagram_profile()
    banner_instagram_story()
    banner_instagram_feed()
    banner_web_hero("04-web-hero-1920x1080.png", 1920, 1080, 44, light=False)
    banner_web_hero("05-web-hero-1920x800.png", 1920, 800, 55, light=False)
    banner_web_hero("06-web-hero-light-1920x1080.png", 1920, 1080, 66, light=True)
    banner_google("07-google-cover-1080x608.png", 1080, 608, 77)
    banner_google("08-google-cover-2120x1192.png", 2120, 1192, 88)
    contact_sheet()
    for path in sorted(PNG.glob("*.png")):
        im = Image.open(path)
        print(f"{path.name} {im.size[0]}x{im.size[1]}")


if __name__ == "__main__":
    main()
