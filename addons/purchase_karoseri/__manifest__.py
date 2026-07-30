{
    'name': 'Permintaan Pembelian (PR) - Karoseri',
    'version': '19.0.1.0.0',
    'category': 'Purchases',
    'summary': 'PR (Purchase Request) internal per Divisi -> approval -> generate PO otomatis',
    'description': """
        Menambahkan alur Permintaan Pembelian (PR) internal:

        - Divisi mengajukan PR (draft) dengan daftar barang/jasa yang dibutuhkan
        - PR diajukan (submitted) -> disetujui/ditolak oleh Purchase Manager
        - PR yang disetujui bisa langsung digenerate jadi Purchase Order (PO)
          ke Supplier terpilih, tanpa perlu input ulang item satu-satu
        - PO yang dibuat tetap tercatat asal PR-nya, untuk tracing
          PR -> PO -> Receipt (LPB) -> Vendor Bill (TTF/Hutang) -> Retur,
          yang semuanya sudah dihandle modul Purchase + Purchase-Stock bawaan Odoo.
    """,
    'author': 'Custom',
    'depends': ['purchase', 'purchase_stock', 'account'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/purchase_request_views.xml',
        'views/purchase_order_views.xml',
        'views/stock_picking_views.xml',
        'views/account_move_views.xml',
        'report/report_karoseri_lpb.xml',
        'report/report_karoseri_ttf.xml',
        'report/report_karoseri_retur.xml',
        'views/purchase_karoseri_menus.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
