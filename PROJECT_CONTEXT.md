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

## Sprint 1

Selesai:

* Git Repository
* Branch main
* Virtual Environment
* Struktur Folder
* requirements.txt
* PySide6
* SQLAlchemy
* python-docx
* Main Window

---

## Sprint 1.2

Selesai:

* Application Shell
* MainWindow
* Sidebar Navigation
* Toolbar Navigation
* Status Bar
* QStackedWidget
* Dashboard Page
* Input Page
* Preview Page
* Settings Page

---

## Sprint 2

Selesai:

### Task 1

Input Page Layout

* Header
* Group Periode
* Group Informasi Dokumen
* Group Lokasi Output
* Tombol Generate DOCX
* Tombol Generate PDF

### Task 2

Group Periode

Menggunakan:

* QFormLayout
* QComboBox Bulan
* QSpinBox Tahun

Group lainnya masih berupa placeholder.

---

# Current Sprint

Sprint 2

Task berikutnya:

Implementasi **Group Informasi Dokumen**.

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

Menyelesaikan seluruh struktur UI dan input form sebelum mulai implementasi:

* Database
* Business Logic
* DOCX Generator
* PDF Generator
* Integrasi Placeholder
* Integrasi SRIKANDI
