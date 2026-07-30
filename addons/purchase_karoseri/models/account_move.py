from odoo import models, fields, api


class AccountMove(models.Model):
    """Extend account.move untuk keperluan TTF (Tanda Terima Faktur).

    TTF dipakai untuk mencatat serah-terima fisik faktur/invoice dari
    supplier saat Vendor Bill diposting, sehingga bisa dilacak:
    PR -> PO -> LPB (Receipt) -> TTF (Vendor Bill) -> Retur.
    """
    _inherit = 'account.move'

    karoseri_ttf_number = fields.Char(
        string="No. TTF", copy=False, readonly=True, tracking=True,
        help="Nomor Tanda Terima Faktur, digenerate otomatis saat Vendor "
             "Bill/Nota Kredit dari supplier ini diposting (validasi).")
    karoseri_ttf_received_by = fields.Many2one(
        'res.users', string="Faktur Diterima Oleh",
        default=lambda self: self.env.user,
        help="User yang menerima fisik faktur/invoice dari supplier.")
    karoseri_ttf_received_date = fields.Date(
        string="Tanggal Faktur Diterima", default=fields.Date.context_today)
    karoseri_ttf_note = fields.Text(
        string="Catatan Penerimaan Faktur",
        help="Catatan tambahan saat faktur diterima, misal selisih jumlah, "
             "faktur pajak menyusul, dsb.")

    karoseri_pr_ids = fields.Many2many(
        'karoseri.purchase.request', string="PR Asal",
        compute='_compute_karoseri_pr_ids',
        help="PR (Permintaan Pembelian) asal, ditarik dari PO yang "
             "terhubung ke Vendor Bill ini.")

    @api.depends('line_ids.purchase_line_id')
    def _compute_karoseri_pr_ids(self):
        for move in self:
            orders = move.line_ids.purchase_line_id.order_id
            move.karoseri_pr_ids = orders.karoseri_pr_id | orders.karoseri_pr_ids

    def action_post(self):
        res = super().action_post()
        for move in self:
            if (move.move_type in ('in_invoice', 'in_refund')
                    and not move.karoseri_ttf_number):
                move.karoseri_ttf_number = self.env['ir.sequence'].next_by_code(
                    'karoseri.ttf') or 'New'
        return res

    def action_print_karoseri_ttf(self):
        self.ensure_one()
        return self.env.ref(
            'purchase_karoseri.action_report_karoseri_ttf').report_action(self)
