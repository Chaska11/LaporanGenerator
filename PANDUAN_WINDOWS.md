# Panduan Membangun & Menjalankan Aplikasi di Windows

Panduan ini untuk membangun aplikasi **Laporan Generator** di komputer Windows.

---

## 1. Prasyarat

Install di komputer yang dipakai untuk membangun aplikasi:

| Software | Keterangan |
|---|---|
| **Python 3.12** | Saat instalasi, centang **"Add Python to PATH"** |
| **LibreOffice** | Opsional, hanya dibutuhkan untuk fitur **Generate PDF** (DOCX tetap berfungsi tanpa ini) |

---

## 2. Ekstrak Arsip

1. Ekstrak `LaporanGenerator-windows-src.zip` ke folder mana pun, misalnya `C:\LaporanGenerator`.
2. Pastikan isinya seperti ini:

```
LaporanGenerator\
├── LaporanGenerator_win.spec
├── build_app.bat
├── requirements.txt
├── PANDUAN_WINDOWS.md
├── src\
└── templates\
```

3. Jika Windows memblokir file: klik kanan folder/file → **Properties** → centang **Unblock** (bila ada), lalu **OK**.

---

## 3. Membangun Aplikasi

1. Buka **Command Prompt** (ketik `cmd` di Start menu).
2. Pindah ke folder project:

```bat
cd C:\LaporanGenerator
```

3. Jalankan script build:

```bat
build_app.bat
```

Script otomatis:
- membuat virtual environment (`.venv`)
- memasang semua dependensi
- menjalankan PyInstaller

Proses pertama kali bisa memakan waktu beberapa menit.

---

## 4. Hasil Build

Setelah selesai, hasilnya berada di:

```
dist\LaporanGenerator\LaporanGenerator.exe
```

Jalankan dengan double-click `LaporanGenerator.exe`.

Database dibuat otomatis di `C:\Users\<nama>\laporan_generator\laporan_generator.db` pada peluncuran pertama.

---

## 5. Membagikan ke Komputer Lain

Untuk membagikan aplikasi ke komputer lain:

1. Zip **seluruh folder** `dist\LaporanGenerator` (jangan hanya file `.exe`-nya).
2. Kirim arsip tersebut ke komputer tujuan.
3. Di komputer tujuan, ekstrak lalu double-click `LaporanGenerator.exe`.

> Komputer tujuan **tidak perlu install Python** — semua dependency sudah terbungkus dalam folder.

> **Catatan PDF**: jika ingin fitur Generate PDF di komputer tujuan, komputer tujuan juga perlu **LibreOffice**.

---

## Troubleshooting

| Masalah | Solusi |
|---|---|
| `python` tidak dikenali | Python belum terpasang / tidak ada di PATH. Reinstall Python 3.12 dan centang "Add Python to PATH". |
| Build gagal saat install dependensi | Pastikan koneksi internet aktif; ulangi `build_app.bat`. |
| Aplikasi tidak mau dibuka | Pastikan seluruh folder `dist\LaporanGenerator` dibagikan, bukan hanya `.exe`. |
| Generate PDF gagal | Install **LibreOffice** dan jalankan ulang aplikasi. |
