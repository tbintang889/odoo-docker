from odoo import models, fields, api


class SaleOrderWo(models.Model):
    _name = 'sale.order.wo'
    _description = 'WO per Unit (Work Order)'
    _order = 'spk_id, unit_ke, id'

    spk_id = fields.Many2one(
        'sale.order.spk', string="SPK", ondelete='cascade',
        required=True, index=True)
    sale_order_id = fields.Many2one(
        related='spk_id.sale_order_id', string="Quotation",
        store=True, readonly=True, index=True)
    product_id = fields.Many2one(
        related='spk_id.product_id', string="Produk", store=True, readonly=True)

    unit_ke = fields.Integer(string="Unit Ke-", default=1)
    nomor_wo = fields.Char(string="Nomor WO", help="Contoh: WO/2025/12/00016-4")
    catatan_tambahan_wo = fields.Text(string="Catatan Tambahan (WO)")

    # ============================================================
    # --- SPKP (baru): 1 WO bisa punya banyak SPKP, satu SPKP untuk
    #     satu mandor/pemborong. Jadi WO juga bercabang ke SPKP. ---
    # ============================================================
    spkp_ids = fields.One2many(
        'sale.order.spkp', 'wo_id', string="Daftar SPKP (Pemborong)")
    spkp_count = fields.Integer(compute='_compute_spkp_count', string="Jumlah SPKP")

    @api.depends('spkp_ids')
    def _compute_spkp_count(self):
        for rec in self:
            rec.spkp_count = len(rec.spkp_ids)

    def action_view_spkp(self):
        self.ensure_one()
        list_view = self.env.ref('sale_karoseri.view_sale_order_spkp_list')
        form_view = self.env.ref('sale_karoseri.view_sale_order_spkp_form')
        return {
            'name': "SPKP - %s" % (self.nomor_wo or ''),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.spkp',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'domain': [('wo_id', '=', self.id)],
            'context': {'default_wo_id': self.id},
        }

    def action_add_spkp(self):
        """Buat 1 SPKP baru untuk WO ini lalu langsung buka form-nya untuk
        diisi. Sengaja dibuat lewat tombol (bukan "Tambah baris" langsung di
        list nested), supaya nggak ada risiko Odoo membuat SPKP dobel saat
        form WO disimpan."""
        self.ensure_one()
        form_view = self.env.ref('sale_karoseri.view_sale_order_spkp_form')
        spkp = self.env['sale.order.spkp'].create({'wo_id': self.id})
        return {
            'name': "SPKP - %s" % (self.nomor_wo or ''),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.spkp',
            'view_mode': 'form',
            'views': [(form_view.id, 'form')],
            'res_id': spkp.id,
            'target': 'current',
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            spk = self.env['sale.order.spk'].browse(vals['spk_id']) if vals.get('spk_id') else None
            if not vals.get('unit_ke'):
                existing = self.search_count([('spk_id', '=', vals.get('spk_id'))])
                vals['unit_ke'] = existing + 1
            if not vals.get('nomor_wo') and spk and spk.nomor_wo_base:
                vals['nomor_wo'] = "%s-%s" % (spk.nomor_wo_base, vals['unit_ke'])
        return super().create(vals_list)
