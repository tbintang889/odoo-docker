from ast import literal_eval

from odoo import models, fields, api, _


class StockPicking(models.Model):
    """Extend stock.picking untuk keperluan LPB (Laporan Penerimaan Barang).

    Setiap penerimaan barang (incoming shipment) yang berasal dari PO akan
    otomatis dapat nomor LPB saat divalidasi (state -> done), sehingga bisa
    dilacak: PR -> PO -> LPB (Receipt) -> Vendor Bill.
    """
    _inherit = 'stock.picking'

    karoseri_lpb_number = fields.Char(
        string="No. LPB", copy=False, readonly=True, tracking=True,
        help="Nomor Laporan Penerimaan Barang, digenerate otomatis saat "
             "penerimaan barang dari supplier ini divalidasi.")
    karoseri_pr_id = fields.Many2one(
        'karoseri.purchase.request', string="PR Asal",
        related='purchase_id.karoseri_pr_id', store=True, readonly=True)
    karoseri_received_by = fields.Many2one(
        'res.users', string="Diterima Oleh",
        default=lambda self: self.env.user,
        help="User yang menerima/mengecek fisik barang saat kedatangan.")
    karoseri_lpb_note = fields.Text(
        string="Catatan Penerimaan",
        help="Catatan tambahan saat penerimaan, misal kondisi barang, "
             "selisih qty, kerusakan kemasan, dsb.")

    # --- Retur Pembelian ---
    # Odoo bawaan sudah punya field `return_id` (Many2one stock.picking,
    # "Return of") yang otomatis terisi saat transfer ini dibuat lewat
    # wizard "Return" atas sebuah LPB. Field itu dipakai langsung sebagai
    # penanda "picking ini adalah retur", tanpa perlu field boolean baru.
    karoseri_retur_number = fields.Char(
        string="No. Retur", copy=False, readonly=True, tracking=True,
        help="Nomor Retur Pembelian, digenerate otomatis saat pengiriman "
             "retur barang ke supplier ini divalidasi.")
    karoseri_retur_reason = fields.Text(
        string="Alasan Retur",
        help="Alasan pengembalian barang ke supplier, misal barang rusak, "
             "salah kirim, atau tidak sesuai PO.")

    def button_validate(self):
        res = super().button_validate()
        for picking in self:
            if (picking.picking_type_code == 'incoming'
                    and picking.state == 'done'
                    and not picking.karoseri_lpb_number):
                picking.karoseri_lpb_number = self.env['ir.sequence'].next_by_code(
                    'karoseri.lpb') or 'New'
                picking._karoseri_auto_create_ttf()
            if (picking.return_id
                    and picking.state == 'done'
                    and not picking.karoseri_retur_number):
                picking.karoseri_retur_number = self.env['ir.sequence'].next_by_code(
                    'karoseri.retur') or 'New'
        return res

    def _karoseri_auto_create_ttf(self):
        """Otomatis membuat & memposting Vendor Bill (TTF) begitu barang
        pada LPB ini diterima, selama PO terkait memang sudah siap
        ditagih (invoice_status == 'to invoice').

        Dibungkus try/except supaya kegagalan pembuatan/posting bill
        (misal data pajak/akun belum lengkap) tidak ikut membatalkan
        proses validasi penerimaan barang yang sudah terjadi.
        """
        self.ensure_one()
        order = self.purchase_id
        if not order or order.invoice_status != 'to invoice':
            return
        try:
            existing_bills = order.invoice_ids
            order.action_create_invoice()
            new_bills = (order.invoice_ids - existing_bills).filtered(
                lambda m: m.state == 'draft')
            if new_bills:
                new_bills.action_post()
        except Exception as e:
            self.message_post(
                body=_("TTF tidak berhasil dibuat otomatis dari LPB ini: %s") % e)

    def action_print_karoseri_lpb(self):
        self.ensure_one()
        return self.env.ref(
            'purchase_karoseri.action_report_karoseri_lpb').report_action(self)

    def action_print_karoseri_retur(self):
        self.ensure_one()
        return self.env.ref(
            'purchase_karoseri.action_report_karoseri_retur').report_action(self)

    # --- Override tombol smart button "Moves" ---
    def action_view_moves_history_karoseri(self):
        """Override tombol smart button "Moves" pada form Receipt/LPB.

        Standar Odoo 19 menghubungkan tombol ini ke
        `action_detailed_operations` (membuka Detailed Operations dari
        picking ini). Di sini kita ganti behavior-nya: bukannya membuka
        Detailed Operations, tombol akan membuka action bawaan
        "Moves History" (Inventory > Reporting > Moves History,
        `stock.stock_move_line_action`) namun didomain-kan berdasarkan
        product_id yang ada pada receipt yang sedang dibuka, bukan
        berdasarkan picking_id.

        - Jika receipt hanya memiliki 1 produk -> tampilkan seluruh
          history stock.move.line untuk produk tersebut (lintas semua
          transfer, bukan hanya transfer ini).
        - Jika receipt memiliki beberapa produk -> tampilkan seluruh
          history untuk semua product_id yang ada pada receipt tersebut,
          dikelompokkan per produk agar mudah dibaca.
        """
        self.ensure_one()

        # Catatan: `move_ids_without_package` sudah tidak ada di Odoo 19,
        # field yang tersedia pada stock.picking adalah `move_ids`.
        products = self.move_ids.product_id

        action = self.env['ir.actions.actions']._for_xml_id(
            'stock.stock_move_line_action')

        # Context bawaan action Moves History berupa string python-dict,
        # kita parse dulu supaya bisa ditambah tanpa menghapus default
        # (mis. 'search_default_done': 1, 'pivot_measures': [...]).
        context = action.get('context') or {}
        if isinstance(context, str):
            context = literal_eval(context)
        else:
            context = dict(context)

        if len(products) > 1:
            # Beberapa produk -> group by product agar rapi
            context['search_default_groupby_product_id'] = 1

        action['context'] = context
        action['domain'] = [('product_id', 'in', products.ids)]
        action['name'] = _('Moves History - %s') % (self.name or _('Receipt'))

        # Ganti list/tree view bawaan dengan list view kita yang punya
        # kolom tambahan "IN/OUT" (lihat view_move_line_list_moves_history_karoseri
        # di stock_picking_views.xml), tanpa mengubah view lain (form,
        # search, dsb.) yang sudah dibawa oleh action bawaan.
        karoseri_list_view = self.env.ref(
            'purchase_karoseri.view_move_line_list_moves_history_karoseri',
            raise_if_not_found=False)
        if karoseri_list_view:
            views = list(action.get('views') or [])
            new_views = []
            replaced = False
            for view_id, view_type in views:
                if view_type in ('list', 'tree'):
                    new_views.append((karoseri_list_view.id, view_type))
                    replaced = True
                else:
                    new_views.append((view_id, view_type))
            if not replaced:
                new_views.insert(0, (karoseri_list_view.id, 'list'))
            action['views'] = new_views
            action['view_mode'] = ','.join(v_type for _v_id, v_type in new_views)

        return action
