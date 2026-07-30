# Panduan Membuat Addons Odoo Baru

Dokumen ini menjelaskan struktur file dan pola (pattern) yang digunakan dalam modul-modul kustom Odoo 19.0 di proyek ini. Gunakan sebagai referensi saat membuat addon baru.

---

## 📁 Struktur Dasar Addon Odoo

Setiap modul (addon) Odoo adalah sebuah folder dengan struktur minimal sebagai berikut:

```
nama_modul/
├── __init__.py                  # Wajib: inisialisasi Python package
├── __manifest__.py              # Wajib: deklarasi / metadata modul
├── models/                      # Folder untuk model Python (database table)
│   ├── __init__.py
│   └── *.py                     # Definisi model
├── views/                       # Folder untuk XML views (tampilan UI)
│   └── *.xml                    # Form, list, search, action, menu
├── security/                    # Folder untuk hak akses
│   └── ir.model.access.csv      # ACL (Access Control List)
├── data/                        # Folder untuk data default
│   └── *.xml                    # Sequence, data default, demo
├── report/                      # Folder untuk laporan cetak (QWeb PDF)
│   └── *.xml                    # Report templates & actions
├── wizard/                      # Folder untuk wizard (transient model)
│   ├── __init__.py
│   └── *.py                     # Definisi wizard model
└── static/                      # Folder untuk assets statis (css, js, img)
    └── description/
        └── icon.png             # Icon modul (256x256 px)
```

---

## 📄 Penjelasan Per File

### 1. `__init__.py` — Package Initializer

Mendaftarkan semua folder Python yang akan di-load oleh Odoo.

**Contoh dari `sale_karoseri/__init__.py`:**

```python
from . import models
from . import wizard
```

**Contoh dari `sale_karoseri/models/__init__.py`:**

```python
from . import sale_order
from . import res_company
from . import mandor
from . import spk_line
from . import wo_line
from . import spkp
from . import spkp_line
from . import sale_order_line
```

> **Aturan:** Setiap file `.py` yang berisi class model harus di-import di `__init__.py` folder yang sesuai.

---

### 2. `__manifest__.py` — Manifest / Metadata Modul

File paling penting yang mendeklarasikan modul ke Odoo.

**Struktur lengkap:**

```python
{
    'name': 'Nama Modul',                    # Wajib: Nama tampilan
    'version': '19.0.1.0.0',                 # Wajib: Versi
    'category': 'Sales',                     # Kategori (lihat di Apps)
    'summary': 'Ringkasan singkat',           # Deskripsi pendek
    'description': """                        # Deskripsi panjang (HTML)
        Paragraf 1...
        Paragraf 2...
    """,
    'author': 'Nama Author',
    'website': 'https://example.com',
    'depends': ['base', 'sale'],             # Daftar modul yang dibutuhkan
    'data': [                                 # File XML/CSV yang di-load
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/view_1.xml',
        'views/view_2.xml',
        'report/report_template.xml',
        'report/report_action.xml',
    ],
    'installable': True,                      # Bisa di-install?
    'application': False,                     # Apakah ini aplikasi utama?
    'auto_install': False,                    # Auto-install jika dependensi terpenuhi?
    'license': 'LGPL-3',                      # Lisensi
    'images': ['static/description/icon.png'],
}
```

**Contoh dari `sale_karoseri/__manifest__.py`:**

```python
{
    'name': 'Surat Penawaran Karoseri',
    'version': '19.0.12.0.0',
    'category': 'Sales',
    'summary': 'Custom Surat Penawaran / SPK Karoseri untuk Sale Order',
    'description': """
        Menambahkan field Data Teknik Karoseri (Jenis, Model, Type, Kapasitas, Twistlock, dll)
        ke Sale Order, beserta laporan cetak (QWeb) yang formatnya niru Surat Penawaran
        karoseri (kop surat perusahaan, data teknik, cara pembayaran, tanda tangan).
    """,
    'author': 'Custom',
    'depends': ['sale', 'sale_management'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/sale_order_views.xml',
        'report/report_karoseri_templates.xml',
        ...
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
```

> **Tips:**
> - `depends` harus mencakup semua modul yang menyediakan model/view yang di-inherit
> - Urutan `data` penting: security dulu, lalu data, lalu views, lalu report
> - `application: True` berarti modul ini muncul sebagai aplikasi utama di menu Apps

---

### 3. Model Python (`models/*.py`)

Ada dua jenis model: **Membuat model baru** dan **Me-extend model yang sudah ada**.

#### a. Membuat Model Baru (`_name`)

Model baru menggunakan `_name` untuk mendefinisikan nama teknis model.

**Contoh — Model Transaksi (sale.order.spk):**

```python
from odoo import models, fields, api

class SaleOrderSpk(models.Model):
    _name = 'sale.order.spk'
    _description = 'SPK per Produk (Surat Perintah Kerja)'
    _order = 'sequence, id'

    # Relasi
    sale_order_id = fields.Many2one(
        'sale.order', string="Quotation", ondelete='cascade',
        required=True, index=True)
    sequence = fields.Integer(string="No", default=10)

    # Field biasa
    nomor_spk = fields.Char(string="Nomor SPK")
    jenis_karoseri = fields.Char(string="Jenis Karoseri / Pekerjaan")
    jumlah_unit = fields.Integer(string="Jumlah Unit", default=1)
    harga_unit = fields.Monetary(string="Harga / Unit", currency_field='currency_id')

    # Field computed (stored)
    total_karoseri = fields.Monetary(
        string="Total", compute='_compute_total', store=True, currency_field='currency_id')

    # Field relasi (one2many)
    wo_ids = fields.One2many('sale.order.wo', 'spk_id', string="Daftar WO")

    # Field compute (non-stored)
    wo_count = fields.Integer(compute='_compute_wo_count', string="Jumlah WO")

    @api.depends('jumlah_unit', 'harga_unit')
    def _compute_total(self):
        for rec in self:
            rec.total_karoseri = (rec.jumlah_unit or 0) * (rec.harga_unit or 0)

    @api.depends('wo_ids')
    def _compute_wo_count(self):
        for rec in self:
            rec.wo_count = len(rec.wo_ids)

    @api.model_create_multi
    def create(self, vals_list):
        """Override create untuk generate nomor SPK otomatis"""
        for vals in vals_list:
            if not vals.get('nomor_spk'):
                vals['nomor_spk'] = self.env['ir.sequence'].next_by_code('sale.order.spk') or '/'
        return super().create(vals_list)
```

**Contoh — Model Konfigurasi / Master (sale.order.mandor):**

```python
from odoo import models, fields, api

class SaleOrderMandor(models.Model):
    _name = 'sale.order.mandor'
    _description = 'Mandor / Pemborong'
    _order = 'name'

    name = fields.Char(string="Nama Mandor / Pemborong", required=True)
    alamat = fields.Char(string="Alamat")
    telepon = fields.Char(string="Telepon")
    spesialisasi = fields.Char(string="Spesialisasi / Catatan")
    active = fields.Boolean(string="Aktif", default=True)
```

**Contoh — Abstract Model (Mixin) untuk shared fields:**

```python
from odoo import models, fields

class KaroseriDocumentMixin(models.AbstractModel):
    _name = 'karoseri.document.mixin'
    _description = 'Karoseri Shared Document Fields & Helpers'

    perusahaan_nama_custom = fields.Char(string="Nama Perusahaan (Custom)")
    ttd_kiri_nama = fields.Char(string="Nama Tanda Tangan Kiri (Internal)")
    ttd_kanan_nama = fields.Char(string="Nama Tanda Tangan Kanan (Customer)")

    def _format_rupiah(self, amount):
        amount = amount or 0.0
        formatted = "{:,.0f}".format(amount).replace(',', '.')
        return "Rp %s" % formatted
```

**Contoh — Wizard (Transient Model):**

```python
from odoo import models, fields, api

class KaroseriReportWizard(models.TransientModel):
    _name = 'karoseri.report.wizard'
    _description = 'Wizard Laporan Karoseri (Export Excel)'

    report_type = fields.Selection([
        ('penawaran', 'Laporan Penawaran'),
        ('spk', 'Laporan SPK'),
    ], string="Jenis Laporan", required=True, default='penawaran')

    date_from = fields.Date(string="Dari Tanggal")
    date_to = fields.Date(string="Sampai Tanggal")
    partner_id = fields.Many2one('res.partner', string="Customer")

    def action_preview(self):
        # Method untuk preview atau export
        pass
```

#### b. Me-extend Model yang Sudah Ada (`_inherit`)

Gunakan `_inherit` untuk menambahkan field atau method ke model yang sudah ada (bawaan Odoo atau dari modul lain).

**Contoh — Extend sale.order:**

```python
from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    # Field baru
    jenis_karoseri = fields.Char(string="Jenis Karoseri")
    jumlah_unit = fields.Integer(string="Jumlah Unit", default=1)
    spk_ids = fields.One2many('sale.order.spk', 'sale_order_id', string="Daftar SPK")

    # Method baru
    def action_generate_spk_per_product(self):
        # ... implementasi
        return True
```

**Contoh — Extend res.company:**

```python
from odoo import models, fields

class ResCompany(models.Model):
    _inherit = 'res.company'

    karoseri_tagline = fields.Text(string="Tagline Kop Surat")
    karoseri_workshop_address = fields.Char(string="Alamat Workshop")
    karoseri_signature = fields.Binary(string="Tanda Tangan / Stempel Direktur")
```

**Contoh — Extend purchase.order:**

```python
from odoo import models, fields, api

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    karoseri_pr_id = fields.Many2one(
        'karoseri.purchase.request', string="PR Asal", readonly=True, copy=False)
    karoseri_pr_count = fields.Integer(
        string="Jumlah PR", compute='_compute_karoseri_pr_count')

    @api.depends('karoseri_pr_ids')
    def _compute_karoseri_pr_count(self):
        for rec in self:
            rec.karoseri_pr_count = len(rec.karoseri_pr_ids)
```

#### c. Tipe Field yang Umum

| Deklarasi | Tipe Data | Kegunaan |
|-----------|-----------|----------|
| `fields.Char(string="Nama")` | Teks pendek | Nama, nomor, kode |
| `fields.Text(string="Catatan")` | Teks panjang | Deskripsi, catatan |
| `fields.Integer(string="Jumlah")` | Angka bulat | Quantity, counter |
| `fields.Float(string="Harga")` | Angka desimal | Harga, nilai |
| `fields.Monetary(string="Total", currency_field='currency_id')` | Uang | Amount dengan mata uang |
| `fields.Boolean(string="Aktif")` | Yes/No | Status aktif/nonaktif |
| `fields.Date(string="Tanggal")` | Tanggal | Date picker |
| `fields.Datetime(string="Waktu")` | Tanggal+Waktu | Datetime picker |
| `fields.Selection([('draft','Draft'),('done','Done')], string="Status")` | Pilihan | Dropdown status |
| `fields.Many2one('res.partner', string="Partner")` | Relasi banyak-ke-satu | Foreign key |
| `fields.One2many('model.child', 'parent_id', string="Items")` | Relasi satu-ke-banyak | Child table |
| `fields.Many2many('model.tag', string="Tags")` | Relasi banyak-ke-banyak | Tags, categories |
| `fields.Monetary(string="Total", currency_field='currency_id')` | Uang | Amount dengan currency |
| `fields.Binary(string="Gambar")` | Binary data | Image, file attachment |
| `fields.Char(string="Nomor", compute='_compute_nomor', store=True)` | Computed | Auto-calculated |

---

### 4. Views XML (`views/*.xml`)

#### a. Form View

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="view_nama_modul_form" model="ir.ui.view">
        <field name="name">nama.model.form</field>
        <field name="model">nama.model</field>
        <field name="arch" type="xml">
            <form>
                <header>
                    <button name="action_submit" type="object"
                            string="Submit" class="btn-primary"
                            invisible="state != 'draft'"/>
                    <field name="state" widget="statusbar"
                           statusbar_visible="draft,submitted,approved"/>
                </header>
                <sheet>
                    <div class="oe_title">
                        <h1><field name="name" readonly="1"/></h1>
                    </div>
                    <group>
                        <group string="Group Kiri">
                            <field name="field1"/>
                            <field name="field2"/>
                        </group>
                        <group string="Group Kanan">
                            <field name="field3"/>
                            <field name="field4"/>
                        </group>
                    </group>
                    <notebook>
                        <page string="Tab 1" name="tab1">
                            <field name="line_ids">
                                <list editable="bottom">
                                    <field name="product_id"/>
                                    <field name="quantity"/>
                                </list>
                            </field>
                        </page>
                    </notebook>
                </sheet>
            </form>
        </field>
    </record>
</odoo>
```

#### b. List (Tree) View

```xml
<record id="view_nama_modul_list" model="ir.ui.view">
    <field name="name">nama.model.list</field>
    <field name="model">nama.model</field>
    <field name="arch" type="xml">
        <list>
            <field name="name"/>
            <field name="date"/>
            <field name="state" widget="badge"
                   decoration-success="state == 'approved'"
                   decoration-danger="state == 'rejected'"/>
            <field name="total" sum="Total"/>
        </list>
    </field>
</record>
```

#### c. Search View

```xml
<record id="view_nama_modul_search" model="ir.ui.view">
    <field name="name">nama.model.search</field>
    <field name="model">nama.model</field>
    <field name="arch" type="xml">
        <search>
            <field name="name"/>
            <field name="state"/>
            <filter name="filter_draft" string="Draft"
                    domain="[('state','=','draft')]"/>
            <separator/>
            <filter name="group_by_state" string="Status"
                    context="{'group_by': 'state'}"/>
        </search>
    </field>
</record>
```

#### d. Inherit / Extend View yang Sudah Ada

```xml
<record id="view_existing_form_inherit" model="ir.ui.view">
    <field name="name">existing.model.form.inherit</field>
    <field name="model">existing.model</field>
    <field name="inherit_id" ref="module.view_existing_form"/>
    <field name="arch" type="xml">
        <!-- Tambah field di dalam button box -->
        <xpath expr="//div[hasclass('oe_button_box')]" position="inside">
            <button name="action_custom" type="object"
                    class="oe_stat_button" icon="fa-star">
                <field name="custom_count" widget="statinfo" string="Custom"/>
            </button>
        </xpath>
        <!-- Tambah field setelah field tertentu -->
        <xpath expr="//field[@name='existing_field']" position="after">
            <field name="new_field"/>
        </xpath>
        <!-- Tambah page di dalam notebook -->
        <xpath expr="//notebook" position="inside">
            <page string="Tab Baru" name="new_tab">
                <field name="new_field"/>
            </page>
        </xpath>
        <!-- Ubah atribut tombol -->
        <xpath expr="//button[@name='existing_button']" position="attributes">
            <attribute name="invisible">1</attribute>
        </xpath>
    </field>
</record>
```

#### e. Action Window

```xml
<record id="action_nama_modul" model="ir.actions.act_window">
    <field name="name">Nama Action</field>
    <field name="res_model">nama.model</field>
    <field name="view_mode">list,form</field>
    <field name="domain">[('state', '=', 'draft')]</field>  <!-- opsional -->
    <field name="context">{'default_state': 'draft'}</field>  <!-- opsional -->
    <field name="help" type="html">
        <p class="o_view_nocontent_smiling_face">
            Belum ada data
        </p>
        <p>Deskripsi help saat data kosong.</p>
    </field>
</record>
```

#### f. Menu Item

```xml
<menuitem id="menu_root"
          name="Nama Menu Root"
          parent="sale.sale_menu_root"
          sequence="90"/>

<menuitem id="menu_child"
          name="Nama Menu Child"
          parent="menu_root"
          action="action_nama_modul"
          sequence="10"/>
```

> **Tips:**
> - `parent` bisa menggunakan ID menu dari modul bawaan (contoh: `sale.sale_menu_root`, `purchase.menu_purchase_root`)
> - Cari ID menu dengan mengaktifkan Developer Mode > menu Debug > View Metadata

---

### 5. Security / Hak Akses (`security/ir.model.access.csv`)

File CSV yang mendefinisikan ACL (Access Control List) untuk setiap model.

**Format:**
```
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
```

**Contoh dari `sale_karoseri/security/ir.model.access.csv`:**

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_sale_order_spk_user,sale.order.spk.user,model_sale_order_spk,base.group_user,1,1,1,1
access_sale_order_wo_user,sale.order.wo.user,model_sale_order_wo,base.group_user,1,1,1,1
access_sale_order_spkp_user,sale.order.spkp.user,model_sale_order_spkp,base.group_user,1,1,1,1
```

**Contoh dengan multiple groups (dari `purchase_karoseri`):**

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_karoseri_purchase_request_user,karoseri.purchase.request.user,model_karoseri_purchase_request,base.group_user,1,1,1,0
access_karoseri_purchase_request_manager,karoseri.purchase.request.manager,model_karoseri_purchase_request,purchase.group_purchase_manager,1,1,1,1
```

> **Kolom:**
> - `id` — unique XML ID (bebas, asal unik dalam modul)
> - `name` — deskripsi (bebas)
> - `model_id:id` — format: `model_<nama_model_dengan_titik_diganti_garis_bawah>`
> - `group_id:id` — group ID (contoh: `base.group_user` untuk semua user, `purchase.group_purchase_manager` untuk manager pembelian)
> - `perm_read,perm_write,perm_create,perm_unlink` — 1=diizinkan, 0=dilarang

**Group ID yang umum:**
| Group ID | Keterangan |
|----------|------------|
| `base.group_user` | Semua user internal |
| `base.group_system` | Administrator / Settings |
| `sales_team.group_sale_salesman` | Salesman |
| `sales_team.group_sale_manager` | Sales Manager |
| `purchase.group_purchase_user` | User Pembelian |
| `purchase.group_purchase_manager` | Manager Pembelian |
| `account.group_account_invoice` | User Accounting |
| `account.group_account_manager` | Manager Accounting |

---

### 6. Data / Sequence (`data/ir_sequence_data.xml`)

Mendefinisikan nomor urut otomatis (sequence) untuk dokumen.

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo noupdate="1">

    <record id="seq_nama_dokumen" model="ir.sequence">
        <field name="name">Nama Dokumen</field>
        <field name="code">nama.model</field>
        <field name="prefix">PREFIX/%(year)s/%(month)s/</field>
        <field name="padding">5</field>
        <field name="number_increment">1</field>
        <field name="implementation">standard</field>
        <field name="company_id" eval="False"/>
    </record>

</odoo>
```

**Parameter:**
- `prefix` — format string: `NAMA/%(year)s/%(month)s/` atau `NAMA/%(year)s/%(month)s/%(day)s/`
- `padding` — jumlah digit nomor (5 = 00001)
- `noupdate="1"` — data tidak akan di-reset saat upgrade modul

**Cara pakai di model:**

```python
@api.model_create_multi
def create(self, vals_list):
    for vals in vals_list:
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('nama.model') or 'New'
    return super().create(vals_list)
```

---

### 7. Report / Laporan Cetak (`report/*.xml`)

Laporan cetak menggunakan QWeb (sama seperti template website).

#### a. Report Action (ir.actions.report)

```xml
<record id="action_report_nama" model="ir.actions.report">
    <field name="name">Nama Laporan</field>
    <field name="model">nama.model</field>
    <field name="report_type">qweb-pdf</field>
    <field name="report_name">nama_modul.report_nama_document</field>
    <field name="report_file">nama_modul.report_nama_document</field>
    <field name="print_report_name">'LAPORAN - %s' % (object.name or '')</field>
    <field name="binding_model_id" ref="model_nama_model"/>
    <field name="binding_type">report</field>
</record>
```

#### b. Report Template (QWeb)

```xml
<template id="report_nama_document">
    <t t-call="web.html_container">
        <t t-foreach="docs" t-as="o">
            <t t-call="web.external_layout">
                <div class="page">
                    <h2 class="text-center">JUDUL LAPORAN</h2>
                    <table class="table table-sm table-bordered">
                        <thead>
                            <tr>
                                <th>No</th>
                                <th>Barang</th>
                                <th class="text-end">Qty</th>
                            </tr>
                        </thead>
                        <tbody>
                            <t t-foreach="o.line_ids" t-as="line">
                                <tr>
                                    <td><span t-esc="line_index + 1"/></td>
                                    <td><span t-field="line.product_id.name"/></td>
                                    <td class="text-end"><span t-field="line.quantity"/></td>
                                </tr>
                            </t>
                        </tbody>
                    </table>
                    <div class="row mt-5 text-center">
                        <div class="col-4">
                            <p>Mengetahui,</p>
                            <br/><br/><br/>
                            <p>( ..................................... )</p>
                        </div>
                    </div>
                </div>
            </t>
        </t>
    </t>
</template>
```

---

### 8. Static Files (`static/`)

```
static/
├── description/
│   └── icon.png              # Icon modul (256x256 px, wajib)
└── src/
    ├── css/
    │   └── custom.css
    ├── js/
    │   └── custom.js
    └── img/
        └── logo.png
```

---

## 🚀 Langkah-langkah Membuat Addon Baru

### Step 1: Buat Folder Modul

Buat folder baru di `d:/pyton/odoo-docker/addons/`:

```
addons/nama_modul_baru/
```

### Step 2: Buat File Wajib

```
addons/nama_modul_baru/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── main_model.py
├── views/
│   └── main_views.xml
├── security/
│   └── ir.model.access.csv
└── static/
    └── description/
        └── icon.png
```

### Step 3: Isi `__manifest__.py`

```python
{
    'name': 'Nama Modul Baru',
    'version': '19.0.1.0.0',
    'category': 'Sales',
    'summary': 'Deskripsi singkat modul',
    'description': """
        Deskripsi panjang modul...
    """,
    'author': 'Nama Author',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'views/main_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
```

### Step 4: Isi `__init__.py`

```python
from . import models
```

### Step 5: Isi `models/__init__.py`

```python
from . import main_model
```

### Step 6: Isi `models/main_model.py`

```python
from odoo import models, fields

class NamaModelBaru(models.Model):
    _name = 'nama.model.baru'
    _description = 'Nama Model Baru'
    _order = 'id desc'

    name = fields.Char(string="Nama", required=True)
    description = fields.Text(string="Deskripsi")
    active = fields.Boolean(string="Aktif", default=True)
```

### Step 7: Isi `views/main_views.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <!-- List View -->
    <record id="view_nama_model_baru_list" model="ir.ui.view">
        <field name="name">nama.model.baru.list</field>
        <field name="model">nama.model.baru</field>
        <field name="arch" type="xml">
            <list>
                <field name="name"/>
                <field name="active"/>
            </list>
        </field>
    </record>

    <!-- Form View -->
    <record id="view_nama_model_baru_form" model="ir.ui.view">
        <field name="name">nama.model.baru.form</field>
        <field name="model">nama.model.baru</field>
        <field name="arch" type="xml">
            <form>
                <sheet>
                    <group>
                        <field name="name"/>
                        <field name="description"/>
                        <field name="active"/>
                    </group>
                </sheet>
            </form>
        </field>
    </record>

    <!-- Action -->
    <record id="action_nama_model_baru" model="ir.actions.act_window">
        <field name="name">Nama Model Baru</field>
        <field name="res_model">nama.model.baru</field>
        <field name="view_mode">list,form</field>
    </record>

    <!-- Menu -->
    <menuitem id="menu_nama_model_baru"
              name="Nama Model Baru"
              parent="base.menu_custom"
              action="action_nama_model_baru"
              sequence="10"/>
</odoo>
```

### Step 8: Isi `security/ir.model.access.csv`

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_nama_model_baru_user,nama.model.baru.user,model_nama_model_baru,base.group_user,1,1,1,1
```

### Step 9: Install Modul

1. Restart container Odoo:
   ```bash
   docker compose restart odoo
   ```
2. Buka Odoo → Apps → Hapus filter "Apps" → cari nama modul
3. Klik **Install**

### Step 10: Update Modul (setelah perubahan)

```bash
docker compose restart odoo
```

Lalu di Odoo: Apps → cari modul → klik **Upgrade**

Atau via command:
```bash
docker compose exec odoo odoo -c /etc/odoo/odoo.conf -d karoseri_db -u nama_modul_baru --stop-after-init
```

---

## 🧩 Pattern Umum yang Sering Dipakai

### 1. Inherit Model Bawaan + Tambah Field

```python
from odoo import models, fields

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    field_baru = fields.Char(string="Field Baru")
```

### 2. Inherit View Bawaan + Tambah Field

```xml
<record id="view_sale_order_form_inherit" model="ir.ui.view">
    <field name="name">sale.order.form.inherit</field>
    <field name="model">sale.order</field>
    <field name="inherit_id" ref="sale.view_order_form"/>
    <field name="arch" type="xml">
        <xpath expr="//field[@name='partner_id']" position="after">
            <field name="field_baru"/>
        </xpath>
    </field>
</record>
```

### 3. Status Bar dengan Tombol Aksi

```xml
<form>
    <header>
        <button name="action_submit" type="object"
                string="Ajukan" class="btn-primary"
                invisible="state != 'draft'"/>
        <button name="action_approve" type="object"
                string="Setujui" class="btn-primary"
                invisible="state != 'submitted'"/>
        <button name="action_reject" type="object"
                string="Tolak"
                invisible="state != 'submitted'"/>
        <field name="state" widget="statusbar"
               statusbar_visible="draft,submitted,approved"/>
    </header>
</form>
```

### 4. Smart Button (Stat Button)

```xml
<div class="oe_button_box" name="button_box">
    <button name="action_view_related" type="object"
            class="oe_stat_button" icon="fa-shopping-cart"
            invisible="related_count == 0">
        <field name="related_count" widget="statinfo" string="Related"/>
    </button>
</div>
```

### 5. Compute Field dengan Store=True

```python
total = fields.Monetary(
    string="Total", compute='_compute_total', store=True, currency_field='currency_id')

@api.depends('quantity', 'price')
def _compute_total(self):
    for rec in self:
        rec.total = (rec.quantity or 0) * (rec.price or 0)
```

### 6. Selection Field + Badge Warna di List

```xml
<field name="state" widget="badge"
       decoration-success="state == 'approved'"
       decoration-info="state == 'purchased'"
       decoration-danger="state == 'rejected'"
       decoration-muted="state == 'cancelled'"/>
```

### 7. One2many dengan List Editable

```xml
<field name="line_ids">
    <list editable="bottom">
        <field name="product_id"/>
        <field name="quantity"/>
        <field name="price"/>
        <field name="subtotal" sum="Total"/>
    </list>
</field>
```

### 8. Related Field (ambil dari relasi)

```python
partner_id = fields.Many2one(
    related='sale_order_id.partner_id', store=True, string="Customer")
```

### 9. Currency Field

```python
currency_id = fields.Many2one(
    related='company_id.currency_id', store=True, readonly=True)
harga = fields.Monetary(string="Harga", currency_field='currency_id')
```

### 10. Override Method Bawaan

```python
def action_post(self):
    res = super().action_post()
    for move in self:
        if move.move_type in ('in_invoice', 'in_refund'):
            # custom logic setelah posting
            pass
    return res
```

---

## 🎯 Template Cepat: Buat Addon Baru

Berikut template minimal yang bisa langsung di-copy:

### `__manifest__.py`

```python
{
    'name': 'Nama Modul',
    'version': '19.0.1.0.0',
    'category': 'Custom',
    'summary': 'Deskripsi singkat',
    'description': """Deskripsi panjang""",
    'author': 'Author',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'views/views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
```

### `models/model.py` (model baru)

```python
from odoo import models, fields, api

class NamaModel(models.Model):
    _name = 'nama.model'
    _description = 'Nama Model'

    name = fields.Char(string="Nama", required=True)
    active = fields.Boolean(string="Aktif", default=True)
    description = fields.Text(string="Deskripsi")
    value = fields.Float(string="Nilai")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('done', 'Selesai'),
    ], string="Status", default='draft')

    def action_done(self):
        self.state = 'done'
```

### `models/model.py` (inherit)

```python
from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    field_baru = fields.Char(string="Field Baru")
```

### `views/views.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="view_nama_model_list" model="ir.ui.view">
        <field name="name">nama.model.list</field>
        <field name="model">nama.model</field>
        <field name="arch" type="xml">
            <list>
                <field name="name"/>
                <field name="value"/>
                <field name="state" widget="badge"/>
            </list>
        </field>
    </record>

    <record id="view_nama_model_form" model="ir.ui.view">
        <field name="name">nama.model.form</field>
        <field name="model">nama.model</field>
        <field name="arch" type="xml">
            <form>
                <header>
                    <button name="action_done" type="object"
                            string="Selesai" class="btn-primary"
                            invisible="state != 'draft'"/>
                    <field name="state" widget="statusbar"/>
                </header>
                <sheet>
                    <group>
                        <field name="name"/>
                        <field name="value"/>
                        <field name="description"/>
                    </group>
                </sheet>
            </form>
        </field>
    </record>

    <record id="action_nama_model" model="ir.actions.act_window">
        <field name="name">Nama Model</field>
        <field name="res_model">nama.model</field>
        <field name="view_mode">list,form</field>
    </record>

    <menuitem id="menu_nama_model"
              name="Nama Model"
              parent="base.menu_custom"
              action="action_nama_model"
              sequence="10"/>
</odoo>
```

### `security/ir.model.access.csv`

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_nama_model_user,nama.model.user,model_nama_model,base.group_user,1,1,1,1
```

---

## 📚 Referensi

| Resource | URL |
|----------|-----|
| Odoo Developer Documentation | https://www.odoo.com/documentation/19.0/developer.html |
| Odoo ORM API | https://www.odoo.com/documentation/19.0/developer/reference/backend/orm.html |
| Odoo Views | https://www.odoo.com/documentation/19.0/developer/reference/backend/views.html |
| Odoo Security | https://www.odoo.com/documentation/19.0/developer/reference/backend/security.html |
| Odoo QWeb Reports | https://www.odoo.com/documentation/19.0/developer/reference/reports.html |

---

## 💡 Tips & Trik

1. **Developer Mode** — Aktifkan Developer Mode di Odoo (Settings → Activate Developer Mode) untuk melihat metadata setiap view/model
2. **XML ID** — Setiap record punya XML ID unik. Cari dengan menu Debug → View Metadata
3. **Restart Container** — Setiap perubahan Python/XML, restart container: `docker compose restart odoo`
4. **Upgrade Modul** — Setelah restart, upgrade modul di Apps atau via command line
5. **Log Error** — Cek error dengan: `docker compose logs -f odoo`
6. **Naming Convention** — Gunakan prefix `karoseri_` untuk field/method yang spesifik ke proyek ini, untuk menghindari konflik dengan modul lain
7. **`ondelete`** — Saat membuat relasi One2many/Many2one, tentukan `ondelete`:
   - `'cascade'` — hapus child jika parent dihapus
   - `'set null'` — set field jadi null jika parent dihapus
   - `'restrict'` — cegah hapus parent jika masih ada child
8. **`store=True`** — Compute field dengan `store=True` mempercepat pencarian/tampilan list, tapi makan storage
