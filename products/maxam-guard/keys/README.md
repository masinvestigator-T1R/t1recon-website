# License keys (demo)

`license_private.pem` is **not** committed. Generate locally:

```bash
python3 tools/gen_keys.py --out-dir keys
# then update DEMO_PUBLIC_KEY_B64 in app/licensing/license_core.py
python3 tools/gen_license.py --private-key keys/license_private.pem --label "Demo" --out keys/demo_license.token
```

Rotate all keys before any real customer sales. Never ship the private key inside the desktop app.
