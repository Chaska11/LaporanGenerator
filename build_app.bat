@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================
echo  Laporan Generator v2.2.0 - Windows Build
echo ============================================

if not exist ".venv\Scripts\python.exe" (
    echo Membuat virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Gagal membuat venv. Pastikan Python 3.12 terpasang dan ada di PATH.
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"

echo Memasang dependensi...
pip install -r requirements.txt -r requirements-dev.txt
if errorlevel 1 (
    echo Gagal memasang dependensi.
    exit /b 1
)

echo Menjalankan PyInstaller...
pyinstaller LaporanGenerator_win.spec --noconfirm
if errorlevel 1 (
    echo Build gagal.
    exit /b 1
)

echo.
echo Selesai! Aplikasi berada di: dist\LaporanGenerator\LaporanGenerator.exe
echo Bagikan seluruh folder dist\LaporanGenerator (zip) ke komputer tujuan.
echo Template bawaan (4): Laporan Kegiatan Farmasi + Surat Keterangan Tipe 2 ^& Tipe 3, dan Pengembangan Kompetensi.
endlocal
