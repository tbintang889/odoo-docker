{
    'name': 'Surat Penawaran Karoseri',
    'version': '19.0.12.0.0',
    'category': 'Sales',
    'summary': 'Custom Surat Penawaran / SPK Karoseri untuk Sale Order',
    'description': """
        Menambahkan field Data Teknik Karoseri (Jenis, Model, Type, Kapasitas, Twistlock, dll)
        ke Sale Order, beserta laporan cetak (QWeb) yang formatnya niru Surat Penawaran
        karoseri (kop surat perusahaan, data teknik, cara pembayaran, tanda tangan).

        Menu "Laporan Karoseri" (Laporan Penawaran, SPK, WO, SPKP, dan Laporan Gabungan
        alur Penawaran -> SPK -> WO -> SPKP), masing-masing dengan filter tanggal,
        customer, status, dan tombol Export ke Excel (.xlsx).
    """,
    'author': 'Custom',
    'depends': ['sale', 'sale_management'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/sale_order_views.xml',
        'report/report_karoseri_templates.xml',
        'report/report_karoseri_actions.xml',
        'report/report_spk_templates.xml',
        'report/report_spk_actions.xml',
        'report/report_wo_templates.xml',
        'report/report_wo_actions.xml',
        'report/report_spkp_templates.xml',
        'report/report_spkp_actions.xml',
        'views/mandor_views.xml',
        'views/spk_views.xml',
        'views/wo_views.xml',
        'views/spkp_views.xml',
        'views/karoseri_report_wizard_views.xml',
        'views/karoseri_report_menus.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
