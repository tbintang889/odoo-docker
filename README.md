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
cd [FOLDER]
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
[FOLDER]/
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

## Tutorial Pemasangan Custom Addons Odoo

**Studi Kasus: Modul Permintaan Pembelian (PR) - Karoseri**

### Pendahuluan

Dokumen ini menjelaskan langkah demi langkah cara memasang (install) sebuah custom addons/module ke dalam server Odoo yang berjalan di Docker. Custom addons adalah modul tambahan yang tidak tersedia secara default di Odoo, sehingga perlu ditambahkan secara manual ke dalam folder addons pada server, kemudian diaktifkan melalui halaman Apps.

Secara umum, proses pemasangan addons Odoo terdiri dari 4 tahap besar:
1. **Menyiapkan folder custom addons** — pastikan folder `./addons/` sudah ada dan terdaftar di konfigurasi
2. **Menyalin file/folder addons** — letakkan folder modul ke dalam `./addons/`
3. **Merestart service Odoo** — agar server membaca modul baru
4. **Mengaktifkan modul** — melalui halaman Apps di Odoo

### Prasyarat Sebelum Memulai

- Memiliki akses ke folder proyek `[FOLDER]/`
- Docker Desktop sudah berjalan
- Container Odoo sudah berjalan (`docker compose up -d`)
- Modul yang akan dipasang sudah sesuai dengan versi Odoo yang digunakan (19.0)
- Memiliki akun login Odoo dengan hak akses administrator
- **(Opsional)** Backup database sebelum memasang modul baru

### Langkah 1: Pastikan Folder Custom Addons Sudah Ada

Pada proyek ini, folder `./addons/` sudah disediakan dan otomatis di-mount ke `/mnt/extra-addons` di dalam container Docker. Folder ini juga sudah terdaftar di `odoo.conf` pada baris `addons_path`.

Jika folder ini belum ada, buat terlebih dahulu:

```bash
mkdir [FOLDER]/addons
```

### Langkah 2: Pastikan Path Folder Terdaftar di Konfigurasi

Buka file `odoo.conf` dan pastikan baris `addons_path` mencantumkan path folder custom addons:

```ini
addons_path = /mnt/extra-addons,/usr/lib/python3/dist-packages/odoo/addons
```

> **Catatan:** File `odoo.conf` di-mount dari `./odoo.conf` ke `/etc/odoo/odoo.conf` di dalam container. Jika ada perubahan pada file ini, restart container Odoo agar terbaca.

### Langkah 3: Siapkan File Addons yang Akan Ditambahkan

Siapkan folder modul yang akan dipasang. Folder ini harus memiliki struktur modul Odoo standar:

```
nama_modul/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── *.py
├── views/
│   └── *.xml
├── security/
│   └── ir.model.access.csv
└── data/
    └── *.xml
```

Pastikan modul sudah sesuai dengan versi Odoo yang digunakan (19.0).

### Langkah 4: Salin (Copy) Folder Modul

Salin (copy) folder modul yang akan dipasang. Klik kanan pada folder modul, lalu pilih **Copy** (atau gunakan shortcut `Ctrl+C`).

Pastikan yang dicopy adalah **keseluruhan folder modul**, bukan hanya sebagian file di dalamnya, agar struktur modul tetap utuh.

### Langkah 5: Tempelkan (Paste) ke Folder Custom Addons

Buka folder `[FOLDER]/addons/`, lalu tempelkan (paste) folder modul yang sudah dicopy (klik kanan → **Paste**, atau `Ctrl+V`).

Tunggu hingga proses penyalinan selesai.

### Langkah 6: Restart Container Odoo

Agar server Odoo dapat mengenali modul baru, restart container Odoo:

```bash
docker compose restart odoo
```

Tunggu hingga container selesai restart. Cek dengan:

```bash
docker compose ps
```

### Langkah 7: Masuk ke Halaman Odoo dan Buka Menu Apps

Buka browser dan akses:

```
http://localhost:8069
```

Login menggunakan akun administrator. Setelah berhasil login, masuk ke menu **Apps** pada dashboard utama Odoo.

### Langkah 8: Aktifkan Mode Developer

Jika tombol **Update Apps List** tidak terlihat, aktifkan mode developer terlebih dahulu:

**Cara 1 — Melalui Settings:**
1. Buka menu **Settings** (Pengaturan)
2. Gulir ke bagian paling bawah halaman
3. Klik tautan **"Activate the developer mode"**

**Cara 2 — Melalui URL:**
1. Tambahkan parameter `?debug=1` pada akhir URL halaman Odoo
2. Contoh: `http://localhost:8069/web?debug=1`
3. Tekan Enter

Setelah mode developer aktif, kembali ke menu **Apps** — tombol **Update Apps List** akan terlihat di bagian atas halaman.

### Langkah 9: Klik "Update Apps List" dan Lakukan Update

Klik tombol **"Update Apps List"** yang terletak di bagian atas halaman Apps (atau melalui menu titik tiga / dropdown jika mode developer baru diaktifkan).

Setelah tombol diklik, akan muncul jendela konfirmasi. Klik tombol **"Update"** untuk memulai proses pemindaian ulang seluruh folder addons pada server, termasuk modul baru yang telah ditambahkan.

Tunggu hingga proses update selesai (mungkin perlu beberapa menit).

### Langkah 10: Cari Modul

Gunakan kolom pencarian pada halaman Apps untuk mencari modul yang baru ditambahkan. Contoh: ketikkan kata kunci **"karoseri"** atau **"purchase"** atau nama modul yang ingin dicari.

> **Tips:** Hapus filter **"Apps"** bawaan agar semua modul (termasuk yang belum terinstall) muncul.

### Langkah 11: Klik "Install" / "Activate" pada Modul

Setelah modul ditemukan, klik tombol **"Install"** (atau **"Activate"**) pada modul tersebut untuk menginstallnya ke dalam sistem Odoo.

Tunggu proses instalasi berjalan hingga selesai. Setelah selesai, modul beserta seluruh fitur di dalamnya (seperti menu, form, dan hak akses) akan otomatis tersedia.

### Langkah 12: Pastikan Fitur Sudah Aktif

Masuk ke halaman modul terkait untuk memastikan fitur baru sudah muncul.

- Untuk `purchase_karoseri`: buka menu **Purchase** → cari menu **PR (Permintaan Pembelian)**, **LPB**, **TTF**, **Retur**
- Untuk `sale_karoseri`: buka menu **Sales** → cari tab **Data Teknik Karoseri** pada form Sales Order, atau menu **Karoseri** untuk SPK/WO/SPKP

Jika menu atau fitur terkait sudah terlihat, maka proses pemasangan custom addons telah berhasil.

---

### Update Modul Setelah Perubahan

Setelah melakukan perubahan kode pada modul yang sudah terinstall (Python atau XML):

1. **Restart container Odoo:**
   ```bash
   docker compose restart odoo
   ```

2. **Upgrade modul melalui Apps:**
   - Buka **Apps** → cari modul → klik tombol **Upgrade**

3. **Atau upgrade via command line:**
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

Jika modul tidak muncul atau gagal diaktifkan, periksa hal-hal berikut:

- **Restart container Odoo:** `docker compose restart odoo`
- **Update Apps List:** Aktifkan mode developer, lalu klik **Update Apps List**
- **Hapus filter Apps:** Hapus filter **"Apps"** bawaan di kolom pencarian, cari dengan nama modul
- **Cek struktur folder modul:** Pastikan folder modul ada di `./addons/` dan memiliki `__init__.py` dan `__manifest__.py` yang valid
- **Cek path addons_path:** Pastikan path folder custom addons sudah benar terdaftar pada `addons_path` di file `odoo.conf`, dan tidak ada kesalahan penulisan tanda koma atau spasi
- **Cek log server:** Periksa log Odoo untuk melihat pesan error spesifik:
  ```bash
  docker compose logs -f odoo
  ```
- **Cek permission folder:** Pastikan folder addons dapat dibaca oleh user yang menjalankan proses Odoo (terutama di Linux):
  ```bash
  sudo chown -R 101:101 addons/
  ```
- **Cek dependency Python:** Jika modul membutuhkan library Python tambahan, pastikan sudah terinstall di environment container
- **Cek dependency modul:** Jika modul bergantung pada modul lain (ditulis pada bagian `depends` di `__manifest__.py`), pastikan modul dependency tersebut sudah terinstall terlebih dahulu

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
