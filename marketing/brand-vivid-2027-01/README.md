# TIER 1 RECON CORP. — Brand vivid 2027-01

Marketing set for TIER 1 RECON CORP. Live website pages are unchanged.

## Logo

Unchanged copies of the repository logos:

- `assets/logo.png` — lockup for dark fields
- `assets/logo-mark-dark.png` — mark for light fields
- `assets/favicon.png` — mark variant already in the repo

Do not recolour, crop or redraw these files. Place them with one size constraint only (`max-height` plus `width: auto`, `object-fit: contain`) so the native aspect ratio is preserved: `logo.png` is 1019×430 and `logo-mark-dark.png` is 396×376.

## Palette

| Name | Hex | Role |
| --- | --- | --- |
| Ink | `#07090D` | Primary dark field |
| Graphite | `#141A22` | Secondary dark |
| Slate | `#243040` | Rules and captions |
| Logo grey | `#6C6C6C` | Sampled from the lockup |
| Mark dark | `#1C1C1C` | Sampled from the dark mark |
| Mist | `#D5DCE2` | Text on dark fields |
| Paper | `#F3EFE6` | Warm light field |
| Ivory | `#FBFAF7` | Page ground |
| Signal teal | `#00C2A8` | Primary accent |
| Cobalt | `#1F6BFF` | Secondary accent |
| Ember | `#FF5A1F` | Energy accent |
| Gold | `#F0B429` | Highlight accent |

## Deliverables

Print PDFs are in `pdf/`. PNG previews are in `png/`. The presentation deck is `presentation/proposal-presentation.pdf`. The Instagram set for @t1recon is in `instagram/`. The Google Business Profile kit is in `google-business/`. The LinkedIn kit for Maxam Scott and the Company Page is in `linkedin/`.

Credential on the pieces: **Licensed PI Agency, Ontario PSISA Licence #30000595**. Contact is t1recon.com and info@t1recon.com. There is no street address and no phone number.

## Rebuild

```bash
python3 src/build.py
python3 instagram/src/build.py
python3 google-business/src/build.py
python3 linkedin/src/build.py
```

Requires Google Chrome and `pdftoppm`. The LinkedIn rebuild also needs Pillow.
