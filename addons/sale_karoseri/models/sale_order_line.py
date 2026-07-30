from odoo import models, fields, api


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    spk_ids = fields.One2many('sale.order.spk', 'order_line_id', string="SPK dari Baris Ini")
    qty_spk_allocated = fields.Float(
        string="Sudah di-SPK-kan", compute='_compute_qty_spk_allocated')
    qty_spk_remaining = fields.Float(
        string="Sisa Belum di-SPK-kan", compute='_compute_qty_spk_allocated')

    @api.depends('spk_ids.jumlah_unit', 'product_uom_qty')
    def _compute_qty_spk_allocated(self):
        for line in self:
            allocated = sum(line.spk_ids.mapped('jumlah_unit'))
            line.qty_spk_allocated = allocated
            line.qty_spk_remaining = (line.product_uom_qty or 0) - allocated
