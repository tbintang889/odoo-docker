from odoo import models, fields, api
from odoo.exceptions import UserError


class SaleOrderSpk(models.Model):
    _name = 'sale.order.spk'
    _description = 'SPK per Produk (Surat Perintah Kerja)'
    _order = 'sequence, id'

    sale_order_id = fields.Many2one(
        'sale.order', string="Quotation", ondelete='cascade',
        required=True, index=True)
    sequence = fields.Integer(string="No", default=10)

    order_line_id = fields.Many2one(
        'sale.order.line', string="Produk (Order Line)",
        domain="[('order_id', '=', sale_order_id)]",
        help="Pilih produk pada Quotation ini yang menjadi dasar SPK ini. "
             "Satu produk boleh dipakai lebih dari satu SPK kalau jumlahnya "
             "ingin dipecah (misal 5 unit dipecah jadi SPK 3 unit + SPK 2 unit).")
    product_id = fields.Many2one(
        related='order_line_id.product_id', string="Produk",
        store=True, readonly=True)

    currency_id = fields.Many2one(
        related='sale_order_id.currency_id', store=True, readonly=True)

    nomor_spk = fields.Char(string="Nomor SPK", help="Contoh: SPK-R/2026/06/00002")
    nomor_wo_base = fields.Char(
        string="Nomor Dasar WO", help="Dipakai sebagai awalan nomor WO per unit "
        "(contoh dasar WO/2025/12/00016, lalu tiap unit jadi WO/2025/12/00016-1, -2, dst).")

    jenis_karoseri = fields.Char(string="Jenis Karoseri / Pekerjaan")
    jumlah_unit = fields.Integer(string="Jumlah Unit", default=1)
    harga_unit = fields.Monetary(string="Harga / Unit", currency_field='currency_id')
    total_karoseri = fields.Monetary(
        string="Total", compute='_compute_total', store=True, currency_field='currency_id')
    ppn_percentage = fields.Float(string="PPN (%)", default=11.0)
    ppn_amount_spk = fields.Monetary(
        string="PPN (Nominal)", compute='_compute_total', store=True, currency_field='currency_id')
    grand_total_spk = fields.Monetary(
        string="Grand Total SPK", compute='_compute_total', store=True, currency_field='currency_id')

    # --- Data Teknik ---
    model_kendaraan = fields.Char(string="Model")
    type_kendaraan = fields.Char(string="Type")
    kapasitas = fields.Char(string="Kapasitas")
    twistlock = fields.Char(string="Twistlock")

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

    wo_ids = fields.One2many('sale.order.wo', 'spk_id', string="Daftar WO (per Unit)")
    wo_count = fields.Integer(compute='_compute_wo_count', string="Jumlah WO")
    spkp_count = fields.Integer(compute='_compute_spkp_count', string="Jumlah SPKP")

    @api.depends('jumlah_unit', 'harga_unit', 'ppn_percentage')
    def _compute_total(self):
        for rec in self:
            rec.total_karoseri = (rec.jumlah_unit or 0) * (rec.harga_unit or 0)
            rec.ppn_amount_spk = (rec.total_karoseri or 0) * (rec.ppn_percentage or 0) / 100.0
            rec.grand_total_spk = (rec.total_karoseri or 0) + rec.ppn_amount_spk

    @api.depends('wo_ids')
    def _compute_wo_count(self):
        for rec in self:
            rec.wo_count = len(rec.wo_ids)

    @api.depends('wo_ids.spkp_count')
    def _compute_spkp_count(self):
        for rec in self:
            rec.spkp_count = sum(rec.wo_ids.mapped('spkp_count'))

    def action_view_spkp(self):
        self.ensure_one()
        list_view = self.env.ref('sale_karoseri.view_sale_order_spkp_list')
        form_view = self.env.ref('sale_karoseri.view_sale_order_spkp_form')
        return {
            'name': "SPKP - %s" % (self.nomor_spk or ''),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.spkp',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'domain': [('wo_id', 'in', self.wo_ids.ids)],
        }


    @api.onchange('order_line_id')
    def _onchange_order_line_id(self):
        for rec in self:
            if rec.order_line_id:
                if not rec.jenis_karoseri:
                    rec.jenis_karoseri = rec.order_line_id.product_id.display_name or rec.order_line_id.name
                if not rec.harga_unit:
                    rec.harga_unit = rec.order_line_id.price_unit
                if not rec.jumlah_unit or rec.jumlah_unit == 1:
                    rec.jumlah_unit = int(rec.order_line_id.product_uom_qty) or 1

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('nomor_spk'):
                vals['nomor_spk'] = self.env['ir.sequence'].next_by_code('sale.order.spk') or '/'
            if not vals.get('nomor_wo_base'):
                vals['nomor_wo_base'] = self.env['ir.sequence'].next_by_code('sale.order.spk.wo') or '/'
        return super().create(vals_list)

    def action_generate_wo(self):
        """Buat WO sejumlah 'Jumlah Unit' yang belum punya WO. WO yang sudah
        ada tidak akan digandakan / dihapus; user tetap bisa tambah/hapus WO
        secara manual sesudahnya."""
        WoModel = self.env['sale.order.wo']
        for rec in self:
            existing = len(rec.wo_ids)
            target = rec.jumlah_unit or 0
            to_create = target - existing
            if to_create <= 0:
                raise UserError(
                    "SPK '%s' sudah punya %d WO, sedangkan Jumlah Unit hanya %d. "
                    "Tambah/hapus WO secara manual kalau perlu penyesuaian."
                    % (rec.nomor_spk or rec.display_name, existing, target)
                )
            for i in range(to_create):
                unit_ke = existing + i + 1
                WoModel.create({
                    'spk_id': rec.id,
                    'unit_ke': unit_ke,
                })
        return True

    def action_view_wo(self):
        self.ensure_one()
        list_view = self.env.ref('sale_karoseri.view_sale_order_wo_list')
        form_view = self.env.ref('sale_karoseri.view_sale_order_wo_form')
        return {
            'name': "WO - %s" % (self.nomor_spk or ''),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.wo',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'domain': [('spk_id', '=', self.id)],
            'context': {'default_spk_id': self.id},
        }

    # --- Helper format (dipakai di laporan cetak SPK) ---
    def _format_rupiah(self, amount):
        amount = amount or 0.0
        formatted = "{:,.0f}".format(amount).replace(',', '.')
        return "Rp %s" % formatted

    def _format_percent(self, value):
        value = value or 0.0
        if value == int(value):
            return str(int(value))
        return ("%g" % value)

    def _format_number_plain(self, amount):
        amount = amount or 0.0
        return "{:,.0f}".format(amount).replace(',', '.')
