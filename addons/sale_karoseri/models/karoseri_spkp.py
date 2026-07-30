from odoo import models, fields, api


class KaroseriSpkp(models.Model):
    """SPKP (Surat Perintah Kerja Pemborong).
    1 WO (satu unit) -> banyak SPKP (per mandor/pemborong, mis. rangka,
    body/car, sistem listrik, dll)."""
    _name = 'karoseri.spkp'
    _inherit = ['karoseri.document.mixin']
    _description = 'SPKP (Surat Perintah Kerja Pemborong) Karoseri'
    _order = 'id desc'
    _rec_name = 'nomor_spkp'

    wo_id = fields.Many2one(
        'karoseri.wo', string="WO", required=True, ondelete='cascade', index=True)
    spk_id = fields.Many2one(
        related='wo_id.spk_id', store=True, string="SPK")
    sale_order_id = fields.Many2one(
        related='wo_id.sale_order_id', store=True, string="Penawaran (Sale Order)")
    currency_id = fields.Many2one(
        related='wo_id.currency_id', store=True, readonly=True)

    nomor_spkp = fields.Char(string="Nomor SPKP", help="Contoh: SPKP-26/2025/11/00002-1/1")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
    ], string="Status", default='draft', required=True)

    cakupan_pekerjaan = fields.Char(
        string="Cakupan Pekerjaan",
        help="Contoh: Body/Car, Rangka, Sistem Listrik")

    nama_pemborong = fields.Char(string="Nama Pemborong")
    alamat_pemborong = fields.Char(string="Alamat Pemborong")
    telepon_pemborong = fields.Char(string="Telepon Pemborong")
    jangka_waktu_spkp = fields.Char(string="Jangka Waktu (hari)")

    model_spkp = fields.Char(string="Model")
    panjang_dalam = fields.Char(string="Panjang Dalam")
    lebar_dalam = fields.Char(string="Lebar Dalam")
    tinggi_dalam = fields.Char(string="Tinggi Dalam")
    warna_karoseri_spkp = fields.Char(string="Warna Karoseri")

    # Kolom kanan (tanpa label baku, isi bebas sesuai kebutuhan)
    spek_kanan_1 = fields.Char(string="Spesifikasi Kanan 1")
    spek_kanan_2 = fields.Char(string="Spesifikasi Kanan 2")
    spek_kanan_3 = fields.Char(string="Spesifikasi Kanan 3")
    spek_kanan_4 = fields.Char(string="Spesifikasi Kanan 4")
    spek_kanan_5 = fields.Char(string="Spesifikasi Kanan 5")

    catatan_tambahan_spkp = fields.Text(string="Catatan Tambahan (SPKP)")
    supervisor_produksi_nama = fields.Char(string="Nama Supervisor Produksi")

    spkp_item_ids = fields.One2many(
        'karoseri.spkp.line', 'spkp_id', string="Item Pekerjaan SPKP")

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
            rec.terbilang_spkp = rec._terbilang_rupiah(total)
