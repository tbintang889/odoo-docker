from odoo import models, fields, api
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    # --- Data Pekerjaan Karoseri ---
    jenis_karoseri = fields.Char(string="Jenis Karoseri")
    jumlah_unit = fields.Integer(string="Jumlah Unit", default=1)
    harga_unit = fields.Monetary(string="Harga / Unit", currency_field='currency_id')
    total_karoseri = fields.Monetary(
        string="Total", compute='_compute_total_karoseri',
        store=True, currency_field='currency_id')
    ppn_karoseri = fields.Monetary(string="PPN", currency_field='currency_id')
    grand_total_karoseri = fields.Monetary(
        string="Grand Total", compute='_compute_total_karoseri',
        store=True, currency_field='currency_id')

    # --- Data Teknik ---
    model_kendaraan = fields.Char(string="Model")
    type_kendaraan = fields.Char(string="Type")
    kapasitas = fields.Char(string="Kapasitas")
    twistlock = fields.Char(string="Twistlock")
    body_struktur = fields.Text(string="Body Struktur")

    # --- Kelengkapan & Pembayaran ---
    kelengkapan_surat = fields.Text(
        string="Kelengkapan Surat",
        default="Uji Mutu & Rekomendasi DLLAJR")
    waktu_kerja = fields.Char(string="Waktu Kerja", help="Contoh: 14 hari")
    dp_percentage = fields.Float(string="DP (%)", default=50.0)
    rekening_pembayaran = fields.Text(
        string="Rekening Pelunasan",
        help="Contoh: Bank BNI Cab RA Kartini Gresik a/n CV WIJAYA BARU 0899850001")
    keterangan_karoseri = fields.Text(string="Keterangan")

    tanggal_surat_display = fields.Char(
        string="Tanggal Surat (Format Indonesia)",
        compute='_compute_tanggal_surat_display')

    @api.depends('date_order')
    def _compute_tanggal_surat_display(self):
        bulan_id = [
            '', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
            'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
        ]
        for rec in self:
            dt = rec.date_order or fields.Datetime.now()
            rec.tanggal_surat_display = "%d %s %d" % (dt.day, bulan_id[dt.month], dt.year)

    def _format_rupiah(self, amount):
        amount = amount or 0.0
        formatted = "{:,.0f}".format(amount).replace(',', '.')
        return "Rp %s" % formatted

    @api.depends('jumlah_unit', 'harga_unit', 'ppn_karoseri')
    def _compute_total_karoseri(self):
        for rec in self:
            rec.total_karoseri = (rec.jumlah_unit or 0) * (rec.harga_unit or 0)
            rec.grand_total_karoseri = rec.total_karoseri + (rec.ppn_karoseri or 0)

    # ============================================================
    # --- SPK & WO (baru): 1 Quotation -> banyak SPK (per produk,
    #     bisa dipecah manual) -> tiap SPK banyak WO (per unit) ---
    # ============================================================
    spk_ids = fields.One2many('sale.order.spk', 'sale_order_id', string="Daftar SPK")
    spk_count = fields.Integer(compute='_compute_spk_wo_count', string="Jumlah SPK")
    wo_ids = fields.One2many('sale.order.wo', 'sale_order_id', string="Semua WO")
    wo_count = fields.Integer(compute='_compute_spk_wo_count', string="Jumlah WO")
    spkp_ids = fields.One2many('sale.order.spkp', 'sale_order_id', string="Semua SPKP")
    spkp_count = fields.Integer(compute='_compute_spk_wo_count', string="Jumlah SPKP")

    @api.depends('spk_ids', 'wo_ids', 'spkp_ids')
    def _compute_spk_wo_count(self):
        for rec in self:
            rec.spk_count = len(rec.spk_ids)
            rec.wo_count = len(rec.wo_ids)
            rec.spkp_count = len(rec.spkp_ids)

    def action_generate_spk_per_product(self):
        """Buat 1 SPK otomatis untuk tiap baris produk (order line) yang
        belum punya SPK sama sekali. Kalau user mau memecah 1 produk jadi
        beberapa SPK (misal 5 unit -> SPK 3 unit + SPK 2 unit), tambahkan
        baris SPK secara manual di tab SPK dan pilih produk yang sama,
        lalu sesuaikan Jumlah Unit di masing-masing baris."""
        SpkModel = self.env['sale.order.spk']
        for order in self:
            already_used_line_ids = order.spk_ids.mapped('order_line_id').ids
            for line in order.order_line:
                if line.display_type or line.id in already_used_line_ids:
                    continue
                SpkModel.create({
                    'sale_order_id': order.id,
                    'order_line_id': line.id,
                    'jenis_karoseri': line.product_id.display_name or line.name,
                    'jumlah_unit': int(line.product_uom_qty) or 1,
                    'harga_unit': line.price_unit,
                })
        return True

    def action_view_spk(self):
        self.ensure_one()
        list_view = self.env.ref('sale_karoseri.view_sale_order_spk_list')
        form_view = self.env.ref('sale_karoseri.view_sale_order_spk_form')
        return {
            'name': "Daftar SPK",
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.spk',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'domain': [('sale_order_id', '=', self.id)],
            'context': {'default_sale_order_id': self.id},
        }

    def action_view_wo(self):
        self.ensure_one()
        list_view = self.env.ref('sale_karoseri.view_sale_order_wo_list')
        form_view = self.env.ref('sale_karoseri.view_sale_order_wo_form')
        return {
            'name': "Semua WO",
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.wo',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'domain': [('sale_order_id', '=', self.id)],
        }

    def action_view_spkp(self):
        self.ensure_one()
        list_view = self.env.ref('sale_karoseri.view_sale_order_spkp_list')
        form_view = self.env.ref('sale_karoseri.view_sale_order_spkp_form')
        return {
            'name': "Semua SPKP",
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.spkp',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'domain': [('sale_order_id', '=', self.id)],
        }

    # ============================================================
    # --- SPK (LAMA / deprecated) fields: dipertahankan agar data
    #     lama tidak hilang, tapi sudah tidak ditampilkan di form.
    #     Gunakan tab "SPK" (spk_ids) yang baru untuk data baru. ---
    # ============================================================
    nomor_spk = fields.Char(string="Nomor SPK (Lama)", help="Contoh: SPK-R/2026/06/00002")
    ppn_percentage = fields.Float(string="PPN (%) (Lama)", default=11.0)

    # Dimensi kendaraan
    panjang = fields.Char(string="Panjang")
    lebar = fields.Char(string="Lebar")
    tinggi = fields.Char(string="Tinggi")
    warna = fields.Char(string="Warna")

    # Body Struktur (breakdown)
    lantai = fields.Char(string="Lantai")
    dinding = fields.Char(string="Dinding")
    chasis_longmember = fields.Char(string="Chasis / Longmember")
    cross_member = fields.Char(string="Cross Member")
    side_member = fields.Char(string="Side Member")
    pilar_tiang = fields.Char(string="Pilar/Tiang")
    cover_atas = fields.Char(string="Cover Atas")
    pintu_belakang = fields.Char(string="Pintu Belakang")
    kunci_pintu = fields.Char(string="Kunci Pintu")

    catatan_spk = fields.Text(string="Catatan")

    ppn_amount_spk = fields.Monetary(
        string="PPN (Nominal)", compute='_compute_grand_total_spk',
        store=True, currency_field='currency_id')
    grand_total_spk = fields.Monetary(
        string="Grand Total SPK", compute='_compute_grand_total_spk',
        store=True, currency_field='currency_id')

    @api.depends('total_karoseri', 'ppn_percentage')
    def _compute_grand_total_spk(self):
        for rec in self:
            rec.ppn_amount_spk = (rec.total_karoseri or 0) * (rec.ppn_percentage or 0) / 100.0
            rec.grand_total_spk = (rec.total_karoseri or 0) + rec.ppn_amount_spk

    def _format_percent(self, value):
        value = value or 0.0
        if value == int(value):
            return str(int(value))
        return ("%g" % value)

    def _format_number_plain(self, amount):
        amount = amount or 0.0
        return "{:,.0f}".format(amount).replace(',', '.')

    def _format_number_comma(self, amount):
        amount = amount or 0.0
        return "{:,.0f}".format(amount)

    # ============================================================
    # --- Tanda Tangan (dipakai bersama di SEMUA laporan cetak:
    #     Surat Penawaran, SPK, WO) ---
    # ============================================================
    perusahaan_nama_custom = fields.Char(
        string="Nama Perusahaan (Custom)",
        help="Nama yang tampil di baris 'Perusahaan' pada semua dokumen cetak. "
             "Terisi otomatis dari nama Customer, tapi bisa diedit bebas.")
    ttd_kiri_nama = fields.Char(
        string="Nama Tanda Tangan Kiri (Internal)",
        help="Nama yang tampil di kolom tanda tangan pihak perusahaan "
             "(Direktur / Marketing) pada semua dokumen cetak. "
             "Terisi otomatis dari Salesperson, tapi bisa diedit bebas.")
    ttd_kanan_nama = fields.Char(
        string="Nama Tanda Tangan Kanan (Customer)",
        help="Nama yang tampil di kolom tanda tangan pihak customer (Menyetujui) "
             "pada semua dokumen cetak. Terisi otomatis dari nama Customer, "
             "tapi bisa diedit bebas.")

    @api.onchange('partner_id')
    def _onchange_partner_id_karoseri_custom(self):
        for rec in self:
            if rec.partner_id and not rec.perusahaan_nama_custom:
                rec.perusahaan_nama_custom = rec.partner_id.name
            if rec.partner_id and not rec.ttd_kanan_nama:
                rec.ttd_kanan_nama = rec.partner_id.name

    @api.onchange('user_id')
    def _onchange_user_id_karoseri_custom(self):
        for rec in self:
            if rec.user_id and not rec.ttd_kiri_nama:
                rec.ttd_kiri_nama = rec.user_id.name

    # ============================================================
    # --- WO (Work Order) fields (LAMA / deprecated): dipertahankan
    #     agar data lama tidak hilang. Data baru pakai wo_ids
    #     (sale.order.wo, per unit, bercabang dari SPK). ---
    # ============================================================
    nomor_wo = fields.Char(string="Nomor WO (Lama)", help="Contoh: WO/2025/12/00016-4")
    catatan_tambahan_wo = fields.Text(string="Catatan Tambahan WO (Lama)")

    # ============================================================
    # --- SPKP (LAMA / deprecated): dulu 1 SPKP flat per Quotation,
    #     tidak bercabang. Field & compute di bawah ini dipertahankan
    #     apa adanya supaya data lama tidak hilang, tapi TIDAK
    #     ditampilkan lagi di form. Data baru pakai spkp_ids
    #     (sale.order.spkp, banyak per WO, satu SPKP = satu
    #     mandor/pemborong). ---
    # ============================================================
    nomor_spkp = fields.Char(string="Nomor SPKP (Lama)", help="Contoh: SPKP-26/2025/11/00002-1/1")
    nama_pemborong = fields.Char(string="Nama Pemborong (Lama)")
    alamat_pemborong = fields.Char(string="Alamat Pemborong (Lama)")
    telepon_pemborong = fields.Char(string="Telepon Pemborong (Lama)")
    jangka_waktu_spkp = fields.Char(string="Jangka Waktu SPKP (Lama)")

    model_spkp = fields.Char(string="Model SPKP (Lama)")
    panjang_dalam = fields.Char(string="Panjang Dalam (Lama)")
    lebar_dalam = fields.Char(string="Lebar Dalam (Lama)")
    tinggi_dalam = fields.Char(string="Tinggi Dalam (Lama)")
    warna_karoseri_spkp = fields.Char(string="Warna Karoseri SPKP (Lama)")

    # Kolom kanan (tanpa label baku, isi bebas sesuai kebutuhan)
    spek_kanan_1 = fields.Char(string="Spesifikasi Kanan 1 (Lama)")
    spek_kanan_2 = fields.Char(string="Spesifikasi Kanan 2 (Lama)")
    spek_kanan_3 = fields.Char(string="Spesifikasi Kanan 3 (Lama)")
    spek_kanan_4 = fields.Char(string="Spesifikasi Kanan 4 (Lama)")
    spek_kanan_5 = fields.Char(string="Spesifikasi Kanan 5 (Lama)")

    catatan_tambahan_spkp = fields.Text(string="Catatan Tambahan SPKP (Lama)")
    supervisor_produksi_nama = fields.Char(string="Nama Supervisor Produksi (Lama)")

    spkp_item_ids = fields.One2many(
        'sale.order.spkp.line', 'sale_order_id', string="Item Pekerjaan SPKP (Lama)")

    grand_total_spkp = fields.Monetary(
        string="Grand Total SPKP (Lama)", compute='_compute_grand_total_spkp',
        store=True, currency_field='currency_id')
    terbilang_spkp = fields.Char(
        string="Terbilang (Lama)", compute='_compute_grand_total_spkp')

    @api.depends('spkp_item_ids.harga')
    def _compute_grand_total_spkp(self):
        for rec in self:
            total = sum(rec.spkp_item_ids.mapped('harga'))
            rec.grand_total_spkp = total
            rec.terbilang_spkp = rec._terbilang_rupiah(total)

    def _terbilang_rupiah(self, amount):
        n = int(amount or 0)
        if n == 0:
            return "Nol Rupiah"
        if n < 0:
            return "Minus " + self._terbilang_rupiah(-n)
        words = self._terbilang_number(n)
        words = " ".join(words.split())
        return words.title() + " Rupiah"

    def _terbilang_number(self, n):
        satuan = ["", "satu", "dua", "tiga", "empat", "lima", "enam",
                  "tujuh", "delapan", "sembilan", "sepuluh", "sebelas"]
        if n < 12:
            return satuan[n]
        elif n < 20:
            return self._terbilang_number(n - 10) + " belas"
        elif n < 100:
            return self._terbilang_number(n // 10) + " puluh " + self._terbilang_number(n % 10)
        elif n < 200:
            return "seratus " + self._terbilang_number(n - 100)
        elif n < 1000:
            return self._terbilang_number(n // 100) + " ratus " + self._terbilang_number(n % 100)
        elif n < 2000:
            return "seribu " + self._terbilang_number(n - 1000)
        elif n < 1000000:
            return self._terbilang_number(n // 1000) + " ribu " + self._terbilang_number(n % 1000)
        elif n < 1000000000:
            return self._terbilang_number(n // 1000000) + " juta " + self._terbilang_number(n % 1000000)
        elif n < 1000000000000:
            return self._terbilang_number(n // 1000000000) + " miliar " + self._terbilang_number(n % 1000000000)
        else:
            return self._terbilang_number(n // 1000000000000) + " triliun " + self._terbilang_number(n % 1000000000000)
