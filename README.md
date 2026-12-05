# Laporan Generator

> **Versi 2.2.0** — Dashboard menampilkan pratinjau thumbnail tabel template (bawaan & impor), dengan preview besar lewat double-click.

Aplikasi desktop untuk mengotomatisasi pembuatan **Laporan Kegiatan Bulanan Farmasi** yang sebelumnya dibuat secara manual di Microsoft Word.

Aplikasi menyediakan input data (pegawai, penandatangan, hari libur, cuti, dan aktivitas harian), lalu menghasilkan dokumen **DOCX** dan **PDF** secara otomatis dari template Word resmi.

Dokumen siap diunggah ke aplikasi **SRIKANDI** untuk proses penomoran surat dan tanda tangan elektronik (TTE).

---

## Fitur Utama

- **Dashboard** — ringkasan data master, langkah penggunaan, dan **kartu template** (pratinjau header tabel) yang bisa dipilih/di-klik.
- **Settings** — kelola data master:
  - Pegawai (nama, NIP, pangkat, golongan, jabatan)
  - Penandatangan (nama, jabatan, pangkat, NIP)
  - Hari libur nasional/regional (dengan pemilihan tanggal fleksibel)
  - Cuti pegawai
  - Folder output default
  - Sel master **bisa diedit langsung** (double-click) untuk mengoreksi nama/jabatan yang keliru.
- **Input** — pilih periode laporan:
  - Bulan, tahun, dan triwulan (otomatis)
  - Nomor surat dan tanggal tanda tangan
  - Penandatangan dan pegawai yang direkap
  - **Template laporan** yang akan dipakai
- **Activity** — isi jumlah kegiatan harian per kategori:
  - Kalender bulanan dibuat otomatis (akhir pekan diberi warna)
  - Baris libur/cuti otomatis ditandai "LIBUR" / "CUTI BERSAMA"
  - Baris **TOTAL** dihitung langsung (live) per kategori
  - Validasi input: hanya bilangan bulat yang diterima
  - Navigasi antar sel dengan tombol panah
- **Preview** — lihat hasil sebelum disimpan:
  - Preview HTML dan preview PDF
  - Generate **DOCX** dan **PDF** tanpa membekukan aplikasi (berjalan asinkron)
  - Tombol "Buka Dokumen" untuk membuka hasil di aplikasi default
- **Multi-Template** — dukungan lebih dari satu template laporan:
  - **Empat template bawaan**: Laporan Kegiatan Farmasi (default), Surat Keterangan Tipe 2 (8 kolom), Surat Keterangan Tipe 3 (5 kolom), dan Laporan Kegiatan Farmasi + Pengembangan Kompetensi (7 kolom).
  - Pilih template di halaman **Dashboard** (kartu) atau **Input**
  - Impor template `.docx` kustom: tabel, kolom tanggal, baris data, dan **header grup** terdeteksi otomatis
  - Dialog import menyediakan **label kolom yang dapat diedit** (double-click) bila pemetaan tidak sesuai, plus pemetaan kolom → kategori
  - Setiap template dapat memiliki kolom kategori berbeda

---

## Teknologi

| Teknologi | Peran |
| --------- | ----- |
| Python 3.12 | Bahasa pemrograman |
| PySide6 | GUI (Qt) |
| SQLite + SQLAlchemy | Database lokal |
| python-docx | Membaca/menulis dokumen Word |
| LibreOffice (headless) | Konversi DOCX → PDF |
| PyInstaller | Membungkus aplikasi menjadi `.app` |

---

## Struktur Proyek

```
LaporanGenerator/
├── src/
│   ├── main.py                    # Entry point aplikasi
│   ├── database/                  # Koneksi & inisialisasi database
│   ├── models/                    # Model data (Pegawai, Libur, Cuti, dll.)
│   ├── services/                  # Business logic (planner, engine, generator, template registry)
│   ├── ui/
│   │   ├── main_window.py         # Kerangka utama aplikasi
│   │   ├── pages/                 # Halaman Dashboard, Settings, Input, Activity, Preview
│   │   ├── widgets/               # Komponen UI (header halaman, dll.)
│   │   ├── template_import_dialog.py
│   │   └── style.py               # Stylesheet (QSS)
│   └── utils/                     # Konstanta, resources, report state
├── templates/                     # Template Word resmi (dibundel saat build)
├── tests/                         # Unit test (pytest)
├── requirements.txt
└── build_app.sh                   # Skrip build .app untuk macOS
```

---

## Instalasi

1. Pastikan Python 3.12 terpasang.
2. Buat virtual environment dan pasang dependensi:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

3. (Opsional, untuk fitur PDF) Instal **LibreOffice**.

Untuk pengembangan/testing/build, pasang tambahan dev:

```bash
.venv/bin/pip install -r requirements-dev.txt
```

---

## Menjalankan Aplikasi (Mode Pengembangan)

```bash
.venv/bin/python src/main.py
```

Database dibuat otomatis di `~/.laporan_generator/laporan_generator.db` pada saat pertama kali aplikasi dijalankan. Pada peluncuran pertama, aplikasi mengisi **contoh data master** (1 pegawai, 1 penandatangan, 1 hari libur, dan 1 data cuti) agar aplikasi langsung bisa dicoba. Data contoh hanya diisi sekali; data yang dihapus pengguna tidak akan diisi ulang.

---

## Menjalankan Test

```bash
.venv/bin/python -m pytest tests/
```

Test konversi PDF (yang membutuhkan LibreOffice) hanya berjalan bila diaktifkan:

```bash
RUN_PDF_TESTS=1 .venv/bin/python -m pytest tests/
```

---

## Membangun Aplikasi macOS (.app)

```bash
./build_app.sh
```

Hasil build berada di `dist/LaporanGenerator.app`. Skrip juga membuat ikon `.icns` dari `.ico` bila diperlukan.

---

## Membangun Aplikasi Windows (.exe)

> PyInstaller tidak dapat cross-compile: build untuk Windows **harus dijalankan di komputer Windows**.

1. Salin folder project ke komputer Windows (buang `.venv`, `dist`, `build`, dan file `*.db`).
2. Install **Python 3.12** (centang "Add Python to PATH" saat instalasi).
3. (Opsional, untuk fitur PDF) Install **LibreOffice**.
4. Buka Command Prompt di folder project, lalu jalankan:

```bat
build_app.bat
```

Script otomatis membuat virtual environment, memasang dependensi, dan menjalankan PyInstaller.

Hasil build berada di `dist\LaporanGenerator\LaporanGenerator.exe`. Bagikan **seluruh folder** `dist\LaporanGenerator` (zip) ke komputer tujuan — folder tersebut sudah berisi semua dependency, tanpa perlu install Python di sana.

---

## Panduan Penggunaan

### 1. Siapkan Data Master (halaman Settings)

Isi data pegawai, penandatangan, hari libur, dan cuti. Data ini dipakai untuk membangun kalender dan mengisi identitas pada dokumen.

### 2. Pilih Periode & Data Laporan (halaman Input)

- Pilih bulan, tahun (triwulan dihitung otomatis).
- Pilih penandatangan dan pegawai yang aktivitasnya direkap.
- Isi nomor surat (jika sudah ada) dan tanggal TTD.
- Pilih **Template Laporan** yang akan digunakan.
- Klik **Buat Kalender** untuk membangun daftar tanggal periode terpilih.

### 3. Isi Aktivitas Harian (halaman Activity)

- Masukkan jumlah kegiatan per kategori untuk setiap tanggal.
- Baris akhir pekan diberi warna tersendiri; hari libur/cuti otomatis ditandai.
- Baris TOTAL dihitung otomatis.

### 4. Generate Dokumen (halaman Preview)

- Klik **Generate DOCX** atau **Generate PDF**.
- Pilih lokasi penyimpanan.
- Hasil dapat dilihat langsung di area preview dan dibuka lewat tombol **Buka Dokumen**.

---

## Multi-Template

Setiap template laporan bisa memiliki **kop surat** dan **kolom kategori kegiatan** yang berbeda.

- **Template bawaan** (4): Laporan Kegiatan Farmasi (default, 6 kolom), Surat Keterangan Tipe 2 (8 kolom), Surat Keterangan Tipe 3 (5 kolom), dan Laporan Kegiatan Farmasi + Pengembangan Kompetensi (7 kolom). Semuanya sudah dibundel dan tinggal dipilih.
- **Memilih template**: klik **kartu template** di halaman Dashboard (ada pratinjau header tabel + indikator "AKTIF"), atau pilih lewat dropdown di halaman Input. Pilihan tersimpan dan dipakai di seluruh aplikasi (UI Activity, preview, dan hasil DOCX/PDF mengikuti template yang aktif).
- **Mengimpor template kustom**: klik **Impor Template…** di Dashboard, pilih file `.docx`, lalu:
  1. Aplikasi mendeteksi otomatis tabel kegiatan, kolom tanggal, baris data, dan header grup.
  2. Muncul dialog untuk meninjau setiap kolom: pilih kategori kegiatan (atau "Jangan diimpor") dan **ubah "Label Tampilan"** bila nama hasil deteksi kurang pas.
  3. Template disimpan, diaktifkan, dan langsung tersedia sebagai kartu di Dashboard.
- Template impor disalin ke folder internal aplikasi (`~/.laporan_generator/templates`), sehingga file aslinya bebas dipindah atau dihapus.

---

## Placeholder pada Template Word

Template Word memakai placeholder berformat `${nama_placeholder}` yang diisi otomatis saat generate:

| Placeholder | Diisi dengan |
| ----------- | ------------ |
| `${bulan}` | Bulan laporan |
| `${tahun}` | Tahun laporan |
| `${triwulan}` | Triwulan (angka Romawi) |
| `${tanggal_ttd}` | Tanggal tanda tangan |
| `${nama_pegawai}` | Nama pegawai yang direkap |
| `${nip_pegawai}` | NIP pegawai |
| `${pangkat_pegawai}` | Pangkat pegawai |
| `${golongan_pegawai}` | Golongan pegawai |
| `${jabatan_pegawai}` | Jabatan pegawai |
| `${nama_penandatangan}` | Nama penandatangan |
| `${jabatan_penandatangan}` | Jabatan penandatangan |
| `${pangkat_penandatangan}` | Pangkat penandatangan |
| `${nip_penandatangan}` | NIP penandatangan |

Dua placeholder **sengaja dibiarkan** tidak diisi oleh aplikasi:

- `${nomor_naskah}` — nomor surat, diisi oleh proses penomoran di SRIKANDI
- `${ttd_pengirim}` — area tanda tangan elektronik, diisi oleh SRIKANDI

---

## Keterangan Tambahan

- **Generate PDF** membutuhkan LibreOffice yang terpasang. Tanpa LibreOffice, generate DOCX tetap berjalan tetapi PDF gagal (dengan pesan yang jelas). Jika LibreOffice terpasang di lokasi tidak standar, atur path-nya di halaman **Settings**.
- Database aplikasi bersifat lokal dan *single user*, tersimpan di `~/.laporan_generator/laporan_generator.db`. Salinan cadangan harian dibuat otomatis di `~/.laporan_generator/backups` (14 hari terakhir).
- Log aplikasi (termasuk detail error) tersimpan di `~/.laporan_generator/logs/laporan_generator.log`.
- Konversi DOCX → PDF tidak menggunakan otomatisasi Microsoft Word (menghindari prompt izin keamanan macOS); yang dipakai adalah LibreOffice headless.

---

## Lisensi

Proyek internal. Silakan sesuaikan sesuai kebijakan instansi.
