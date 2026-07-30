from odoo import models, fields, api


class SaleOrderSpkp(models.Model):
    _name = 'sale.order.spkp'
    _description = 'SPKP per Pemborong (Surat Perintah Kerja Pemborong)'
    _order = 'wo_id, sequence, id'

    # ============================================================
    # --- Relasi: 1 WO (unit) -> banyak SPKP (1 SPKP = 1 mandor/
    #     pemborong yang mengerjakan sebagian pekerjaan pada unit
    #     itu). Jadi struktur lengkapnya bercabang:
    #     1 Quotation -> banyak SPK -> banyak WO (per unit) ->
    #     banyak SPKP (per mandor/pemborong). ---
    # ============================================================
    wo_id = fields.Many2one(
        'sale.order.wo', string="WO", ondelete='cascade',
        required=True, index=True,
        help="SPKP ini untuk 1 mandor/pemborong yang mengerjakan (sebagian) "
             "pekerjaan pada WO/unit ini. Satu WO boleh punya lebih dari satu "
             "SPKP kalau pekerjaannya dibagi ke beberapa mandor/pemborong "
             "berbeda (misal: pemborong A bagian rangka, pemborong B bagian "
             "pengecatan).")
    spk_id = fields.Many2one(
        related='wo_id.spk_id', string="SPK", store=True, readonly=True)
    sale_order_id = fields.Many2one(
        related='wo_id.sale_order_id', string="Quotation",
        store=True, readonly=True)
    product_id = fields.Many2one(
        related='wo_id.product_id', string="Produk", store=True, readonly=True)
    currency_id = fields.Many2one(
        related='sale_order_id.currency_id', store=True, readonly=True)

    sequence = fields.Integer(string="No", default=10)

    nomor_spkp = fields.Char(string="Nomor SPKP", help="Contoh: SPKP-26/2025/11/00002-1/1")
    mandor_id = fields.Many2one(
        'sale.order.mandor', string="Mandor / Pemborong",
        help="Pilih dari daftar master Mandor/Pemborong. Kalau belum ada di daftar, "
             "buat dulu datanya di menu Konfigurasi > Mandor / Pemborong.")
    nama_pemborong = fields.Char(
        string="Nama Pemborong", related='mandor_id.name', store=True, readonly=True)
    alamat_pemborong = fields.Char(string="Alamat Pemborong")
    telepon_pemborong = fields.Char(string="Telepon Pemborong")
    jangka_waktu_spkp = fields.Char(string="Jangka Waktu (hari)")

    # --- Data Teknik (kiri) ---
    model_spkp = fields.Char(string="Model")
    panjang_dalam = fields.Char(string="Panjang Dalam")
    lebar_dalam = fields.Char(string="Lebar Dalam")
    tinggi_dalam = fields.Char(string="Tinggi Dalam")
    warna_karoseri_spkp = fields.Char(string="Warna Karoseri")

    # --- Kolom kanan (isi bebas) ---
    spek_kanan_1 = fields.Char(string="Spesifikasi Kanan 1")
    spek_kanan_2 = fields.Char(string="Spesifikasi Kanan 2")
    spek_kanan_3 = fields.Char(string="Spesifikasi Kanan 3")
    spek_kanan_4 = fields.Char(string="Spesifikasi Kanan 4")
    spek_kanan_5 = fields.Char(string="Spesifikasi Kanan 5")

    catatan_tambahan_spkp = fields.Text(string="Catatan Tambahan (SPKP)")
    supervisor_produksi_nama = fields.Char(string="Nama Supervisor Produksi")

    spkp_item_ids = fields.One2many(
        'sale.order.spkp.line', 'spkp_id', string="Item Pekerjaan SPKP")

    grand_total_spkp = fields.Monetary(
        string="Grand Total SPKP", compute='_compute_grand_total_spkp',
        store=True, currency_field='currency_id')
    terbilang_spkp = fields.Char(
        string="Terbilang", compute='_compute_grand_total_spkp')

    @api.depends('spkp_item_ids.harga')
    def _compute_grand_total_spkp(self):
        for rec in self:
            total = sum(rec.spkp_item_ids.mapped('harga'))
            rec.grand_total_spkp = total
            rec.terbilang_spkp = (
                rec.sale_order_id._terbilang_rupiah(total) if rec.sale_order_id else ''
            )

    @api.onchange('wo_id')
    def _onchange_wo_id(self):
        for rec in self:
            if rec.wo_id and not rec.model_spkp:
                rec.model_spkp = rec.wo_id.spk_id.model_kendaraan

    @api.onchange('mandor_id')
    def _onchange_mandor_id(self):
        for rec in self:
            if rec.mandor_id:
                if not rec.alamat_pemborong:
                    rec.alamat_pemborong = rec.mandor_id.alamat
                if not rec.telepon_pemborong:
                    rec.telepon_pemborong = rec.mandor_id.telepon

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('nomor_spkp'):
                wo = self.env['sale.order.wo'].browse(vals['wo_id']) if vals.get('wo_id') else None
                if wo and wo.nomor_wo:
                    existing = self.search_count([('wo_id', '=', vals.get('wo_id'))])
                    vals['nomor_spkp'] = "%s-P%s" % (wo.nomor_wo, existing + 1)
                else:
                    vals['nomor_spkp'] = self.env['ir.sequence'].next_by_code('sale.order.spkp') or '/'
        return super().create(vals_list)
