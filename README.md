# Odoo Karoseri - Docker

Proyek ini adalah environment **Odoo 19.0** yang dijalankan menggunakan **Docker Compose**, dengan dua modul kustom untuk manajemen karoseri:

1. **Sale Karoseri** (`sale_karoseri`) — Surat Penawaran, SPK, WO, SPKP
2. **Purchase Karoseri** (`purchase_karoseri`) — Permintaan Pembelian (PR) → PO → LPB → TTF → Retur

---

## 📋 Daftar Isi

- [Prasyarat](#prasyarat)
- [Instalasi Python (Windows)](#instalasi-python-windows)
- [Instalasi Docker & Docker Compose](#instalasi-docker--docker-compose)
- [Menjalankan Odoo dengan Docker](#menjalankan-odoo-dengan-docker)
- [Struktur Proyek](#struktur-proyek)
- [Modul Kustom (Addons)](#modul-kustom-addons)
- [Konfigurasi](#konfigurasi)
- [Penggunaan](#penggunaan)
- [Troubleshooting](#troubleshooting)

---

## Prasyarat

- **Windows 11** (atau sistem operasi lain yang mendukung Docker)
- **Docker Desktop** (versi terbaru)
- **Python 3.10+** (hanya diperlukan jika ingin menjalankan Odoo di luar Docker untuk development/debug)
- **Git** (opsional, untuk version control)

---

## Instalasi Python (Windows)

Jika Anda ingin mengembangkan atau melakukan debug modul Odoo di luar container Docker, Python diperlukan.

### Langkah-langkah:

1. **Download Python 3.10+**
   - Kunjungi [python.org/downloads](https://www.python.org/downloads/)
   - Pilih versi **Python 3.10.x** atau **3.11.x** (disarankan 3.10 untuk kompatibilitas maksimal dengan Odoo 19.0)

2. **Install Python**
   - Jalankan installer
   - ✅ **Centang "Add Python to PATH"**
   - Pilih **Install Now** atau **Customize installation**
   - Pastikan **pip** turut terinstall

3. **Verifikasi Instalasi**
   Buka **Command Prompt** atau **PowerShell**, lalu jalankan:
   ```bash
   python --version
   pip --version
   ```
   Output yang diharapkan:
   ```
   Python 3.10.x
   pip 2x.x.x
   ```

4. **(Opsional) Buat Virtual Environment**
   ```bash
   python -m venv odoo-venv
   odoo-venv\Scripts\activate
   ```

---

## Instalasi Docker & Docker Compose

### 1. Install Docker Desktop

1. Download **Docker Desktop** dari [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/)
2. Jalankan installer dan ikuti petunjuk instalasi
3. **Restart** komputer jika diminta
4. Setelah instalasi selesai, jalankan **Docker Desktop**
5. Tunggu hingga status Docker menunjukkan **"Running"**

### 2. Verifikasi Instalasi Docker

Buka **Command Prompt** atau **PowerShell**:

```bash
docker --version
docker compose version
```

Output yang diharapkan:
```
Docker version 2x.x.x
Docker Compose version v2.x.x
```

---

## Menjalankan Odoo dengan Docker

### 1. Clone / Copy Proyek

Pastikan Anda berada di direktori proyek ini:

```bash
cd d:/pyton/odoo-docker
```

### 2. Jalankan Container

```bash
docker compose up -d
```

Perintah ini akan:
- Mendownload image **PostgreSQL 15** (jika belum ada)
- Mendownload image **Odoo 19.0** (jika belum ada)
- Membuat container `odoo_db` (database) dan `odoo_app` (aplikasi Odoo)
- Mount folder `./addons` ke `/mnt/extra-addons` di dalam container
- Mount file `odoo.conf` ke `/etc/odoo/odoo.conf`

### 3. Akses Odoo

Buka browser dan akses:

```
http://localhost:8069
```

### 4. Membuat Database Baru

1. Pada halaman pertama Odoo, isi form **Master Password** dengan `admin` (default dari `odoo.conf`)
2. Isi **Database Name** (contoh: `karoseri_db`)
3. Pilih bahasa dan negara
4. Klik **Create Database**

### 5. Install Modul Kustom

Setelah database dibuat dan login:
1. Buka menu **Apps**
2. Hapus filter **Apps** dan cari:
   - `purchase_karoseri` — **Permintaan Pembelian (PR) - Karoseri**
   - `sale_karoseri` — **Surat Penawaran Karoseri**
3. Klik **Install** pada masing-masing modul

### 6. Menghentikan Container

```bash
docker compose down
```

Untuk menghapus volume data (database akan hilang):
```bash
docker compose down -v
```

### Melihat Log

```bash
# Log semua service
docker compose logs -f

# Log service tertentu
docker compose logs -f odoo
docker compose logs -f db
```

---

## Struktur Proyek

```
d:/pyton/odoo-docker/
├── addons/                          # Modul kustom Odoo
│   ├── purchase_karoseri/           # Modul Purchase Request (PR)
│   │   ├── __init__.py
│   │   ├── __manifest__.py
│   │   ├── data/
│   │   │   └── ir_sequence_data.xml
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── account_move.py
│   │   │   ├── purchase_order.py
│   │   │   ├── purchase_request.py
│   │   │   ├── purchase_request_line.py
│   │   │   ├── stock_move_line.py
│   │   │   └── stock_picking.py
│   │   ├── report/
│   │   │   ├── report_karoseri_lpb.xml
│   │   │   ├── report_karoseri_retur.xml
│   │   │   └── report_karoseri_ttf.xml
│   │   ├── security/
│   │   │   └── ir.model.access.csv
│   │   └── views/
│   │       ├── account_move_views.xml
│   │       ├── purchase_karoseri_menus.xml
│   │       ├── purchase_order_views.xml
│   │       ├── purchase_request_views.xml
│   │       └── stock_picking_views.xml
│   └── sale_karoseri/               # Modul Surat Penawaran Karoseri
│       ├── __init__.py
│       ├── __manifest__.py
│       ├── data/
│       │   └── ir_sequence_data.xml
│       ├── models/
│       │   ├── __init__.py
│       │   ├── karoseri_mixin.py
│       │   ├── karoseri_spk.py
│       │   ├── karoseri_spkp.py
│       │   ├── karoseri_wo.py
│       │   ├── mandor.py
│       │   ├── res_company.py
│       │   ├── sale_order.py
│       │   ├── sale_order_line.py
│       │   ├── spk_line.py
│       │   ├── spkp.py
│       │   ├── spkp_line.py
│       │   ├── wo_line.py
│       │   └── spkp.py
│       ├── report/
│       │   ├── report_karoseri_actions.xml
│       │   ├── report_karoseri_templates.xml
│       │   ├── report_spk_actions.xml
│       │   ├── report_spk_templates.xml
│       │   ├── report_spkp_actions.xml
│       │   ├── report_spkp_templates.xml
│       │   ├── report_wo_actions.xml
│       │   └── report_wo_templates.xml
│       ├── security/
│       │   └── ir.model.access.csv
│       ├── views/
│       │   ├── karoseri_menus.xml
│       │   ├── karoseri_report_menus.xml
│       │   ├── karoseri_report_wizard_views.xml
│       │   ├── karoseri_spk_views.xml
│       │   ├── karoseri_spkp_views.xml
│       │   ├── karoseri_wo_views.xml
│       │   ├── mandor_views.xml
│       │   ├── sale_order_views.xml
│       │   ├── spk_views.xml
│       │   ├── spkp_views.xml
│       │   └── wo_views.xml
│       └── wizard/
│           ├── __init__.py
│           ├── karoseri_report_wizard.py
│           └── karoseri_report_wizard_line.py
├── db_data/                         # Data backup database (jika ada)
├── docker-compose.yaml              # Konfigurasi Docker Compose
├── odoo.conf                        # Konfigurasi Odoo
├── .gitignore                       # Git ignore rules
└── README.md                        # File ini
```

---

## Modul Kustom (Addons)

### 1. Sale Karoseri (`sale_karoseri`)

**Versi:** 19.0.12.0.0  
**Dependensi:** `sale`, `sale_management`

Modul ini menambahkan data teknik karoseri ke **Sale Order** (Jenis, Model, Type, Kapasitas, Twistlock, dll) beserta laporan cetak QWeb yang menyerupai format Surat Penawaran karoseri.

**Fitur:**
- Field Data Teknik Karoseri pada Sale Order
- Laporan cetak Surat Penawaran (QWeb)
- **SPK (Surat Perintah Kerja)** — workflow produksi karoseri
- **WO (Work Order)** — detail pekerjaan per bagian
- **SPKP (Surat Perintah Kerja Pembayaran)** — dokumen pembayaran
- **Laporan Karoseri** — laporan gabungan dengan filter tanggal, customer, status
- **Export ke Excel (.xlsx)** pada laporan
- Sequence otomatis untuk SPK, WO, SPKP

**Menu yang ditambahkan:**
- Laporan Karoseri → Laporan Penawaran, SPK, WO, SPKP
- Konfigurasi → Mandor
- SPK, WO, SPKP

### 2. Purchase Karoseri (`purchase_karoseri`)

**Versi:** 19.0.1.0.0  
**Dependensi:** `purchase`, `purchase_stock`, `account`

Modul ini menambahkan alur **Permintaan Pembelian (PR)** internal.

**Fitur:**
- Divisi mengajukan PR (draft) dengan daftar barang/jasa
- Alur approval: Submitted → Disetujui / Ditolak oleh Purchase Manager
- PR yang disetujui bisa langsung **generate Purchase Order (PO)** ke Supplier tanpa input ulang
- Tracing dari PR → PO → Receipt (LPB) → Vendor Bill (TTF/Hutang) → Retur
- **Laporan cetak:**
  - **LPB (Laporan Penerimaan Barang)** — receipt
  - **TTF (Tanda Terima Faktur)** — vendor bill / hutang
  - **Retur** — retur pembelian
- Sequence otomatis untuk PR

**Menu yang ditambahkan:**
- Pembelian → Permintaan Pembelian (PR)
- Laporan → LPB, TTF, Retur

---

## Konfigurasi

### File `docker-compose.yaml`

| Service | Image | Port | Fungsi |
|---------|-------|------|--------|
| **db** | postgres:15 | 5432 | Database PostgreSQL |
| **odoo** | odoo:19.0 | 8069 | Aplikasi Odoo |

### File `odoo.conf`

```ini
[options]
addons_path = /mnt/extra-addons,/usr/lib/python3/dist-packages/odoo/addons
data_dir = /var/lib/odoo
admin_passwd = admin
db_host = db
db_port = 5432
db_user = odoo
db_password = odoo
```

### Volume Docker

| Volume | Mount Point | Kegunaan |
|--------|-------------|----------|
| `./addons` | `/mnt/extra-addons` | Modul kustom |
| `./odoo.conf` | `/etc/odoo/odoo.conf` | Konfigurasi Odoo |
| `postgres-data` (named) | `/var/lib/postgresql/data` | Data database |
| `odoo-data` (named) | `/var/lib/odoo` | Data Odoo (filestore) |

---

## Penggunaan

### Menambahkan Modul Baru

1. Buat folder modul baru di `./addons/`
2. Buat struktur file `__init__.py`, `__manifest__.py`, model, view, dll.
3. Odoo akan otomatis mendeteksi modul karena folder `addons/` sudah di-mount
4. Install modul melalui menu **Apps** di Odoo

### Update Modul Setelah Perubahan

Setelah mengubah kode Python atau XML, **restart container Odoo**:

```bash
docker compose restart odoo
```

Kemudian upgrade modul:
1. Buka **Apps** → cari modul
2. Klik tombol **Upgrade**

Atau via baris perintah di dalam container:
```bash
docker compose exec odoo odoo -c /etc/odoo/odoo.conf -d karoseri_db -u purchase_karoseri,sale_karoseri --stop-after-init
```

### Backup Database

```bash
# Backup dari dalam container
docker compose exec db pg_dump -U odoo -d karoseri_db > backup_karoseri.sql

# Restore
cat backup_karoseri.sql | docker compose exec -T db psql -U odoo -d karoseri_db
```

---

## Troubleshooting

### 1. Port 8069 sudah digunakan

Ubah port di `docker-compose.yaml`:
```yaml
ports:
  - "8070:8069"   # ganti 8069 dengan port lain
```

### 2. Permission denied pada folder addons

Pastikan folder `./addons/` memiliki izin yang sesuai. Di Windows, biasanya tidak masalah. Jika di Linux:
```bash
sudo chown -R 101:101 addons/
```

### 3. Odoo tidak bisa connect ke database

Pastikan container `db` sudah berjalan:
```bash
docker compose ps
```

Jika belum, jalankan:
```bash
docker compose up -d db
```

### 4. Modul tidak muncul di Apps

- Restart container Odoo: `docker compose restart odoo`
- Hapus filter **Apps** di Odoo, cari dengan nama modul
- Pastikan folder modul ada di `./addons/` dan memiliki `__manifest__.py` yang valid

### 5. Log error saat upgrade modul

Cek log Odoo untuk detail error:
```bash
docker compose logs -f odoo
```

---

## Lisensi

Proyek ini menggunakan **LGPL-3** untuk modul-modul kustom.

---

## Author

**Custom** — Proyek dikembangkan secara khusus untuk kebutuhan manajemen karoseri.
