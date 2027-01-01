# Licences — Brand Vivid commercials

These spots use original motion graphics only. There is no stock footage, no third-party video, no real people, no real case material, and no real licence plates.

## Picture

| Asset | Source | Licence |
| --- | --- | --- |
| Motion graphics, kinetic type, grain, grids, maps, lens and document motifs | Original work in `src/engine.py` and `src/spots.py` | Owned by TIER 1 RECON CORP. for this campaign |
| `logo.png` (1019×430) and `logo-mark-dark.png` (396×376) | Brand Vivid set, `marketing/brand-vivid-2027-01/assets/` | Agency brand marks, used at native aspect ratio |
| Barlow Condensed | The Barlow Project Authors | SIL Open Font License 1.1 (`src/fonts/OFL.txt`) |
| Inter | The Inter Project Authors | SIL Open Font License 1.1 (`src/fonts/Inter-OFL.txt`) |

## Music beds

Each `music/<NN-slug>.wav` file is **self-synthesized** by `src/music.py`. The beds are original sine drones, a slow amplitude pulse, low-pass filtered noise, and a quiet shimmer. No samples, loops, or third-party recordings were used.

| File | Duration | Root | Seed |
| --- | --- | --- | --- |
| `music/01-brand-intro.wav` | 24.0 s | 55.00 Hz | 11 |
| `music/02-surveillance.wav` | 24.0 s | 49.00 Hz | 22 |
| `music/03-court-ready-documentation.wav` | 24.0 s | 61.74 Hz | 33 |
| `music/04-locates-skip-tracing.wav` | 22.0 s | 46.25 Hz | 44 |
| `music/05-process-serving.wav` | 24.0 s | 51.91 Hz | 55 |
| `music/06-law-firms-insurers.wav` | 24.0 s | 58.27 Hz | 66 |
| `music/07-drone-services.wav` | 22.0 s | 41.20 Hz | 77 |
| `music/08-how-it-works.wav` | 26.0 s | 55.00 Hz | 88 |
| `music/09-confidential-inquiry.wav` | 22.0 s | 43.65 Hz | 99 |

Format: 48 kHz, 16-bit PCM, stereo. Peak is held near −15 dBFS so the bed can sit under a later voiceover.

These WAVs are original and may be used commercially with the matching picture. They are **not** mixed into the MP4s. The picture files are silent.

## Voiceover

No voiceover is rendered in this folder. Scripts in `scripts/` are written for a later ElevenLabs session.

## Stock footage

None used.
