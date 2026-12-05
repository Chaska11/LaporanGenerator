# PROJECT_CONTEXT.md

## Project

**Nama:** Laporan Generator

Desktop application untuk mengotomatisasi pembuatan laporan kegiatan bulanan yang sebelumnya dibuat secara manual.

Output dokumen:

* DOCX
* PDF

Dokumen akan diunggah ke aplikasi **SRIKANDI** untuk proses penomoran surat dan tanda tangan elektronik.

Nomor surat dan area tanda tangan tetap menggunakan placeholder pada template Word.

---

# Tech Stack

* Python 3.12
* PySide6
* SQLite
* SQLAlchemy
* python-docx
* Git
* VS Code
* macOS

---

# Development Principles

Selalu gunakan:

* KISS
* DRY
* YAGNI

Target aplikasi:

* Desktop
* Offline
* Single User
* Mudah dipelihara
* Tidak melakukan over-engineering
* Tidak menambahkan fitur di luar requirement

---

# Documentation Status

Seluruh dokumentasi telah selesai dan menjadi **Baseline v1.0**.

Dokumen meliputi:

* Project Overview
* SRS
* UI Specification
* Database Design
* Placeholder Specification
* Workflow
* Error Handling
* Coding Standard
* Architecture
* Template Specification
* Sprint Backlog

Dokumentasi tidak boleh diubah tanpa persetujuan.

---

# Development Workflow

### ChatGPT

* Technical Lead
* Software Architect
* Project Manager
* Code Reviewer

### Claude Web

* Software Engineer
* Implementasi kode

### Developer

* Menjalankan aplikasi
* Testing
* Git Commit

Workflow:

1. ChatGPT membuat task sprint.
2. Claude Web membuat implementasi.
3. Kode direview oleh ChatGPT.
4. Developer mengintegrasikan ke project.
5. Testing aplikasi.
6. Git Commit setelah lolos review.

---

# Current Progress

## Versi Aplikasi

* **v2.2.0** — Dashboard menampilkan thumbnail tabel template (bawaan & impor) dengan preview besar via double-click; nilai versi ditetapkan di `src/utils/constants.py` (`APP_VERSION`) dan ditampilkan pada judul jendela serta metadata bundle macOS.

## Fitur yang Sudah Selesai

Seluruh fitur inti aplikasi telah diimplementasikan dan diuji.

* **Application Shell** — MainWindow, Sidebar Navigation, Status Bar, QStackedWidget (halaman: Dashboard, Settings, Input, Activity, Preview).
* **Dashboard** — kartu template dengan thumbnail tabel asli (bawaan & impor), preview besar via double-click, indikator AKTIF, ringkasan data master, dan langkah penggunaan.
* **Settings** — data master pegawai, penandatangan, hari libur, dan cuti (dengan dedupe tanggal); default folder output; **sel master dapat diedit langsung** (double-click).
* **Input** — pemilihan periode (bulan/tahun/triwulan), penandatangan, pegawai yang direkap, nomor surat & tanggal TTD, folder output, dan pemilihan template laporan.
* **Activity** — kalender bulanan otomatis; isi jumlah kegiatan harian per kategori; baris libur/cuti ditandai (merge + warna); baris TOTAL live; validasi input (hanya bilangan bulat).
* **Preview** — preview HTML dan PDF; generate DOCX/PDF berjalan asinkron (worker thread) agar UI tetap responsif.
* **DOCX Generator** — placeholder `${bulan}`, `${nama_pegawai}`, dll. diisi otomatis; placeholder `${nomor_naskah}` dan `${ttd_pengirim}` dibiarkan untuk proses penomoran & TTE di SRIKANDI.
* **PDF Generator** — konversi via LibreOffice headless.
* **Multi-Template** — 4 template bawaan (Laporan Kegiatan Farmasi, Surat Keterangan Tipe 2, Surat Keterangan Tipe 3, Laporan Kegiatan Farmasi + Pengembangan Kompetensi); pemilihan via kartu di Dashboard; impor template `.docx` kustom (deteksi otomatis tabel/layout + header grup + dialog pemetaan kolom kategori dengan **label tampilan yang dapat diedit**).
* **Ketahanan data (v2.1.x)** — template impor disalin ke `~/.laporan_generator/templates` (file asli pengguna tidak tersentuh); backup database harian otomatis + kerangka migrasi skema (`PRAGMA user_version`); logging ke file rotasi + crash handler global.

## Commit Terakhir

* `test: bersihkan salinan template bawaan agar tidak mencemari repo; hapus artefak terkomit`

---

# Current Sprint

Semua task sprint sebelumnya telah selesai.

Task berikutnya: *dapat ditentukan oleh Technical Lead* (misalnya penyempurnaan UX, penyesuaian template laporan, atau integrasi lanjutan dengan SRIKANDI).

---

# Coding Guidelines

* Satu sprint dikerjakan bertahap.
* Satu perubahan kecil setiap task.
* Selalu review sebelum merge ke project.
* Commit hanya setelah:

  * Implementasi selesai.
  * Testing berhasil.
  * Review disetujui.

---

# Architecture Decisions

* Menggunakan `QStackedWidget` untuk navigasi halaman.
* Seluruh navigasi dipusatkan melalui method `_show_page()`.
* Status Bar selalu merepresentasikan halaman atau status aplikasi yang sedang aktif.
* Styling (QSS) dikerjakan pada sprint khusus.
* Business Logic dipisahkan dari UI.
* Database dibuat setelah struktur UI utama selesai.
* Hindari helper, router, manager, factory, atau abstraction yang belum diperlukan.

---

# Target Jangka Pendek

Sudah selesai:

* Database (SQLite + SQLAlchemy)
* Business Logic (ActivityPlanner, HolidayEngine, LeaveEngine, SummaryCalculator)
* DOCX Generator
* PDF Generator
* Integrasi Placeholder
* Multi-Template (registry, pemilihan, dan impor template kustom)

Sisa (bergantung pada proses di luar aplikasi):

* Integrasi SRIKANDI — penomoran surat & tanda tangan elektronik menggunakan placeholder `${nomor_naskah}` dan `${ttd_pengirim}` pada template Word.
