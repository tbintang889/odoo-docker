import base64
import io
from datetime import date, datetime

from odoo import _, api, fields, models
from odoo.exceptions import UserError

try:
    import xlsxwriter
except ImportError:  # pragma: no cover - xlsxwriter selalu tersedia di Odoo
    xlsxwriter = None


REPORT_TYPES = [
    ('penawaran', 'Laporan Penawaran'),
    ('spk', 'Laporan SPK'),
    ('wo', 'Laporan WO'),
    ('spkp', 'Laporan SPKP'),
    ('gabungan', 'Laporan Gabungan'),
]


class KaroseriReportWizard(models.TransientModel):
    """Wizard filter untuk laporan Karoseri (Penawaran, SPK, WO, SPKP, dan
    Gabungan) dengan output Export ke Excel (.xlsx).

    Wizard ini hanya MEMBACA data lewat relasi yang sudah ada pada module
    (sale.order -> sale.order.spk -> sale.order.wo -> sale.order.spkp),
    tidak menambah relasi baru dan tidak mengubah alur bisnis yang ada.
    """
    _name = 'karoseri.report.wizard'
    _description = 'Wizard Laporan Karoseri (Export Excel)'

    # Preview sekarang dibuka sebagai halaman List tersendiri (dengan Search
    # & pager bawaan Odoo), jadi batas ini hanya jaring pengaman supaya
    # wizard sementara tidak membengkak kalau hasil filternya sangat besar.
    # Export Semua Data / Export Data Terpilih tetap memakai SELURUH data
    # hasil filter (tidak dibatasi angka ini).
    _PREVIEW_LIMIT = 5000

    report_type = fields.Selection(
        REPORT_TYPES, string="Jenis Laporan", required=True, default='penawaran')

    date_from = fields.Date(string="Dari Tanggal")
    date_to = fields.Date(string="Sampai Tanggal")
    partner_id = fields.Many2one('res.partner', string="Customer")
    state = fields.Selection(selection='_selection_state', string="Status Penawaran")

    preview_total = fields.Integer(string="Total Data Sesuai Filter", readonly=True)
    line_ids = fields.One2many(
        'karoseri.report.wizard.line', 'wizard_id', string="Preview & Pilihan Data")

    @api.model
    def _selection_state(self):
        return self.env['sale.order']._fields['state'].selection

    @api.onchange('report_type', 'date_from', 'date_to', 'partner_id', 'state')
    def _onchange_filters_reset_preview(self):
        # Preview jadi basi begitu filter diubah, kosongkan supaya user
        # tidak salah pilih data lama. Tekan tombol Preview lagi untuk refresh.
        self.line_ids = [(5, 0, 0)]
        self.preview_total = 0

    # ------------------------------------------------------------------
    # Domain & data helpers
    # ------------------------------------------------------------------
    def _get_order_domain(self):
        self.ensure_one()
        domain = []
        if self.date_from:
            domain.append(('date_order', '>=', self.date_from))
        if self.date_to:
            domain.append(('date_order', '<=', self.date_to))
        if self.partner_id:
            domain.append(('partner_id', '=', self.partner_id.id))
        if self.state:
            domain.append(('state', '=', self.state))
        return domain

    def _order_ids_from_filters(self):
        """Semua sale.order yang lolos filter tanggal/customer/status.
        Semua laporan turunan (SPK/WO/SPKP/Gabungan) memakai daftar ini
        sebagai dasar filter, lewat relasi sale_order_id yang sudah ada."""
        return self.env['sale.order'].search(self._get_order_domain()).ids

    def _state_labels(self):
        return dict(self._selection_state())

    def _get_report_builders(self):
        return {
            'penawaran': self._get_data_penawaran,
            'spk': self._get_data_spk,
            'wo': self._get_data_wo,
            'spkp': self._get_data_spkp,
            'gabungan': self._get_data_gabungan,
        }

    # ------------------------------------------------------------------
    # Data builders (satu per jenis laporan)
    # ------------------------------------------------------------------
    def _get_data_penawaran(self):
        orders = self.env['sale.order'].search(self._get_order_domain())
        labels = self._state_labels()
        headers = [
            'Nomor Penawaran', 'Tanggal Penawaran', 'Customer', 'Salesperson',
            'Jenis Karoseri', 'Jumlah Unit', 'Grand Total', 'Status',
        ]
        rows = []
        for o in orders:
            rows.append([
                o.name,
                o.date_order.date() if o.date_order else False,
                o.partner_id.display_name or '',
                o.user_id.name or '',
                o.jenis_karoseri or '',
                o.jumlah_unit or 0,
                o.grand_total_karoseri or o.amount_total or 0.0,
                labels.get(o.state, o.state),
            ])
        return headers, rows

    def _get_data_spk(self):
        order_ids = self._order_ids_from_filters()
        spks = self.env['sale.order.spk'].search([('sale_order_id', 'in', order_ids)])
        headers = [
            'Nomor Penawaran', 'Tanggal Penawaran', 'Customer', 'Nomor SPK',
            'Tanggal SPK', 'Jenis Karoseri', 'Jumlah Unit', 'Grand Total SPK',
        ]
        rows = []
        for s in spks:
            o = s.sale_order_id
            rows.append([
                o.name,
                o.date_order.date() if o.date_order else False,
                o.partner_id.display_name or '',
                s.nomor_spk or '',
                s.create_date.date() if s.create_date else False,
                s.jenis_karoseri or '',
                s.jumlah_unit or 0,
                s.grand_total_spk or 0.0,
            ])
        return headers, rows

    def _get_data_wo(self):
        order_ids = self._order_ids_from_filters()
        wos = self.env['sale.order.wo'].search([('sale_order_id', 'in', order_ids)])
        headers = [
            'Nomor Penawaran', 'Nomor SPK', 'Nomor WO', 'Tanggal WO',
            'Unit Ke', 'Customer',
        ]
        rows = []
        for w in wos:
            rows.append([
                w.sale_order_id.name or '',
                w.spk_id.nomor_spk or '',
                w.nomor_wo or '',
                w.create_date.date() if w.create_date else False,
                w.unit_ke or 0,
                w.sale_order_id.partner_id.display_name or '',
            ])
        return headers, rows

    def _get_data_spkp(self):
        order_ids = self._order_ids_from_filters()
        spkps = self.env['sale.order.spkp'].search([('sale_order_id', 'in', order_ids)])
        headers = [
            'Nomor Penawaran', 'Nomor SPK', 'Nomor WO', 'Nomor SPKP',
            'Tanggal SPKP', 'Nama Pemborong', 'Jangka Waktu (hari)', 'Grand Total SPKP',
        ]
        rows = []
        for p in spkps:
            rows.append([
                p.sale_order_id.name or '',
                p.spk_id.nomor_spk or '',
                p.wo_id.nomor_wo or '',
                p.nomor_spkp or '',
                p.create_date.date() if p.create_date else False,
                p.nama_pemborong or '',
                p.jangka_waktu_spkp or '',
                p.grand_total_spkp or 0.0,
            ])
        return headers, rows

    def _get_data_gabungan(self):
        """Laporan Gabungan: alur lengkap Penawaran -> SPK -> WO -> SPKP,
        mengikuti relasi one2many yang sudah ada (spk_ids/wo_ids/spkp_ids).
        Kalau satu tahap belum ada datanya (mis. SPK belum dibuat WO-nya),
        baris tetap ditampilkan dengan kolom tahap berikutnya kosong,
        supaya penawaran yang belum lanjut ke tahap berikutnya tetap
        kelihatan di laporan."""
        order_ids = self._order_ids_from_filters()
        orders = self.env['sale.order'].browse(order_ids)
        labels = self._state_labels()
        headers = [
            'Nomor Penawaran', 'Tanggal Penawaran', 'Customer',
            'Nomor SPK', 'Tanggal SPK',
            'Nomor WO', 'Tanggal WO',
            'Nomor SPKP', 'Tanggal SPKP',
            'Status',
        ]
        rows = []
        for o in orders:
            base = [
                o.name,
                o.date_order.date() if o.date_order else False,
                o.partner_id.display_name or '',
            ]
            status = labels.get(o.state, o.state)
            if not o.spk_ids:
                rows.append(base + ['', False, '', False, '', False, status])
                continue
            for s in o.spk_ids:
                spk_part = [s.nomor_spk or '', s.create_date.date() if s.create_date else False]
                if not s.wo_ids:
                    rows.append(base + spk_part + ['', False, '', False, status])
                    continue
                for w in s.wo_ids:
                    wo_part = [w.nomor_wo or '', w.create_date.date() if w.create_date else False]
                    if not w.spkp_ids:
                        rows.append(base + spk_part + wo_part + ['', False, status])
                        continue
                    for p in w.spkp_ids:
                        spkp_part = [
                            p.nomor_spkp or '',
                            p.create_date.date() if p.create_date else False,
                        ]
                        rows.append(base + spk_part + wo_part + spkp_part + [status])
        return headers, rows

    # ------------------------------------------------------------------
    # Excel builder
    # ------------------------------------------------------------------
    def _build_xlsx(self, sheet_title, headers, rows):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet((sheet_title or 'Laporan')[:31])

        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D9E1F2',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })
        text_format = workbook.add_format({'border': 1, 'valign': 'vcenter'})
        number_format = workbook.add_format({
            'border': 1, 'valign': 'vcenter', 'num_format': '#,##0.00',
        })
        date_format = workbook.add_format({
            'border': 1, 'valign': 'vcenter', 'num_format': 'dd-mm-yyyy',
        })

        worksheet.write_row(0, 0, headers, header_format)
        col_widths = [len(h) + 2 for h in headers]

        for row_idx, row in enumerate(rows, start=1):
            for col_idx, value in enumerate(row):
                if isinstance(value, bool):
                    worksheet.write(row_idx, col_idx, '', text_format)
                elif isinstance(value, (date, datetime)):
                    worksheet.write_datetime(row_idx, col_idx, value, date_format)
                elif isinstance(value, (int, float)):
                    worksheet.write_number(row_idx, col_idx, value, number_format)
                else:
                    worksheet.write(row_idx, col_idx, value or '', text_format)
                display = self._format_cell(value)
                col_widths[col_idx] = max(col_widths[col_idx], len(str(display)) + 2)

        for col_idx, width in enumerate(col_widths):
            worksheet.set_column(col_idx, col_idx, min(width, 45))

        worksheet.freeze_panes(1, 0)
        if rows:
            worksheet.autofilter(0, 0, len(rows), len(headers) - 1)

        workbook.close()
        output.seek(0)
        data = output.read()
        output.close()
        return data

    @staticmethod
    def _format_cell(value):
        """Format satu nilai cell mentah menjadi teks tampilan, dipakai
        bersama oleh Excel builder (lewat _build_xlsx) dan baris preview
        (karoseri.report.wizard.line)."""
        if isinstance(value, bool):
            return ''
        if isinstance(value, (date, datetime)):
            return value.strftime('%d-%m-%Y')
        if isinstance(value, (int, float)):
            return "{:,.2f}".format(value)
        return value or ''

    def _row_to_line_vals(self, row_index, row):
        """Konversi satu baris data mentah -> vals untuk karoseri.report.wizard.line
        (maks 10 kolom, sesuai jumlah kolom terbanyak yaitu Laporan Gabungan)."""
        vals = {'row_index': row_index, 'sequence': row_index}
        for i, value in enumerate(row[:10], start=1):
            vals['col%d' % i] = self._format_cell(value)
        return vals

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    # Halaman List Preview per jenis laporan: tiap jenis laporan punya
    # kolom yang berbeda, jadi tiap jenis punya list view + search view
    # sendiri (didefinisikan di karoseri_report_wizard_views.xml).
    _PREVIEW_LIST_VIEWS = {
        'penawaran': (
            'sale_karoseri.view_karoseri_report_wizard_line_list_penawaran',
            'sale_karoseri.view_karoseri_report_wizard_line_search_penawaran',
        ),
        'spk': (
            'sale_karoseri.view_karoseri_report_wizard_line_list_spk',
            'sale_karoseri.view_karoseri_report_wizard_line_search_spk',
        ),
        'wo': (
            'sale_karoseri.view_karoseri_report_wizard_line_list_wo',
            'sale_karoseri.view_karoseri_report_wizard_line_search_wo',
        ),
        'spkp': (
            'sale_karoseri.view_karoseri_report_wizard_line_list_spkp',
            'sale_karoseri.view_karoseri_report_wizard_line_search_spkp',
        ),
        'gabungan': (
            'sale_karoseri.view_karoseri_report_wizard_line_list_gabungan',
            'sale_karoseri.view_karoseri_report_wizard_line_search_gabungan',
        ),
    }

    def _open_preview_list_action(self):
        """Buka hasil Preview sebagai HALAMAN LIST tersendiri (bukan popup),
        lengkap dengan kotak Search & pager bawaan Odoo, supaya kalau
        datanya banyak (100+ baris) enak di-scroll dan dicari."""
        self.ensure_one()
        title_map = dict(REPORT_TYPES)
        list_view_xmlid, search_view_xmlid = self._PREVIEW_LIST_VIEWS[self.report_type]
        list_view = self.env.ref(list_view_xmlid)
        search_view = self.env.ref(search_view_xmlid)
        return {
            'type': 'ir.actions.act_window',
            'name': title_map[self.report_type],
            'res_model': 'karoseri.report.wizard.line',
            'view_mode': 'list',
            'views': [(list_view.id, 'list')],
            'search_view_id': [search_view.id, search_view.name],
            'domain': [('wizard_id', '=', self.id)],
            'context': {'create': False},
            'target': 'current',
        }

    def action_preview(self):
        """Hitung ulang data sesuai filter yang sedang dipilih, simpan
        sebagai baris preview (line_ids), lalu buka halaman List Preview-nya
        (lihat _open_preview_list_action). Dari halaman List itu user bisa
        Search, scroll/pager, centang baris, lalu Export Data Terpilih lewat
        menu Action -- atau langsung Export Semua Data dari wizard filter."""
        self.ensure_one()
        headers, rows = self._get_report_builders()[self.report_type]()
        preview_rows = rows[:self._PREVIEW_LIMIT]

        line_vals = [
            (0, 0, self._row_to_line_vals(idx, row))
            for idx, row in enumerate(preview_rows)
        ]
        self.write({
            'line_ids': [(5, 0, 0)] + line_vals,
            'preview_total': len(rows),
        })
        return self._open_preview_list_action()

    def action_export_excel(self):
        """Export SELURUH data hasil filter (mengabaikan centang pilihan),
        dipakai kalau user tidak butuh memilah baris satu per satu."""
        self.ensure_one()
        title_map = dict(REPORT_TYPES)
        title = title_map[self.report_type]
        headers, rows = self._get_report_builders()[self.report_type]()
        return self._export_rows(title, headers, rows)

    def _export_selected_lines(self, lines):
        """Export HANYA baris yang dicentang oleh user pada halaman List
        Preview (lihat karoseri.report.wizard.line.action_export_selected).
        Data asli (angka/tanggal) diambil ulang dari hasil query berdasarkan
        row_index masing-masing baris terpilih, supaya format Excel-nya
        tetap rapi (bukan string hasil format tampilan preview)."""
        self.ensure_one()
        title_map = dict(REPORT_TYPES)
        title = title_map[self.report_type] + ' (Pilihan)'
        headers, rows = self._get_report_builders()[self.report_type]()

        selected_indices = sorted(lines.mapped('row_index'))
        selected_rows = [rows[i] for i in selected_indices if i < len(rows)]
        if not selected_rows:
            raise UserError(_(
                'Data pilihan tidak ditemukan lagi (kemungkinan datanya '
                'sudah berubah). Silakan buka ulang "Preview" lalu coba lagi.'))

        return self._export_rows(title, headers, selected_rows)

    def _export_rows(self, title, headers, rows):
        if xlsxwriter is None:
            raise UserError(_(
                "Library 'xlsxwriter' tidak ditemukan di server, "
                "silakan hubungi administrator sistem."))

        content = self._build_xlsx(title, headers, rows)

        export_date = fields.Date.context_today(self).strftime('%d-%m-%Y')
        filename = "%s - %s.xlsx" % (title, export_date)

        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(content),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }
