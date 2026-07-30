from odoo import models, fields, api


class KaroseriPurchaseRequestLine(models.Model):
    """Item barang/jasa yang diminta dalam 1 PR."""
    _name = 'karoseri.purchase.request.line'
    _description = 'Item PR (Permintaan Pembelian) Karoseri'
    _order = 'id'

    request_id = fields.Many2one(
        'karoseri.purchase.request', string="PR",
        required=True, ondelete='cascade', index=True)
    currency_id = fields.Many2one(
        related='request_id.currency_id', store=True, readonly=True)

    product_id = fields.Many2one(
        'product.product', string="Barang / Jasa", required=True)
    description = fields.Char(string="Keterangan")
    quantity = fields.Float(string="Qty", default=1.0, required=True)
    uom_id = fields.Many2one('uom.uom', string="Satuan")
    vendor_id = fields.Many2one(
        'res.partner', string="Supplier",
        domain="[('supplier_rank', '>', 0)]",
        help="Supplier untuk item ini. Item dengan supplier berbeda akan "
             "dipisah jadi PO yang berbeda saat PR digenerate ke PO.")
    po_batch = fields.Char(
        string="Kelompok PO",
        help="Opsional, biarkan kosong jika tidak perlu dipisah manual "
             "(item kosong dengan supplier sama otomatis tetap jadi 1 PO). "
             "Isi label/kode (misal '1', 'A', 'urgent') pada item yang mau "
             "dipisah jadi PO sendiri walau supplier-nya sama dengan item "
             "lain — item dengan label yang sama akan digabung 1 PO.")
    estimated_price = fields.Monetary(
        string="Estimasi Harga Satuan", currency_field='currency_id')
    estimated_subtotal = fields.Monetary(
        string="Estimasi Subtotal", compute='_compute_estimated_subtotal',
        store=True, currency_field='currency_id')
    note = fields.Char(string="Catatan")

    purchase_order_line_id = fields.Many2one(
        'purchase.order.line', string="Baris PO", copy=False, readonly=True,
        help="Terisi otomatis begitu item ini sudah ditarik ke sebuah PO "
             "(baik lewat 'Buat PO' di PR, atau lewat 'Tambah dari PR' di "
             "form PO). Item yang sudah punya Baris PO tidak akan ditarik "
             "dua kali.")
    purchase_order_id = fields.Many2one(
        related='purchase_order_line_id.order_id', string="PO",
        store=True, readonly=True)
    is_used_in_po = fields.Boolean(
        string="Sudah di-PO-kan", compute='_compute_is_used_in_po', store=True)

    @api.depends('purchase_order_line_id')
    def _compute_is_used_in_po(self):
        for rec in self:
            rec.is_used_in_po = bool(rec.purchase_order_line_id)

    @api.depends('quantity', 'estimated_price')
    def _compute_estimated_subtotal(self):
        for rec in self:
            rec.estimated_subtotal = (rec.quantity or 0.0) * (rec.estimated_price or 0.0)

    def _prepare_po_line_vals(self, date_planned=None):
        """Siapkan dict order_line untuk purchase.order.line dari item PR ini."""
        self.ensure_one()
        return {
            'product_id': self.product_id.id,
            'name': self.description or self.product_id.display_name,
            'product_qty': self.quantity,
            'product_uom_id': self.uom_id.id or self.product_id.uom_id.id,
            'price_unit': self.estimated_price,
            'date_planned': date_planned or fields.Date.context_today(self),
        }

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for rec in self:
            if rec.product_id:
                rec.description = rec.product_id.display_name
                rec.uom_id = rec.product_id.uom_id
                rec.estimated_price = rec.product_id.standard_price
                if rec.request_id.vendor_id:
                    rec.vendor_id = rec.request_id.vendor_id
                elif rec.product_id.seller_ids:
                    rec.vendor_id = rec.product_id.seller_ids[0].partner_id
