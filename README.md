# SiKas HMIF — Sistem Informasi Kas Himpunan
### Kabinet Aksara

Aplikasi web manajemen keuangan kas HMIF (Himpunan Mahasiswa Informatika) berbasis Django.
Transparan ke publik, lengkap untuk admin — dengan sistem role Bendahara & Ketua Himpunan.

---

## Fitur Utama

### Halaman Publik (tanpa login)
- **Landing page** — saldo kas real-time, grafik distribusi pengeluaran per departemen, chart anggaran vs realisasi
- **Detail departemen** — rincian program kerja & realisasi tiap departemen
- **Riwayat transaksi** — semua transaksi bisa dicari & difilter per jenis/departemen

### Dashboard Admin (harus login)
| Fitur | Bendahara | Ketua |
|---|---|---|
| Lihat dashboard & statistik | ✅ | ✅ |
| CRUD transaksi + upload bukti | ✅ | ❌ |
| CRUD program kerja + anggaran | ✅ | ❌ |
| CRUD departemen | ✅ | ❌ |
| Manajemen user (tambah/hapus) | ✅ | ❌ |
| Export laporan PDF | ✅ | ✅ |
| Export laporan Excel (.xlsx) | ✅ | ✅ |
| Beri komentar/catatan transaksi | ✅ | ✅ |

### Export Laporan
- **PDF** — ringkasan saldo, rekap per departemen, rincian transaksi (landscape A4)
- **Excel** — 3 sheet: Semua Transaksi, Per Departemen, Komentar Ketua

---

## Teknologi

| Layer | Stack |
|---|---|
| Backend | Django 5.2.8 (Python 3.12) |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Frontend | Tailwind CSS (CDN) + Chart.js |
| Export PDF | ReportLab |
| Export Excel | openpyxl |
| Static files | Whitenoise |

---

## Struktur Folder

```
sikas/
├── manage.py
├── requirements.txt
├── README.md
│
├── sikas/                     # Config project
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── kas/                       # Aplikasi utama
│   ├── models.py              # Periode, Departemen, ProgramKerja, Transaksi, Komentar, ProfilUser
│   ├── views.py               # Semua view (public + admin + export)
│   ├── admin.py               # Django admin registration
│   ├── urls.py                # (dihandle di sikas/urls.py)
│   ├── management/
│   │   └── commands/
│   │       └── seed_data.py   # Perintah untuk isi data awal
│   ├── migrations/
│   └── templates/
│       ├── kas/               # Template halaman publik
│       │   ├── base.html
│       │   ├── landing.html
│       │   ├── departemen_detail.html
│       │   └── riwayat.html
│       └── admin_panel/       # Template dashboard admin
│           ├── base_admin.html
│           ├── login.html
│           ├── dashboard.html
│           ├── transaksi_list.html
│           ├── transaksi_detail.html  ← fitur komentar
│           ├── transaksi_form.html
│           ├── proker_list.html
│           ├── proker_form.html
│           ├── departemen_list.html
│           ├── departemen_form.html
│           ├── user_list.html
│           └── user_form.html
│
├── static/                    # Static files (css, js)
├── media/                     # Upload bukti transaksi
└── staticfiles/               # collectstatic output
```

---

## Instalasi & Menjalankan

### 1. Clone repository
```bash
git clone https://github.com/USERNAME/sikas-hmif.git
cd sikas-hmif
```

### 2. Buat virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Migrasi database
```bash
python manage.py migrate
```

### 5. Isi data awal (departemen, periode, transaksi contoh, user demo)
```bash
python manage.py seed_data
```

### 6. Jalankan server
```bash
python manage.py runserver
```

Akses di: **http://127.0.0.1:8000**

---

## Akun Demo (setelah seed_data)

| Role | Username | Password | Akses |
|---|---|---|---|
| Bendahara | `bendahara` | `bendahara123` | Full CRUD + Export |
| Ketua Himpunan | `ketua` | `ketua123` | Baca + Export + Komentar |

> **Untuk produksi:** ganti `SECRET_KEY`, set `DEBUG=False`, gunakan PostgreSQL, dan ganti password!

---

## Menambah User Baru (via Dashboard)

Login sebagai **bendahara** → Menu **Manajemen User** → **Tambah User** → pilih role.

---

## Kustomisasi Departemen

Departemen default yang ter-seed:
1. Badan Pengurus Harian (BPH)
2. Pendidikan (DIKTI)
3. Kewirausahaan (WIRAUSAHA)
4. Hubungan Masyarakat (HUMAS)
5. Penelitian & Pengembangan (LITBANG)
6. Minat & Bakat (MINAT)
7. Sosial Masyarakat (SOSMAS)
8. Kesekretariatan (SEKRE)
9. Kerohanian (ROHANI)

Edit via **Dashboard → Departemen → Edit**, atau langsung ubah di `seed_data.py` sebelum migrate.

---

## Requirements

```
Django>=5.0
Pillow>=10.0
reportlab>=4.0
openpyxl>=3.1
whitenoise>=6.6
```

---

## Database Schema

```
Periode ──< Transaksi
Periode ──< ProgramKerja
Departemen ──< ProgramKerja
Departemen ──< Transaksi
ProgramKerja ──< Transaksi
Transaksi ──< Komentar
User ──── ProfilUser (role: bendahara | ketua)
User ──< Komentar
User ──< Transaksi (dibuat_oleh)
```

---

## License

Dibuat untuk keperluan Proyek Perangkat Lunak — HMIF Kabinet Aksara.
