from odoo import models, fields, api


class KaroseriWo(models.Model):
    """WO (Work Order) - satu WO mewakili satu unit kendaraan.
    1 SPK -> banyak WO. 1 WO -> banyak SPKP (per mandor/pemborong)."""
    _name = 'karoseri.wo'
    _inherit = ['karoseri.document.mixin']
    _description = 'WO (Work Order per Unit) Karoseri'
    _order = 'spk_id, sequence_unit, id'
    _rec_name = 'nomor_wo'

    spk_id = fields.Many2one(
        'karoseri.spk', string="SPK", required=True, ondelete='cascade', index=True)
    sale_order_id = fields.Many2one(
        related='spk_id.sale_order_id', store=True, string="Penawaran (Sale Order)")
    partner_id = fields.Many2one(
        related='spk_id.partner_id', store=True, string="Customer")
    currency_id = fields.Many2one(
        related='spk_id.currency_id', store=True, readonly=True)

    nomor_wo = fields.Char(string="Nomor WO", help="Contoh: WO/2025/12/00016-4")
    sequence_unit = fields.Integer(string="Unit ke-", default=1)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('done', 'Selesai'),
    ], string="Status", default='draft', required=True)

    catatan_tambahan_wo = fields.Text(string="Catatan Tambahan (WO)")

    spkp_ids = fields.One2many('karoseri.spkp', 'wo_id', string="SPKP (Per Mandor/Pemborong)")
    spkp_count = fields.Integer(string="Jumlah SPKP", compute='_compute_spkp_count')

    @api.depends('spkp_ids')
    def _compute_spkp_count(self):
        for rec in self:
            rec.spkp_count = len(rec.spkp_ids)

    def action_view_spkp(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'SPKP (Per Mandor/Pemborong)',
            'res_model': 'karoseri.spkp',
            'view_mode': 'list,form',
            'domain': [('wo_id', '=', self.id)],
            'context': {'default_wo_id': self.id},
        }
