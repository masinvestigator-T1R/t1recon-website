#!/usr/bin/env python3
"""Render Brand Vivid commercials to MP4, covers, music, and a contact sheet."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine import GOLD, INK, MIST, TEAL, WHITE, body, head  # noqa: E402
from music import ROOTS, synth_bed, write_wav  # noqa: E402
from spots import SPOTS, render_frame  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FPS = 30


def encode_spot(spot: dict, width: int, height: int, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    frames = int(round(spot["duration"] * FPS))
    try:
        for i in range(frames):
            t = i / FPS
            cv = render_frame(spot, width, height, t)
            proc.stdin.write(cv.to_rgb_bytes())
            if i % 60 == 0:
                print(f"  {spot['num']} {width}x{height} frame {i}/{frames}", flush=True)
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        code = proc.wait()
        if code != 0:
            raise RuntimeError(f"ffmpeg failed ({code}): {err[-2000:]}")
    except Exception:
        proc.kill()
        raise


def extract_cover(mp4: Path, png: Path, t: float) -> None:
    png.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{t:.3f}",
            "-i",
            str(mp4),
            "-frames:v",
            "1",
            str(png),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def probe_duration(mp4: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(mp4),
        ],
        text=True,
    ).strip()
    return float(out)


def contact_sheet(covers: list[tuple[dict, Path]], dest: Path) -> None:
    cols, rows = 3, 3
    thumb_w, thumb_h = 360, 640
    pad = 28
    label_h = 54
    sheet_w = cols * thumb_w + (cols + 1) * pad
    sheet_h = 120 + rows * (thumb_h + label_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), INK)
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 28), "TIER 1 RECON CORP.", font=head(42, "bold"), fill=WHITE)
    draw.text((pad, 78), "Brand Vivid commercials  ·  cover frames  ·  @t1recon", font=body(22, "medium"), fill=TEAL)
    for i, (spot, path) in enumerate(covers):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + pad)
        y = 120 + pad + r * (thumb_h + label_h + pad)
        im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(36, 48, 64), width=2)
        draw.text((x, y + thumb_h + 10), f"{spot['num']}  {spot['title']}", font=head(24, "semibold"), fill=GOLD)
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest, "PNG")


def still_preview(spot: dict, t: float, dest: Path, width=1080, height=1920) -> None:
    cv = render_frame(spot, width, height, t)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cv.im.save(dest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--spot", default="")
    parser.add_argument("--aspect", choices=["9x16", "16x9", "both"], default="both")
    parser.add_argument("--skip-music", action="store_true")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()

    spots = SPOTS
    if args.spot:
        spots = [s for s in SPOTS if s["num"] == args.spot or s["slug"] == args.spot]
        if not spots:
            raise SystemExit(f"unknown spot {args.spot}")

    if args.preview:
        outdir = ROOT / "src" / "preview"
        for spot in spots:
            still_preview(spot, spot["cover_t"], outdir / f"{spot['num']}-{spot['slug']}-9x16.png", 1080, 1920)
            still_preview(spot, spot["cover_t"], outdir / f"{spot['num']}-{spot['slug']}-16x9.png", 1920, 1080)
            still_preview(spot, spot["duration"] - 2.0, outdir / f"{spot['num']}-{spot['slug']}-end.png", 1080, 1920)
            print("preview", spot["slug"])
        return

    jobs = []
    for spot in spots:
        stem = f"{spot['num']}-{spot['slug']}"
        if args.aspect in ("9x16", "both"):
            jobs.append((spot, 1080, 1920, ROOT / "reels" / f"{stem}.mp4"))
        if args.aspect in ("16x9", "both"):
            jobs.append((spot, 1920, 1080, ROOT / "web" / f"{stem}.mp4"))
        if not args.skip_music:
            wav = ROOT / "music" / f"{stem}.wav"
            write_wav(wav, synth_bed(spot["duration"], ROOTS[spot["num"]], spot["seed"]))

    workers = max(1, min(args.workers, len(jobs) or 1))
    print(f"encoding {len(jobs)} videos with {workers} workers", flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(encode_spot, spot, w, h, out): (spot, out) for spot, w, h, out in jobs}
        for fut in as_completed(futs):
            spot, out = futs[fut]
            fut.result()
            print("encoded", out.name, flush=True)

    meta = []
    covers = []
    for spot in spots:
        stem = f"{spot['num']}-{spot['slug']}"
        reel = ROOT / "reels" / f"{stem}.mp4"
        web = ROOT / "web" / f"{stem}.mp4"
        cover = ROOT / "covers" / f"{stem}.png"
        if reel.exists():
            extract_cover(reel, cover, spot["cover_t"])
            covers.append((spot, cover))
        entry = {
            "num": spot["num"],
            "slug": spot["slug"],
            "title": spot["title"],
            "duration_s": spot["duration"],
            "reel": str(reel.relative_to(ROOT)) if reel.exists() else None,
            "web": str(web.relative_to(ROOT)) if web.exists() else None,
            "cover": str(cover.relative_to(ROOT)) if cover.exists() else None,
            "music": f"music/{stem}.wav",
            "reel_duration": probe_duration(reel) if reel.exists() else None,
            "web_duration": probe_duration(web) if web.exists() else None,
        }
        meta.append(entry)
        print("done", stem, entry["reel_duration"], entry["web_duration"], flush=True)

    if len(covers) >= 6:
        contact_sheet(covers, ROOT / "contact-sheet.png")
    (ROOT / "src" / "render-meta.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
