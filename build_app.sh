#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

RESOURCES_DIR="src/resources"
ICON_ICO="$RESOURCES_DIR/app.ico"
ICON_ICNS="$RESOURCES_DIR/app.icns"

APP_VERSION="2.2.0"

echo "============================================"
echo "  Laporan Generator v$APP_VERSION — macOS Build"
echo "============================================"

# macOS .app bundles need .icns (not .ico). Regenerate it from app.ico
# whenever the .ico is newer than the existing .icns.
if [ ! -f "$ICON_ICNS" ] || [ "$ICON_ICO" -nt "$ICON_ICNS" ]; then
    echo "Membuat $ICON_ICNS dari $ICON_ICO ..."
    TMP_DIR="$(mktemp -d)"
    ICONSET="$TMP_DIR/AppIcon.iconset"
    mkdir -p "$ICONSET"

    sips -s format png "$ICON_ICO" --out "$TMP_DIR/base.png" >/dev/null 2>&1
    for size in 16 32 64 128 256 512 1024; do
        sips -z "$size" "$size" "$TMP_DIR/base.png" --out "$ICONSET/icon_${size}x${size}.png" >/dev/null 2>&1
    done
    sips -z 32 32 "$TMP_DIR/base.png" --out "$ICONSET/icon_16x16@2x.png" >/dev/null 2>&1
    sips -z 64 64 "$TMP_DIR/base.png" --out "$ICONSET/icon_32x32@2x.png" >/dev/null 2>&1
    sips -z 256 256 "$TMP_DIR/base.png" --out "$ICONSET/icon_128x128@2x.png" >/dev/null 2>&1
    sips -z 512 512 "$TMP_DIR/base.png" --out "$ICONSET/icon_256x256@2x.png" >/dev/null 2>&1
    sips -z 1024 1024 "$TMP_DIR/base.png" --out "$ICONSET/icon_512x512@2x.png" >/dev/null 2>&1

    iconutil -c icns "$ICONSET" -o "$ICON_ICNS"
    rm -rf "$TMP_DIR"
fi

if [ ! -x ".venv/bin/python" ]; then
    echo "Virtual environment .venv tidak ditemukan. Jalankan: python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt"
    exit 1
fi

.venv/bin/python -m PyInstaller LaporanGenerator.spec --noconfirm

echo
echo "Selesai. Aplikasi berada di: dist/LaporanGenerator.app"
echo "Template bawaan (3): Laporan Kegiatan Farmasi + Surat Keterangan Tipe 2 & Tipe 3."
