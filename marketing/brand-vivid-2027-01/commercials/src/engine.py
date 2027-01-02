#!/usr/bin/env python3
"""Cinematic motion-graphics engine for TIER 1 RECON CORP. commercials.

Logos are composited at native aspect ratio. No stock footage, people, or plates.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT.parent
ASSETS = BRAND / "assets"
FONTS = Path(__file__).resolve().parent / "fonts"

INK = (7, 9, 13)
GRAPHITE = (20, 26, 34)
SLATE = (36, 48, 64)
MIST = (213, 220, 226)
PAPER = (243, 239, 230)
IVORY = (251, 250, 247)
TEAL = (0, 194, 168)
COBALT = (31, 107, 255)
EMBER = (255, 90, 31)
GOLD = (240, 180, 41)
WHITE = (255, 255, 255)
LOGO_GREY = (108, 108, 108)

LICENCE = "Licensed PI Agency, Ontario PSISA Licence #30000595"
LEGAL = "TIER 1 RECON CORP."
HANDLE = "@t1recon"
SITE = "t1recon.com"
EMAIL = "info@t1recon.com"


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else b if x > b else x


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def ease_out_quart(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 4


def fade_window(t: float, start: float, hold: float, fade_in: float = 0.45, fade_out: float = 0.4) -> float:
    if t < start:
        return 0.0
    if t < start + fade_in:
        return ease_out((t - start) / fade_in)
    if t < start + fade_in + hold:
        return 1.0
    if t < start + fade_in + hold + fade_out:
        return 1.0 - ease_in_out((t - start - fade_in - hold) / fade_out)
    return 0.0


def mix(c1, c2, t: float):
    t = clamp(t)
    return tuple(int(round(lerp(a, b, t))) for a, b in zip(c1, c2))


@lru_cache(maxsize=64)
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONTS / name
    return ImageFont.truetype(str(path), size)


def head(size: int, weight: str = "extrabold") -> ImageFont.FreeTypeFont:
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


@lru_cache(maxsize=8)
def load_logo(kind: str) -> Image.Image:
    name = "logo.png" if kind == "lockup" else "logo-mark-dark.png"
    return Image.open(ASSETS / name).convert("RGBA")


def scale_logo(kind: str, max_h: int) -> Image.Image:
    src = load_logo(kind)
    h = max(1, int(max_h))
    w = max(1, int(round(src.width * (h / src.height))))
    return src.resize((w, h), Image.Resampling.LANCZOS)


class Canvas:
    def __init__(self, width: int, height: int, duration: float, seed: int = 1):
        self.w = width
        self.h = height
        self.duration = duration
        self.portrait = height > width
        self.im = Image.new("RGB", (width, height), INK)
        self.draw = ImageDraw.Draw(self.im, "RGBA")
        self.seed = seed
        self._vignette = None
        self._logo_lockup = scale_logo("lockup", 132 if self.portrait else 108)
        self._logo_lockup_end = scale_logo("lockup", 168 if self.portrait else 140)
        self.safe_top = 236 if self.portrait else 150
        self.safe_bot = 280 if self.portrait else 64
        self.pad_x = 84 if self.portrait else 96
        self.logo_y = 96 if self.portrait else 28
        self.hud_y = 42 if self.portrait else 8

    def reset(self, color=INK) -> None:
        self.im = Image.new("RGB", (self.w, self.h), color)
        self.draw = ImageDraw.Draw(self.im, "RGBA")

    def background_wash(self, t: float, accent=TEAL) -> None:
        arr = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        arr[:, :] = INK
        yy = np.linspace(0, 1, self.h, dtype=np.float32)[:, None]
        xx = np.linspace(0, 1, self.w, dtype=np.float32)[None, :]
        drift = 0.08 * math.sin(t * 0.35)
        glow = np.clip(1.0 - ((xx - 0.78 - drift) ** 2 * 2.4 + (yy - 0.18) ** 2 * 3.2), 0, 1)
        glow2 = np.clip(1.0 - ((xx - 0.12) ** 2 * 3.0 + (yy - 0.86 + drift) ** 2 * 2.2), 0, 1)
        for i, ch in enumerate(accent):
            arr[:, :, i] = np.clip(arr[:, :, i] + glow * (ch * 0.10) + glow2 * (COBALT[i] * 0.07), 0, 255)
        self.im = Image.fromarray(arr, "RGB")
        self.draw = ImageDraw.Draw(self.im, "RGBA")

    def grid(self, t: float, spacing: int = 72, alpha: int = 28, speed: float = 18.0) -> None:
        ox = int((t * speed) % spacing)
        oy = int((t * speed * 0.55) % spacing)
        col = (*SLATE, alpha)
        for x in range(-spacing + ox, self.w + spacing, spacing):
            self.draw.line([(x, 0), (x, self.h)], fill=col, width=1)
        for y in range(-spacing + oy, self.h + spacing, spacing):
            self.draw.line([(0, y), (self.w, y)], fill=col, width=1)

    def perspective_grid(self, t: float, horizon: float | None = None) -> None:
        hz = int(self.h * (horizon if horizon is not None else (0.46 if self.portrait else 0.62)))
        vanish_x = self.w * 0.5 + 40 * math.sin(t * 0.2)
        col = (*TEAL, 38)
        for i in range(-10, 11):
            x = self.w * 0.5 + i * (self.w * 0.09)
            self.draw.line([(vanish_x, hz), (x, self.h + 40)], fill=col, width=1)
        for i in range(1, 14):
            p = i / 14
            y = hz + (self.h - hz) * (p ** 1.35)
            y += (t * 28) % 18
            if y < self.h:
                self.draw.line([(0, y), (self.w, y)], fill=(*COBALT, 26), width=1)

    def rings(self, t: float, cx: float | None = None, cy: float | None = None, scale: float = 1.0) -> None:
        cx = self.w * (0.86 if self.portrait else 0.82) if cx is None else cx
        cy = self.h * (0.78 if self.portrait else 0.72) if cy is None else cy
        rot = t * 8
        radii = [210, 148, 92] if self.portrait else [180, 126, 78]
        colors = [(*TEAL, 70), (*COBALT, 64), (*EMBER, 40)]
        for r, col in zip(radii, colors):
            rr = r * scale
            box = [cx - rr, cy - rr, cx + rr, cy + rr]
            self.draw.ellipse(box, outline=col, width=2)
        # rotating ticks
        for i in range(12):
            ang = math.radians(rot + i * 30)
            r0 = 168 * scale
            r1 = 188 * scale
            x0 = cx + math.cos(ang) * r0
            y0 = cy + math.sin(ang) * r0
            x1 = cx + math.cos(ang) * r1
            y1 = cy + math.sin(ang) * r1
            self.draw.line([(x0, y0), (x1, y1)], fill=(*TEAL, 90), width=2)

    def triangle(self, t: float) -> None:
        drift = 18 * math.sin(t * 0.4)
        if self.portrait:
            pts = [
                (self.w + 40, 220 + drift),
                (self.w - 420, 220 + drift),
                (self.w - 190, 620 + drift),
            ]
        else:
            pts = [
                (self.w + 20, 80 + drift),
                (self.w - 460, 80 + drift),
                (self.w - 210, 430 + drift),
            ]
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.polygon(pts, fill=(*TEAL, 28))
        od.polygon(
            [(pts[0][0] - 18, pts[0][1] + 18), (pts[1][0] + 30, pts[1][1] + 18), (pts[2][0], pts[2][1] - 10)],
            fill=(*COBALT, 16),
        )
        self.im = Image.alpha_composite(self.im.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.im, "RGBA")

    def lens(self, t: float, cx: float | None = None, cy: float | None = None) -> None:
        cx = self.w * 0.5 if cx is None else cx
        cy = self.h * (0.46 if self.portrait else 0.5) if cy is None else cy
        iris = 0.72 + 0.06 * math.sin(t * 0.7)
        max_r = min(self.w, self.h) * 0.42 * iris
        for i, rmul in enumerate((1.0, 0.78, 0.52, 0.28)):
            r = max_r * rmul
            col = (*TEAL, 50) if i % 2 == 0 else (*COBALT, 42)
            self.draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=2)
        # crosshair
        gap = 18
        arm = 46
        self.draw.line([(cx - arm, cy), (cx - gap, cy)], fill=(*GOLD, 140), width=2)
        self.draw.line([(cx + gap, cy), (cx + arm, cy)], fill=(*GOLD, 140), width=2)
        self.draw.line([(cx, cy - arm), (cx, cy - gap)], fill=(*GOLD, 140), width=2)
        self.draw.line([(cx, cy + gap), (cx, cy + arm)], fill=(*GOLD, 140), width=2)
        # scan line
        scan_y = cy - max_r + ((t * 90) % (max_r * 2))
        self.draw.line([(cx - max_r, scan_y), (cx + max_r, scan_y)], fill=(*TEAL, 70), width=2)

    def map_nodes(self, t: float) -> None:
        rng = np.random.default_rng(self.seed + 11)
        nodes = []
        count = 9 if self.portrait else 11
        for i in range(count):
            x = 80 + rng.random() * (self.w - 160)
            y = self.safe_top + 80 + rng.random() * (self.h - self.safe_top - self.safe_bot - 160)
            nodes.append((x, y))
        for i, (x, y) in enumerate(nodes):
            pulse = 0.5 + 0.5 * math.sin(t * 1.6 + i)
            r = 7 + 4 * pulse
            self.draw.ellipse([x - r, y - r, x + r, y + r], outline=(*TEAL, 200), width=2)
            self.draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(*TEAL, 180))
            if i:
                x0, y0 = nodes[i - 1]
                self.draw.line([(x0, y0), (x, y)], fill=(*COBALT, 90), width=1)
        # search ring
        sx, sy = nodes[int(t * 0.35) % len(nodes)]
        rr = 18 + (t * 40) % 70
        self.draw.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], outline=(*GOLD, 90), width=2)

    def document_stack(self, t: float) -> None:
        base_x = self.w * (0.68 if not self.portrait else 0.52)
        base_y = self.h * (0.30 if not self.portrait else 0.62)
        for i in range(4):
            ox = i * 16 + 6 * math.sin(t * 0.8 + i)
            oy = -i * 14
            w, h = (280, 360) if self.portrait else (240, 300)
            x0 = base_x + ox
            y0 = base_y + oy
            self.draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=8, outline=(*MIST, 70), width=2)
            for ln in range(6):
                yy = y0 + 48 + ln * 28
                self.draw.line([(x0 + 28, yy), (x0 + w - 36 - ln * 8, yy)], fill=(*SLATE, 160), width=3)
        # hash ticks
        hx = self.pad_x
        hy = self.h * (0.78 if self.portrait else 0.78)
        chars = "A1F09C3E77B2D4"
        fnt = body(18, "medium")
        shown = int((t * 10) % (len(chars) + 4))
        self.draw.text((hx, hy), "SHA-256  " + chars[:shown], font=fnt, fill=(*TEAL, 200))

    def altitude_ladder(self, t: float) -> None:
        x = self.w - self.pad_x - 40
        top = self.safe_top + 40
        bot = self.h - self.safe_bot - 40
        self.draw.line([(x, top), (x, bot)], fill=(*MIST, 80), width=2)
        for i in range(9):
            y = top + (bot - top) * i / 8
            self.draw.line([(x - 16, y), (x, y)], fill=(*TEAL, 140), width=2)
        marker = top + ((t * 36) % (bot - top))
        self.draw.polygon([(x - 28, marker), (x - 10, marker - 8), (x - 10, marker + 8)], fill=(*GOLD, 200))
        # horizon
        hy = self.h * 0.52 + 10 * math.sin(t * 0.5)
        self.draw.line([(self.pad_x, hy), (self.w - self.pad_x, hy)], fill=(*COBALT, 70), width=2)

    def hud_timecode(self, t: float, alpha: float = 1.0) -> None:
        if alpha <= 0:
            return
        frames = int(t * 30)
        ff = frames % 30
        ss = (frames // 30) % 60
        mm = (frames // 1800) % 60
        label = f"TIMECODE  {mm:02d}:{ss:02d}:{ff:02d}"
        fnt = body(20 if self.portrait else 18, "medium")
        y = self.hud_y
        a = int(180 * alpha)
        rec_x = self.w - self.pad_x - 70
        # 16:9 lockup sits under the left HUD, so keep the timecode on the right.
        x = self.pad_x if self.portrait else rec_x - 250
        self.draw.text((x, y), label, font=fnt, fill=(*TEAL, a))
        blink = 1.0 if int(t * 2) % 2 == 0 else 0.35
        self.draw.ellipse([rec_x, y + 4, rec_x + 12, y + 16], fill=(*EMBER, int(200 * blink * alpha)))
        self.draw.text((rec_x + 18, y), "GFX", font=fnt, fill=(*MIST, a))

    def light_sweep(self, t: float, period: float = 5.5) -> None:
        p = (t % period) / period
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        x = lerp(-self.w * 0.4, self.w * 1.2, ease_in_out(p) if p < 1 else 1)
        width = 180
        for i in range(0, width, 2):
            a = int(42 * math.sin(math.pi * i / width))
            od.line([(x + i, 0), (x + i - self.h * 0.18, self.h)], fill=(255, 255, 255, a), width=2)
        self.im = Image.alpha_composite(self.im.convert("RGBA"), overlay).convert("RGB")
        self.draw = ImageDraw.Draw(self.im, "RGBA")

    def bar(self, x: int, y: int, progress: float = 1.0, width: int = 168) -> None:
        progress = clamp(progress)
        w = int(width * progress)
        if w <= 0:
            return
        for i in range(w):
            t = i / max(1, width - 1)
            if t < 0.5:
                col = mix(TEAL, COBALT, t / 0.5)
            else:
                col = mix(COBALT, EMBER, (t - 0.5) / 0.5)
            self.draw.line([(x + i, y), (x + i, y + 8)], fill=col, width=1)

    def paste_logo(self, kind: str, x: int, y: int, max_h: int, alpha: float = 1.0) -> tuple[int, int]:
        logo = scale_logo(kind, max_h)
        if alpha < 1:
            logo = logo.copy()
            a = logo.split()[-1].point(lambda p: int(p * clamp(alpha)))
            logo.putalpha(a)
        self.im.paste(logo, (int(x), int(y)), logo)
        self.draw = ImageDraw.Draw(self.im, "RGBA")
        return logo.size

    def text(self, xy, text, font, fill, alpha: float = 1.0, anchor: str = "lt") -> None:
        if alpha <= 0:
            return
        if len(fill) == 3:
            fill = (*fill, int(255 * clamp(alpha)))
        else:
            fill = (*fill[:3], int(fill[3] * clamp(alpha)))
        self.draw.text(xy, text, font=font, fill=fill, anchor=anchor)

    def kinetic_lines(
        self,
        lines: list[str],
        x: int,
        y: int,
        size: int,
        t: float,
        start: float,
        fill=WHITE,
        stagger: float = 0.12,
        leading: float = 0.92,
        tracking_hold: float = 8.0,
    ) -> int:
        fnt = head(size, "extrabold")
        line_h = int(size * leading)
        for i, line in enumerate(lines):
            local = t - start - i * stagger
            a = ease_out_quart(local / 0.5)
            if a <= 0:
                continue
            yy = y + i * line_h + int((1 - a) * 36)
            self.text((x, yy), line, fnt, fill, alpha=a)
        return y + len(lines) * line_h

    def wrap_body(self, text: str, fnt, max_w: int) -> list[str]:
        words = text.split()
        lines: list[str] = []
        cur = ""
        dummy = ImageDraw.Draw(Image.new("RGB", (4, 4)))
        for word in words:
            trial = word if not cur else cur + " " + word
            if dummy.textlength(trial, font=fnt) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def end_card(self, t: float, start: float) -> None:
        local = t - start
        a = ease_out(local / 0.55)
        self.reset(INK)
        self.background_wash(t)
        self.grid(t, alpha=22)
        self.rings(t, cx=self.w * 0.5, cy=self.h * (0.30 if self.portrait else 0.28), scale=0.85)
        logo = self._logo_lockup_end
        lx = (self.w - logo.width) // 2
        ly = int(self.h * (0.22 if self.portrait else 0.14))
        self.paste_logo("lockup", lx, ly, logo.height, alpha=a)
        bar_w = 188
        self.bar((self.w - bar_w) // 2, ly + logo.height + 28, progress=a, width=bar_w)
        cy = ly + logo.height + 64
        self.text((self.w // 2, cy), LEGAL, head(54 if self.portrait else 48, "bold"), WHITE, alpha=a, anchor="mt")
        self.text(
            (self.w // 2, cy + 70),
            LICENCE,
            body(26 if self.portrait else 24, "medium"),
            MIST,
            alpha=a,
            anchor="mt",
        )
        self.text((self.w // 2, cy + 122), SITE, head(40, "semibold"), TEAL, alpha=a, anchor="mt")
        self.text((self.w // 2, cy + 176), HANDLE, head(36, "semibold"), GOLD, alpha=a, anchor="mt")
        self.text(
            (self.w // 2, self.h - (self.safe_bot - 40 if self.portrait else 48)),
            "All services are provided under a signed retainer agreement.",
            body(22 if self.portrait else 20, "regular"),
            MIST,
            alpha=a * 0.9,
            anchor="mt",
        )

    def vignette(self) -> None:
        if self._vignette is None:
            yy, xx = np.ogrid[: self.h, : self.w]
            cy, cx = self.h / 2, self.w / 2
            ny = (yy - cy) / (self.h * 0.62)
            nx = (xx - cx) / (self.w * 0.62)
            r = np.sqrt(nx * nx + ny * ny)
            vig = np.clip((r - 0.35) / 0.85, 0, 1) ** 1.35
            self._vignette = vig.astype(np.float32)
        arr = np.asarray(self.im).astype(np.float32)
        arr *= 1.0 - 0.42 * self._vignette[:, :, None]
        self.im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        self.draw = ImageDraw.Draw(self.im, "RGBA")

    def grain(self, t: float, amount: int = 7) -> None:
        rng = np.random.default_rng(self.seed * 10007 + int(t * 30))
        noise = rng.integers(-amount, amount + 1, (self.h, self.w, 1), dtype=np.int16)
        arr = np.asarray(self.im).astype(np.int16) + noise
        self.im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        self.draw = ImageDraw.Draw(self.im, "RGBA")

    def finish(self, t: float) -> None:
        if self._vignette is None:
            yy, xx = np.ogrid[: self.h, : self.w]
            cy, cx = self.h / 2, self.w / 2
            ny = (yy - cy) / (self.h * 0.62)
            nx = (xx - cx) / (self.w * 0.62)
            r = np.sqrt(nx * nx + ny * ny)
            vig = np.clip((r - 0.35) / 0.85, 0, 1) ** 1.35
            self._vignette = vig.astype(np.float32)
        rng = np.random.default_rng(self.seed * 10007 + int(t * 30))
        noise = rng.integers(-7, 8, (self.h, self.w, 1), dtype=np.int16)
        arr = np.asarray(self.im).astype(np.float32)
        arr *= 1.0 - 0.42 * self._vignette[:, :, None]
        arr += noise
        self.im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        self.draw = ImageDraw.Draw(self.im, "RGBA")

    def to_rgb_bytes(self) -> bytes:
        return self.im.tobytes()
