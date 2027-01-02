# Brand Vivid commercials — TIER 1 RECON CORP.

Nine silent motion-graphics spots for Instagram Reels and t1recon.com. Picture files contain no music and no voiceover. Voiceover scripts are in `scripts/`. Separate synthesized music beds are in `music/`.

Legal name: **TIER 1 RECON CORP.**  
Handle: **@t1recon**  
Site: **t1recon.com**  
Email: **info@t1recon.com**  
Licence line on every end card: **Licensed PI Agency, Ontario PSISA Licence #30000595**

Contact on every piece is t1recon.com, info@t1recon.com, and @t1recon. No street address. No prices. No promised outcomes. All services are provided under a signed retainer agreement.

## Contact sheet

![Cover frames for all nine commercials](contact-sheet.png)

## Spots

| # | Spot | Duration | VO words | Target VO | Reels 9:16 | Website 16:9 | Cover | Script | Music |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | Brand intro | 24.0 s | 46 | 20.0 s | `reels/01-brand-intro.mp4` | `web/01-brand-intro.mp4` | `covers/01-brand-intro.png` | `scripts/01-brand-intro.md` | `music/01-brand-intro.wav` |
| 02 | Corporate and undercover surveillance | 24.0 s | 46 | 20.0 s | `reels/02-surveillance.mp4` | `web/02-surveillance.mp4` | `covers/02-surveillance.png` | `scripts/02-surveillance.md` | `music/02-surveillance.wav` |
| 03 | Court-ready documentation | 24.0 s | 46 | 20.0 s | `reels/03-court-ready-documentation.mp4` | `web/03-court-ready-documentation.mp4` | `covers/03-court-ready-documentation.png` | `scripts/03-court-ready-documentation.md` | `music/03-court-ready-documentation.wav` |
| 04 | Locates / skip tracing | 22.0 s | 41 | 18.0 s | `reels/04-locates-skip-tracing.mp4` | `web/04-locates-skip-tracing.mp4` | `covers/04-locates-skip-tracing.png` | `scripts/04-locates-skip-tracing.md` | `music/04-locates-skip-tracing.wav` |
| 05 | Process serving | 24.0 s | 46 | 20.0 s | `reels/05-process-serving.mp4` | `web/05-process-serving.mp4` | `covers/05-process-serving.png` | `scripts/05-process-serving.md` | `music/05-process-serving.wav` |
| 06 | Law firms and insurers | 24.0 s | 46 | 20.0 s | `reels/06-law-firms-insurers.mp4` | `web/06-law-firms-insurers.mp4` | `covers/06-law-firms-insurers.png` | `scripts/06-law-firms-insurers.md` | `music/06-law-firms-insurers.wav` |
| 07 | Drone services | 22.0 s | 41 | 18.0 s | `reels/07-drone-services.mp4` | `web/07-drone-services.mp4` | `covers/07-drone-services.png` | `scripts/07-drone-services.md` | `music/07-drone-services.wav` |
| 08 | How it works | 26.0 s | 51 | 22.0 s | `reels/08-how-it-works.mp4` | `web/08-how-it-works.mp4` | `covers/08-how-it-works.png` | `scripts/08-how-it-works.md` | `music/08-how-it-works.wav` |
| 09 | Confidential inquiry | 22.0 s | 41 | 18.0 s | `reels/09-confidential-inquiry.mp4` | `web/09-confidential-inquiry.mp4` | `covers/09-confidential-inquiry.png` | `scripts/09-confidential-inquiry.md` | `music/09-confidential-inquiry.wav` |

Voiceover pace is about 2.3 words per second. Each read starts after the opening logo beat and leaves a short hold on the end card.

## Delivery specs

| Cut | Size | Codec | Frame rate | Pixel format | Audio |
| --- | --- | --- | --- | --- | --- |
| Reels | 1080×1920 | H.264, CRF 23 | 30 fps | yuv420p | silent |
| Website | 1920×1080 | H.264, CRF 23 | 30 fps | yuv420p | silent |
| Cover | 1080×1920 PNG | — | — | — | — |
| Music bed | WAV 48 kHz 16-bit stereo | — | — | — | separate file |

Logos are composited at native aspect ratio: `logo.png` 1019×430 and `logo-mark-dark.png` 396×376.

## Rebuild

From `commercials/src`:

```bash
python3 render.py --workers 3
```

Preview stills only:

```bash
python3 render.py --preview
```

## Licences

See `LICENSES.md`. Picture is original motion graphics. Music beds are self-synthesized. Fonts are SIL Open Font License 1.1. No stock footage.
