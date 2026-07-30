from odoo import models, fields, api
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    karoseri_pr_id = fields.Many2one(
        'karoseri.purchase.request', string="PR Asal",
        readonly=True, copy=False,
        help="PR (Permintaan Pembelian) yang menghasilkan PO ini lewat "
             "tombol 'Buat PO' di PR.")

    karoseri_pr_ids = fields.Many2many(
        'karoseri.purchase.request', string="PR Terkait", copy=False,
        help="Semua PR yang itemnya sudah ditarik ke PO ini, baik lewat "
             "tombol 'Buat PO' di PR maupun lewat 'Tambah dari PR' di sini.")
    karoseri_pr_count = fields.Integer(
        string="Jumlah PR", compute='_compute_karoseri_pr_count')

    karoseri_add_pr_id = fields.Many2one(
        'karoseri.purchase.request', string="Tambah Item dari PR",
        domain="[('state', '=', 'approved'), ('line_ids.vendor_id', '=', partner_id)]",
        help="Pilih PR yang sudah Disetujui untuk menarik item-itemnya "
             "(yang belum dipakai di PO manapun dan supplier-nya sama "
             "dengan Supplier PO ini) ke Order Lines PO ini secara otomatis.")

    @api.depends('karoseri_pr_ids')
    def _compute_karoseri_pr_count(self):
        for rec in self:
            rec.karoseri_pr_count = len(rec.karoseri_pr_ids)

    def action_view_karoseri_pr(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'PR (Permintaan Pembelian)',
            'res_model': 'karoseri.purchase.request',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.karoseri_pr_ids.ids)],
            'context': {'create': False},
        }

    def action_add_pr_lines(self):
        self.ensure_one()
        pr = self.karoseri_add_pr_id
        if not pr:
            raise UserError("Pilih dulu PR yang mau ditambahkan itemnya.")
        if pr.state != 'approved':
            raise UserError("PR '%s' belum berstatus 'Disetujui'." % pr.name)
        if not self.partner_id:
            raise UserError("Pilih Supplier PO ini terlebih dahulu.")

        eligible_lines = pr.line_ids.filtered(
            lambda l: not l.purchase_order_line_id
            and l.vendor_id.id == self.partner_id.id
        )
        if not eligible_lines:
            raise UserError(
                "Tidak ada item di PR '%s' dengan Supplier '%s' yang belum "
                "dipakai di PO lain." % (pr.name, self.partner_id.display_name)
            )

        for line in eligible_lines:
            vals = line._prepare_po_line_vals()
            vals['order_id'] = self.id
            po_line = self.env['purchase.order.line'].create(vals)
            line.purchase_order_line_id = po_line.id

        if not self.karoseri_pr_id:
            self.karoseri_pr_id = pr.id
        if pr.id not in self.karoseri_pr_ids.ids:
            self.karoseri_pr_ids = [(4, pr.id)]
        if pr.name not in (self.origin or ''):
            self.origin = "%s, %s" % (self.origin, pr.name) if self.origin else pr.name

        if pr.state == 'approved' and all(pr.line_ids.mapped('purchase_order_line_id')):
            pr.state = 'purchased'

        self.karoseri_add_pr_id = False
        return True
