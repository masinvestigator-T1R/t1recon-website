# TriSecure — build and run

Installable preventative security scanner (GUI + CLI). Not a script pack.

## Build (Linux)

```bash
cd products/trisecure
./tools/build.sh
```

Packages: `dist/release/TriSecure-linux-x86_64`, `TriSecure-cli-linux-x86_64`, `INSTALL-linux.txt` → mirror to `/downloads/trisecure/`.

## Run from source (developers)

```bash
python3 -m app.main          # GUI
python3 -m app.main --cli    # headless demo scan
python3 -m app.main --cli --paid --out report.json
```

## Platforms

| Platform | Status |
|----------|--------|
| Linux x86_64 | Shipped (GUI + CLI binaries) |
| Windows | Planned installer |
| macOS | Planned installer |

## Product integrity

Customer-facing pages must describe this runnable program only — never scripts, snippets, or offline courseware as the product for sale.
