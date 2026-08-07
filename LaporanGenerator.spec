# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for the Laporan Generator desktop app.
# Build with: ./build_app.sh  (generates app.icns, then runs PyInstaller)
from pathlib import Path

ROOT = Path(SPECPATH)

datas = [
    (str(ROOT / "templates"), "templates"),
    (str(ROOT / "src" / "resources"), "src/resources"),
]

a = Analysis(
    [str(ROOT / "src" / "main.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LaporanGenerator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="LaporanGenerator",
)

app = BUNDLE(
    coll,
    name="LaporanGenerator.app",
    icon=str(ROOT / "src" / "resources" / "app.icns"),
    bundle_identifier="id.laporangenerator.desktop",
    info_plist={
        "NSPrincipalClass": "NSApplication",
        "CFBundleDisplayName": "Laporan Generator",
        "CFBundleShortVersionString": "2.1.0",
        "CFBundleVersion": "2.1.0",
        "NSHumanReadableCopyright": "Instalasi Farmasi RSUD dr. Adhyatma, MPH",
        "NSHighResolutionCapable": True,
    },
)
