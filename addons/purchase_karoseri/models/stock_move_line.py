from odoo import models, fields, api


class StockMoveLine(models.Model):
    """Extend stock.move.line untuk menambahkan penanda arah pergerakan
    (IN/OUT/Internal) yang ditampilkan pada Moves History (dipanggil dari
    smart button "Moves" pada LPB / Receipt).

    Arah ditentukan dari usage lokasi asal & lokasi tujuan, bukan dari
    picking_type, supaya tetap benar walau move-nya lintas picking
    (mis. Inventory Adjustment, Retur, dsb.):

    - Lokasi asal BUKAN internal & lokasi tujuan internal -> IN
      (mis. Vendors -> WH/Stock, Inventory adjustment -> WH/Stock)
    - Lokasi asal internal & lokasi tujuan BUKAN internal -> OUT
      (mis. WH/Stock -> Vendors/Customers)
    - Selain itu (internal -> internal, dsb.) -> Internal
    """
    _inherit = 'stock.move.line'

    karoseri_move_direction = fields.Selection(
        selection=[
            ('in', 'IN'),
            ('out', 'OUT'),
            ('internal', 'Internal'),
        ],
        string="IN/OUT",
        compute='_compute_karoseri_move_direction',
        store=True,
        help="Penanda arah pergerakan stock: IN (barang masuk ke lokasi "
             "internal, mis. penerimaan dari Vendor), OUT (barang keluar "
             "dari lokasi internal, mis. retur ke Vendor / pengiriman ke "
             "Customer), atau Internal (perpindahan antar lokasi internal).")

    @api.depends('location_id.usage', 'location_dest_id.usage')
    def _compute_karoseri_move_direction(self):
        for line in self:
            src_internal = line.location_id.usage == 'internal'
            dest_internal = line.location_dest_id.usage == 'internal'
            if dest_internal and not src_internal:
                line.karoseri_move_direction = 'in'
            elif src_internal and not dest_internal:
                line.karoseri_move_direction = 'out'
            else:
                line.karoseri_move_direction = 'internal'
