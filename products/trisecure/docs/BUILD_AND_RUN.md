# TriSecure — build and run

Flagship defensive awareness trainer (fraud / phishing / social engineering recognition).

```bash
cd products/trisecure
python3 -m pip install -r requirements.txt
python3 -m app.main --cli --list
./tools/build.sh
```

Packages: `dist/release/TriSecure-linux-x86_64`, `TriSecure-cli-linux-x86_64`, `TriSecure-courseware.zip` → mirror to `/downloads/trisecure/`.
