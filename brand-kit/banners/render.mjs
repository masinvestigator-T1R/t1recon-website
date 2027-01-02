#!/usr/bin/env node
/**
 * Render TIER 1 RECON CORP. marketing banners to exact-size PNGs.
 * Requires Google Chrome / Chromium and puppeteer-core.
 *
 *   cd brand-kit/banners && npm install && node render.mjs
 */
import { createRequire } from "node:module";
import { mkdir, writeFile, readFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { existsSync } from "node:fs";

const require = createRequire(import.meta.url);
const __dirname = dirname(fileURLToPath(import.meta.url));
const SRC = join(__dirname, "src");
const OUT = __dirname;

const BANNERS = [
  { html: "01-linkedin-cover.html", png: "01-linkedin-company-cover-1584x396.png", w: 1584, h: 396 },
  { html: "02-x-header.html", png: "02-x-twitter-header-1500x500.png", w: 1500, h: 500 },
  { html: "03-facebook-cover.html", png: "03-facebook-cover-1640x624.png", w: 1640, h: 624 },
  { html: "04-website-hero.html", png: "04-website-hero-1920x600.png", w: 1920, h: 600 },
  { html: "05-youtube-channel-art.html", png: "05-youtube-channel-art-2560x1440.png", w: 2560, h: 1440 },
  { html: "06-email-signature.html", png: "06-email-signature-600x150.png", w: 600, h: 150 },
  { html: "07-google-business-cover.html", png: "07-google-business-cover-1080x608.png", w: 1080, h: 608 },
  { html: "08-corporate-surveillance.html", png: "08-corporate-surveillance-1200x628.png", w: 1200, h: 628 },
  { html: "09-skip-tracing.html", png: "09-skip-tracing-locates-1200x628.png", w: 1200, h: 628 },
  { html: "10-process-serving.html", png: "10-difficult-process-serving-1200x628.png", w: 1200, h: 628 },
];

function chromePath() {
  const candidates = [
    process.env.CHROME_PATH,
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ].filter(Boolean);
  for (const p of candidates) if (existsSync(p)) return p;
  throw new Error("Chrome/Chromium not found. Set CHROME_PATH.");
}

function pngSize(buf) {
  if (buf[0] !== 0x89 || buf.toString("ascii", 1, 4) !== "PNG") {
    throw new Error("Not a PNG");
  }
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

async function loadPuppeteer() {
  try {
    return require("puppeteer-core");
  } catch {
    const fallback = "/tmp/banner-tools/node_modules/puppeteer-core";
    return require(fallback);
  }
}

async function shoot(page, fileUrl, w, h, outPath) {
  await page.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
  await page.goto(fileUrl, { waitUntil: "networkidle0" });
  await page.evaluate(async () => {
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
  });
  await new Promise((r) => setTimeout(r, 150));
  await page.screenshot({
    path: outPath,
    type: "png",
    clip: { x: 0, y: 0, width: w, height: h },
    omitBackground: false,
  });
  const buf = await readFile(outPath);
  const size = pngSize(buf);
  if (size.w !== w || size.h !== h) {
    throw new Error(`${outPath} is ${size.w}x${size.h}, expected ${w}x${h}`);
  }
  console.log(`wrote ${outPath} (${w}x${h})`);
}

async function main() {
  const puppeteer = await loadPuppeteer();
  await mkdir(OUT, { recursive: true });
  const browser = await puppeteer.launch({
    executablePath: chromePath(),
    headless: "new",
    args: ["--no-sandbox", "--disable-gpu", "--font-render-hinting=none", "--hide-scrollbars"],
  });
  try {
    const page = await browser.newPage();
    for (const b of BANNERS) {
      const url = pathToFileURL(join(SRC, b.html)).href;
      await shoot(page, url, b.w, b.h, join(OUT, b.png));
    }
    const sheet = { html: "contact-sheet.html", png: "contact-sheet.png", w: 2400, h: 2720 };
    await shoot(
      page,
      pathToFileURL(join(SRC, sheet.html)).href,
      sheet.w,
      sheet.h,
      join(OUT, sheet.png)
    );
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
