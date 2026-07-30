from odoo import models, fields, api


class SaleOrderMandor(models.Model):
    _name = 'sale.order.mandor'
    _description = 'Mandor / Pemborong'
    _order = 'name'

    name = fields.Char(string="Nama Mandor / Pemborong", required=True)
    alamat = fields.Char(string="Alamat")
    telepon = fields.Char(string="Telepon")
    spesialisasi = fields.Char(
        string="Spesialisasi / Catatan",
        help="Contoh: Rangka, Pengecatan, Interior, dll. Bebas diisi, hanya untuk memudahkan pencarian.")
    active = fields.Boolean(string="Aktif", default=True)

    spkp_ids = fields.One2many('sale.order.spkp', 'mandor_id', string="Daftar SPKP")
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
            'name': "SPKP - %s" % (self.name or ''),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.spkp',
            'view_mode': 'list,form',
            'views': [(list_view.id, 'list'), (form_view.id, 'form')],
            'domain': [('mandor_id', '=', self.id)],
        }

    def _compute_display_name(self):
        for rec in self:
            if rec.telepon:
                rec.display_name = "%s (%s)" % (rec.name, rec.telepon)
            else:
                rec.display_name = rec.name
