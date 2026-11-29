# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for TriSecure Assess (Linux build package in this environment).
# Windows/macOS builds use the same entry; see docs/CODE_SIGNING_AND_LICENSING.md

block_cipher = None

a = Analysis(
    ['app/main.py'],
    pathex=['.'],
    binaries=[],
    datas=[('app/resources', 'resources')],
    hiddenimports=[
        'app',
        'app.ui',
        'app.ui.main_window',
        'app.ui.theme',
        'app.scanner',
        'app.scanner.engine',
        'app.licensing',
        'app.licensing.license_core',
        'app.integrity',
        'app.integrity.verify',
        'cryptography',
        'cryptography.hazmat.primitives.asymmetric.ed25519',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Bytecode-only packaging of pure Python modules where practical
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TriSecureAssess',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
