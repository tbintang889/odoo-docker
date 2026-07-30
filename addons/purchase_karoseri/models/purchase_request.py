from odoo import models, fields, api
from odoo.exceptions import UserError


class KaroseriPurchaseRequest(models.Model):
    """PR (Permintaan Pembelian / Purchase Request) internal per Divisi.

    Alur: Draft -> Submitted (diajukan) -> Approved / Rejected
          -> (kalau Approved) Purchased, generate purchase.order.
    """
    _name = 'karoseri.purchase.request'
    _description = 'PR (Permintaan Pembelian) Karoseri'
    _order = 'id desc'
    _rec_name = 'name'

    name = fields.Char(
        string="Nomor PR", default='New', copy=False, readonly=True)

    request_date = fields.Date(
        string="Tanggal Permintaan", default=fields.Date.context_today, required=True)
    required_date = fields.Date(string="Tanggal Dibutuhkan")

    department = fields.Char(string="Divisi / Departemen", required=True)
    requested_by = fields.Many2one(
        'res.users', string="Diminta Oleh",
        default=lambda self: self.env.user, required=True)

    vendor_id = fields.Many2one(
        'res.partner', string="Supplier Default",
        domain="[('supplier_rank', '>', 0)]",
        help="Opsional: dipakai sebagai default supplier saat menambah item "
             "baru. Supplier final tetap ditentukan per-item di tab Item, "
             "dan PR akan otomatis dipecah jadi beberapa PO kalau ada lebih "
             "dari 1 supplier.")

    company_id = fields.Many2one(
        'res.company', string="Company",
        default=lambda self: self.env.company, required=True)
    currency_id = fields.Many2one(
        related='company_id.currency_id', store=True, readonly=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Diajukan'),
        ('approved', 'Disetujui'),
        ('rejected', 'Ditolak'),
        ('purchased', 'Sudah Jadi PO'),
        ('cancelled', 'Dibatalkan'),
    ], string="Status", default='draft', required=True, copy=False, tracking=True)

    reason = fields.Text(string="Alasan / Keperluan")
    reject_reason = fields.Text(string="Alasan Penolakan")

    approved_by = fields.Many2one(
        'res.users', string="Disetujui Oleh", readonly=True, copy=False)
    approved_date = fields.Datetime(
        string="Tanggal Disetujui", readonly=True, copy=False)

    line_ids = fields.One2many(
        'karoseri.purchase.request.line', 'request_id', string="Item Barang/Jasa")
    line_count = fields.Integer(compute='_compute_line_count')

    estimated_total = fields.Monetary(
        string="Estimasi Total", compute='_compute_estimated_total',
        store=True, currency_field='currency_id')

    purchase_order_ids = fields.One2many(
        'purchase.order', 'karoseri_pr_id', string="Purchase Order")
    purchase_count = fields.Integer(compute='_compute_purchase_count')

    @api.depends('line_ids')
    def _compute_line_count(self):
        for rec in self:
            rec.line_count = len(rec.line_ids)

    @api.depends('line_ids.estimated_subtotal')
    def _compute_estimated_total(self):
        for rec in self:
            rec.estimated_total = sum(rec.line_ids.mapped('estimated_subtotal'))

    @api.depends('purchase_order_ids')
    def _compute_purchase_count(self):
        for rec in self:
            rec.purchase_count = len(rec.purchase_order_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'karoseri.purchase.request') or 'New'
        return super().create(vals_list)

    # --- Alur status ---

    def action_submit(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError("Tambahkan minimal 1 item barang/jasa sebelum mengajukan PR.")
            rec.state = 'submitted'

    def action_approve(self):
        for rec in self:
            rec.write({
                'state': 'approved',
                'approved_by': self.env.user.id,
                'approved_date': fields.Datetime.now(),
            })

    def action_reject(self):
        for rec in self:
            rec.state = 'rejected'

    def action_reset_to_draft(self):
        for rec in self:
            rec.write({
                'state': 'draft',
                'approved_by': False,
                'approved_date': False,
            })

    def action_cancel(self):
        for rec in self:
            rec.state = 'cancelled'

    # --- Generate PO ---

    def action_create_po(self):
        self.ensure_one()
        if self.state != 'approved':
            raise UserError("PR harus berstatus 'Disetujui' sebelum bisa dibuat PO.")
        if not self.line_ids:
            raise UserError("PR ini belum punya item barang/jasa.")

        lines_no_vendor = self.line_ids.filtered(lambda l: not l.vendor_id)
        if lines_no_vendor:
            raise UserError(
                "Setiap item harus punya Supplier sebelum membuat PO.\n"
                "Item belum ada supplier: %s" % ", ".join(
                    lines_no_vendor.mapped(lambda l: l.product_id.display_name or '-'))
            )

        lines_already_used = self.line_ids.filtered('purchase_order_line_id')
        if lines_already_used:
            raise UserError(
                "Sebagian item PR ini sudah ditarik ke PO lain: %s" % ", ".join(
                    lines_already_used.mapped(lambda l: l.product_id.display_name or '-'))
            )

        # Kelompokkan item per (supplier, kelompok PO manual) -> 1 PO per grup.
        # Pakai list (bukan recordset) supaya urutan item per grup terjaga,
        # karena nanti dipetakan balik ke order_line PO berdasarkan urutan.
        po_created = self.env['purchase.order']
        groups = {}
        group_order = []
        for line in self.line_ids:
            key = (line.vendor_id.id, line.po_batch or '')
            if key not in groups:
                groups[key] = []
                group_order.append(key)
            groups[key].append(line)

        for key in group_order:
            vendor_partner_id, batch_label = key
            lines_of_group = groups[key]
            order_lines = [
                (0, 0, line._prepare_po_line_vals(self.required_date))
                for line in lines_of_group
            ]

            origin = self.name
            if batch_label:
                origin = "%s (%s)" % (self.name, batch_label)

            po = self.env['purchase.order'].create({
                'partner_id': vendor_partner_id,
                'company_id': self.company_id.id,
                'origin': origin,
                'karoseri_pr_id': self.id,
                'karoseri_pr_ids': [(4, self.id)],
                'order_line': order_lines,
            })
            for line, po_line in zip(lines_of_group, po.order_line):
                line.purchase_order_line_id = po_line.id
            po_created |= po

        self.state = 'purchased'

        if len(po_created) == 1:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Purchase Order',
                'res_model': 'purchase.order',
                'view_mode': 'form',
                'res_id': po_created.id,
            }
        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Order (%s PO dibuat)' % len(po_created),
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('id', 'in', po_created.ids)],
            'context': {'create': False},
        }

    def action_view_purchase_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Order',
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.purchase_order_ids.ids)],
            'context': {'create': False},
        }
