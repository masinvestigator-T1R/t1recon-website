#!/usr/bin/env python3
"""Render marketing HTML to print PDFs and PNG previews."""
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PDF = ROOT / "pdf"
PNG = ROOT / "png"
CHROME = "/opt/google/chrome/chrome"
CHROME_PROFILE = "/tmp/chrome-mkt-profile"

JOBS = [
    {
        "html": SRC / "01-services-overview.html",
        "pdf": PDF / "01-services-overview.pdf",
        "png_prefix": PNG / "01-services-overview",
        "dpi": 140,
    },
    {
        "html": SRC / "02-trifold.html",
        "pdf": PDF / "02-trifold-brochure.pdf",
        "png_prefix": PNG / "02-trifold-brochure",
        "dpi": 130,
    },
    {
        "html": SRC / "03-referral.html",
        "pdf": PDF / "03-referral-one-pager.pdf",
        "png_prefix": PNG / "03-referral-one-pager",
        "dpi": 140,
    },
    {
        "html": SRC / "04-after-contact.html",
        "pdf": PDF / "04-after-contact.pdf",
        "png_prefix": PNG / "04-after-contact",
        "dpi": 140,
    },
    {
        "html": SRC / "06-business-card.html",
        "pdf": PDF / "06-business-card.pdf",
        "png_prefix": PNG / "06-business-card",
        "dpi": 220,
    },
    {
        "html": SRC / "07-brand-sheet.html",
        "pdf": PDF / "07-brand-sheet.pdf",
        "png_prefix": PNG / "07-brand-sheet",
        "dpi": 140,
    },
]


def chrome_pdf(html: Path, pdf: Path) -> None:
    pdf.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        CHROME,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--user-data-dir={CHROME_PROFILE}",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf}",
        html.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def pdf_to_png(pdf: Path, prefix: Path, dpi: int) -> list[Path]:
    prefix.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["pdftoppm", "-png", "-r", str(dpi), str(pdf), str(prefix)],
        check=True,
    )
    return sorted(prefix.parent.glob(prefix.name + "*.png"))


def chrome_screenshot(html: Path, out: Path, width: int, height: int, scale: float = 1) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        CHROME,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--user-data-dir={CHROME_PROFILE}",
        f"--force-device-scale-factor={scale}",
        f"--window-size={width},{height}",
        f"--screenshot={out}",
        html.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def render_social() -> None:
    """Screenshot each social tile by isolating it in a temporary HTML wrapper."""
    src = (SRC / "05-social.html").read_text()
    tiles = [
        ("sq-brand", 1080, 1080, "05-social-square-brand"),
        ("sq-services", 1080, 1080, "05-social-square-services"),
        ("sq-docs", 1080, 1080, "05-social-square-docs"),
        ("sq-contact", 1080, 1080, "05-social-square-contact"),
        ("st-brand", 1080, 1920, "05-social-story-brand"),
        ("st-services", 1080, 1920, "05-social-story-services"),
        ("st-docs", 1080, 1920, "05-social-story-docs"),
        ("st-contact", 1080, 1920, "05-social-story-contact"),
    ]
    tmp = SRC / "_social_tile.html"
    pngs: list[Path] = []
    for tile_id, w, h, name in tiles:
        wrapped = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="brand.css">
<style>
html,body{{margin:0;background:#07090D;width:{w}px;height:{h}px;overflow:hidden}}
.tile{{display:none !important}}
#{tile_id}{{display:block !important}}
</style></head><body>
{src.split("<body>",1)[1].rsplit("</body>",1)[0]}
</body></html>"""
        tmp.write_text(wrapped)
        out = PNG / f"{name}.png"
        chrome_screenshot(tmp, out, w, h, scale=1)
        pngs.append(out)
        time.sleep(0.15)
    tmp.unlink(missing_ok=True)

    # Combined social PDF: square pages then story pages, using PNG embeds for fidelity
    html = SRC / "_social_pdf.html"
    pages = []
    for tile_id, w, h, name in tiles:
        pages.append(
            f'<section style="width:{w}px;height:{h}px;page-break-after:always;margin:0">'
            f'<img src="../png/{name}.png" style="width:{w}px;height:{h}px"></section>'
        )
    html.write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>"
        "@page { margin: 0; }"
        "html,body{margin:0;padding:0;background:#000}"
        "img{display:block}"
        "</style></head><body>"
        + "\n".join(pages)
        + "</body></html>"
    )
    # Mixed page sizes: print each size separately then merge with pdfunite if available,
    # otherwise keep two PDFs plus a combined image-based PDF via Chrome (first size wins).
    # Build two PDFs and a combined preview sheet instead.
    sq_html = SRC / "_social_square_pdf.html"
    st_html = SRC / "_social_story_pdf.html"
    sq_pages = [
        f'<section style="width:1080px;height:1080px;page-break-after:always"><img src="../png/{n}.png" style="width:1080px;height:1080px"></section>'
        for _, w, h, n in tiles
        if w == 1080 and h == 1080
    ]
    st_pages = [
        f'<section style="width:1080px;height:1920px;page-break-after:always"><img src="../png/{n}.png" style="width:1080px;height:1920px"></section>'
        for _, w, h, n in tiles
        if h == 1920
    ]
    sq_html.write_text(
        "<!DOCTYPE html><html><head><style>@page{size:1080px 1080px;margin:0}html,body{margin:0}img{display:block}</style></head><body>"
        + "".join(sq_pages)
        + "</body></html>"
    )
    st_html.write_text(
        "<!DOCTYPE html><html><head><style>@page{size:1080px 1920px;margin:0}html,body{margin:0}img{display:block}</style></head><body>"
        + "".join(st_pages)
        + "</body></html>"
    )
    chrome_pdf(sq_html, PDF / "05-social-square.pdf")
    chrome_pdf(st_html, PDF / "05-social-story.pdf")
    sq_html.unlink(missing_ok=True)
    st_html.unlink(missing_ok=True)
    html.unlink(missing_ok=True)

    # Contact sheet previews
    sheet = SRC / "_social_sheet.html"
    imgs = "".join(
        f'<img src="../png/{n}.png" style="width:240px;height:auto;margin:8px;background:#000">'
        for *_, n in tiles
    )
    sheet.write_text(
        "<!DOCTYPE html><html><head><style>body{margin:0;background:#111;display:flex;flex-wrap:wrap;width:1100px}</style></head>"
        f"<body>{imgs}</body></html>"
    )
    chrome_screenshot(sheet, PNG / "05-social-contact-sheet.png", 1100, 1400, scale=1)
    sheet.unlink(missing_ok=True)


def main() -> None:
    PDF.mkdir(exist_ok=True)
    PNG.mkdir(exist_ok=True)
    for job in JOBS:
        print("PDF", job["pdf"].name)
        chrome_pdf(job["html"], job["pdf"])
        pngs = pdf_to_png(job["pdf"], job["png_prefix"], job["dpi"])
        print("  PNG", ", ".join(p.name for p in pngs))
    print("Social tiles")
    render_social()
    print("Presentation")
    pres_html = SRC / "08-presentation.html"
    pres_pdf = ROOT / "presentation" / "proposal-presentation.pdf"
    chrome_pdf(pres_html, pres_pdf)
    pdf_to_png(pres_pdf, ROOT / "presentation" / "slide", 120)
    print("done")


if __name__ == "__main__":
    main()
