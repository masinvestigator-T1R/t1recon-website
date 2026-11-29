# Maxam Guard — code signing, integrity, and licensing

This document describes how Maxam / Tier 1 Recon would ship paid downloads securely. **No vendor code-signing certificates are present in this repository or build environment.** Hooks and a demo self-signed path are implemented; production certs are applied outside this tree.

## Integrity (implemented)

At build time `tools/build_manifest.py` writes `app/resources/integrity.manifest.json` (SHA-256 of bundled assets).

At startup `IntegrityChecker` recomputes digests. A packaged binary that fails verification refuses to scan and asks the user to re-download from the official site.

## License tokens (implemented)

- Algorithm: Ed25519 over canonical JSON claims.
- Token format: `base64url(payload).base64url(signature)`.
- Claims: `product` (`maxam-guard`), `lid`, `label`, `iat`, `exp`, `seats`.
- App embeds **public** key only (`DEMO_PUBLIC_KEY_B64` in `app/licensing/license_core.py`).
- Private key lives only on the license issuance server (demo key under `keys/` is for evaluation — **rotate before any real sales**).
- Offline validation works without network. Optional online refresh is defined in the website API contract (`/api/v1/licenses/*`).

Issue a demo token:

```bash
python3 tools/gen_license.py --private-key keys/license_private.pem --label "Customer Name" --days 365
```

**Pricing is not embedded** in license claims, UI, or site copy — Maxam decides pricing separately.

## Windows Authenticode (production hook)

1. Obtain an Extended Validation (EV) or standard Authenticode certificate from a trusted CA (DigiCert, Sectigo, etc.) in Maxam’s legal entity name.
2. After PyInstaller produces `MaxamGuard.exe`, sign with `signtool`:

   ```bat
   signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a MaxamGuard.exe
   signtool verify /pa MaxamGuard.exe
   ```

3. Publish the signed EXE plus `SHA256SUMS.txt` to the download endpoint.
4. CI should fail the release job if `signtool verify` fails.

Demo / unsigned path in this repo: Linux one-file binaries under `dist/release/` and mirrored to `downloads/maxam-guard/`.

## Apple notarization (production hook)

1. Enroll in Apple Developer Program; create Developer ID Application certificate.
2. Build macOS app/binary (PyInstaller `--windowed` or `.app` bundle).
3. Sign:

   ```bash
   codesign --deep --force --options runtime --sign "Developer ID Application: …" MaxamGuard.app
   ```

4. Notarize with `notarytool`, staple the ticket, verify with `spctl -a -vv`.
5. Distribute the notarized DMG/ZIP via the same download portal.

## Obfuscation / packaging resistance

- PyInstaller packs bytecode into a one-file archive (PYZ); UPX enabled when available.
- Private signing material never ships in the client.
- Integrity manifest detects resource tampering.
- This is **tamper-resistant packaging for a paid consumer product**, not DRM that claims unbreakability. Honest disclosure: determined reverse engineers can still inspect binaries; the goal is to raise casual redistribution cost and detect modified bundles.

## Stub license server contract

See `/api/v1/licenses/README.md` and OpenAPI-shaped JSON under `/api/v1/`.
