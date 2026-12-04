#!/usr/bin/env bash
# Menyiapkan folder build Windows (Laporan Generator v2.2.0): menyalin hanya
# file yang dibutuhkan untuk menjalankan build_app.bat di komputer Windows,
# lalu me-zip-nya.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

STAGE="$ROOT/windows_build/LaporanGenerator"
ZIP="$ROOT/windows_build/LaporanGenerator-windows-src.zip"

rm -rf "$ROOT/windows_build"
mkdir -p "$STAGE"

# File inti build
cp "$ROOT/LaporanGenerator_win.spec" "$STAGE/"
cp "$ROOT/build_app.bat" "$STAGE/"
cp "$ROOT/requirements.txt" "$STAGE/requirements.txt"
cp "$ROOT/requirements-dev.txt" "$STAGE/requirements-dev.txt"
cp "$ROOT/PANDUAN_WINDOWS.txt" "$STAGE/"

# Kode aplikasi (semua isi src/)
cp -R "$ROOT/src" "$STAGE/src"
find "$STAGE/src" -name "__pycache__" -type d -exec rm -rf {} +
find "$STAGE/src" -name ".DS_Store" -delete

# Template dokumen (dibundel saat build)
cp -R "$ROOT/templates" "$STAGE/templates"
find "$STAGE/templates" -name ".DS_Store" -delete

echo "Dibuat: $STAGE"
echo "Menghasilkan arsip zip..."

cd "$ROOT/windows_build"
zip -rq "$ZIP" LaporanGenerator

echo
echo "Selesai! Arsip Windows build siap:"
echo "  $ZIP"
echo
echo "Langkah di komputer Windows:"
echo "  1. Ekstrak LaporanGenerator-windows-src.zip"
echo "  2. Install Python 3.12 (centang 'Add to PATH')"
echo "  3. Install LibreOffice (opsional, untuk fitur PDF)"
echo "  4. Buka Command Prompt di folder LaporanGenerator, jalankan build_app.bat"
