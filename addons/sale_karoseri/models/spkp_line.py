from odoo import models, fields


class SaleOrderSpkpLine(models.Model):
    _name = 'sale.order.spkp.line'
    _description = 'Item Pekerjaan SPKP'
    _order = 'sequence, id'

    # --- Relasi AKTIF: satu baris item milik satu SPKP (1 SPKP = 1
    #     mandor/pemborong untuk 1 WO/unit). Gunakan ini untuk data baru. ---
    spkp_id = fields.Many2one(
        'sale.order.spkp', string="SPKP", ondelete='cascade',
        required=True, index=True)

    # --- Relasi LAMA (deprecated): dulu item pekerjaan nempel langsung ke
    #     Sale Order (1 SPKP flat per Quotation, tidak bercabang). Field ini
    #     dipertahankan supaya data lama tidak hilang; sudah tidak dipakai
    #     untuk data baru. ---
    sale_order_id = fields.Many2one(
        'sale.order', string="Sale Order (Lama)", ondelete='cascade')

    sequence = fields.Integer(string="No", default=10)
    description = fields.Char(string="Item")
    currency_id = fields.Many2one(
        related='spkp_id.currency_id', store=True, readonly=True)
    harga = fields.Monetary(string="Harga", currency_field='currency_id')
