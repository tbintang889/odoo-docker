from odoo import models, fields, api


class KaroseriSpk(models.Model):
    """SPK (Surat Perintah Kerja / Kontrak).
    1 Penawaran (sale.order) -> banyak SPK.
    1 SPK -> banyak WO (satu WO per unit kendaraan)."""
    _name = 'karoseri.spk'
    _inherit = ['karoseri.document.mixin']
    _description = 'SPK (Surat Perintah Kerja / Kontrak) Karoseri'
    _order = 'id desc'
    _rec_name = 'nomor_spk'

    sale_order_id = fields.Many2one(
        'sale.order', string="Penawaran (Sale Order)",
        required=True, ondelete='cascade', index=True)
    partner_id = fields.Many2one(
        related='sale_order_id.partner_id', store=True, string="Customer")
    currency_id = fields.Many2one(
        related='sale_order_id.currency_id', store=True, readonly=True)

    nomor_spk = fields.Char(string="Nomor SPK", help="Contoh: SPK-R/2026/06/00002")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
    ], string="Status", default='draft', required=True)

    tanggal_surat_display = fields.Char(
        string="Tanggal Surat (Format Indonesia)",
        compute='_compute_tanggal_surat_display')

    # --- Jumlah unit yang dicover SPK ini (dasar generate WO) ---
    jumlah_unit = fields.Integer(string="Jumlah Unit", default=1)
    harga_unit = fields.Monetary(string="Harga / Unit", currency_field='currency_id')
    total_spk = fields.Monetary(
        string="Total", compute='_compute_grand_total_spk',
        store=True, currency_field='currency_id')
    ppn_percentage = fields.Float(string="PPN (%)", default=11.0)
    ppn_amount_spk = fields.Monetary(
        string="PPN (Nominal)", compute='_compute_grand_total_spk',
        store=True, currency_field='currency_id')
    grand_total_spk = fields.Monetary(
        string="Grand Total SPK", compute='_compute_grand_total_spk',
        store=True, currency_field='currency_id')

    # --- Dimensi kendaraan ---
    panjang = fields.Char(string="Panjang")
    lebar = fields.Char(string="Lebar")
    tinggi = fields.Char(string="Tinggi")
    warna = fields.Char(string="Warna")

    # --- Body Struktur (breakdown) ---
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

    wo_ids = fields.One2many('karoseri.wo', 'spk_id', string="Work Order (WO)")
    wo_count = fields.Integer(string="Jumlah WO", compute='_compute_wo_count')

    @api.depends('wo_ids')
    def _compute_wo_count(self):
        for rec in self:
            rec.wo_count = len(rec.wo_ids)

    @api.depends('sale_order_id.date_order')
    def _compute_tanggal_surat_display(self):
        bulan_id = [
            '', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
            'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
        ]
        for rec in self:
            dt = rec.sale_order_id.date_order or fields.Datetime.now()
            rec.tanggal_surat_display = "%d %s %d" % (dt.day, bulan_id[dt.month], dt.year)

    @api.depends('jumlah_unit', 'harga_unit', 'ppn_percentage')
    def _compute_grand_total_spk(self):
        for rec in self:
            rec.total_spk = (rec.jumlah_unit or 0) * (rec.harga_unit or 0)
            rec.ppn_amount_spk = (rec.total_spk or 0) * (rec.ppn_percentage or 0) / 100.0
            rec.grand_total_spk = (rec.total_spk or 0) + rec.ppn_amount_spk

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id_karoseri_spk(self):
        for rec in self:
            if rec.sale_order_id:
                if not rec.perusahaan_nama_custom:
                    rec.perusahaan_nama_custom = rec.sale_order_id.partner_id.name
                if not rec.ttd_kanan_nama:
                    rec.ttd_kanan_nama = rec.sale_order_id.partner_id.name
                if not rec.ttd_kiri_nama:
                    rec.ttd_kiri_nama = rec.sale_order_id.user_id.name

    def action_generate_wo(self):
        """Bikin WO otomatis sejumlah 'jumlah_unit', satu WO per unit
        (WO1, WO2, WO3, ...), sesuai alur SPK -> WO (per unit)."""
        Wo = self.env['karoseri.wo']
        for rec in self:
            existing = len(rec.wo_ids)
            target = rec.jumlah_unit or 1
            base_nomor = rec.nomor_spk or rec.id
            for i in range(existing + 1, target + 1):
                Wo.create({
                    'spk_id': rec.id,
                    'sequence_unit': i,
                    'nomor_wo': "%s-%d" % (base_nomor, i) if base_nomor else False,
                    'perusahaan_nama_custom': rec.perusahaan_nama_custom,
                    'ttd_kiri_nama': rec.ttd_kiri_nama,
                    'ttd_kanan_nama': rec.ttd_kanan_nama,
                })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Work Order (WO)',
            'res_model': 'karoseri.wo',
            'view_mode': 'list,form',
            'domain': [('spk_id', 'in', self.ids)],
        }

    def action_view_wo(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Work Order (WO)',
            'res_model': 'karoseri.wo',
            'view_mode': 'list,form',
            'domain': [('spk_id', '=', self.id)],
            'context': {'default_spk_id': self.id},
        }
