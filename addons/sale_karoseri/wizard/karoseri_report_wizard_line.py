from odoo import _, fields, models
from odoo.exceptions import UserError


class KaroseriReportWizardLine(models.TransientModel):
    """Baris hasil Preview pada wizard Laporan Karoseri.

    Satu baris = satu baris data hasil filter (row_index menunjuk ke posisi
    baris tsb pada hasil query asli). Baris-baris ini ditampilkan sebagai
    HALAMAN LIST tersendiri (bukan lagi list di dalam popup form), supaya
    kalau datanya banyak (ratusan baris) enak di-scroll dan dicari lewat
    kotak Search bawaan Odoo (lihat karoseri_report_wizard_views.xml).

    Kolom col1..col10 hanya menyimpan TEKS tampilan (untuk preview),
    label tiap kolom di-override per jenis laporan lewat atribut `string`
    pada masing-masing list/search view. Nilai asli (angka/tanggal) diambil
    ulang dari row_index saat export, supaya format Excel-nya tetap rapi
    (number/date, bukan teks).

    Untuk export baris pilihan: centang baris (checkbox bawaan list view di
    kolom paling kiri) lalu pilih menu Action > "Export Data Terpilih ke
    Excel". Bisa juga pakai "Pilih semua X data" kalau jumlah data lebih
    dari satu halaman.
    """
    _name = 'karoseri.report.wizard.line'
    _description = 'Baris Preview Laporan Karoseri'
    _order = 'sequence, id'

    wizard_id = fields.Many2one(
        'karoseri.report.wizard', string="Wizard Laporan",
        required=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    row_index = fields.Integer(
        string="Index Baris", required=True,
        help="Posisi baris ini pada hasil query asli (dipakai saat export "
             "data terpilih agar nilai aslinya tetap akurat).")

    col1 = fields.Char(string="Kolom 1", readonly=True)
    col2 = fields.Char(string="Kolom 2", readonly=True)
    col3 = fields.Char(string="Kolom 3", readonly=True)
    col4 = fields.Char(string="Kolom 4", readonly=True)
    col5 = fields.Char(string="Kolom 5", readonly=True)
    col6 = fields.Char(string="Kolom 6", readonly=True)
    col7 = fields.Char(string="Kolom 7", readonly=True)
    col8 = fields.Char(string="Kolom 8", readonly=True)
    col9 = fields.Char(string="Kolom 9", readonly=True)
    col10 = fields.Char(string="Kolom 10", readonly=True)

    def action_export_selected(self):
        """Export baris-baris yang sedang dicentang di halaman List Preview
        (dipanggil lewat menu Action > "Export Data Terpilih ke Excel")."""
        if not self:
            raise UserError(_(
                'Centang minimal satu baris terlebih dahulu, lalu pilih '
                'menu Action > "Export Data Terpilih ke Excel".'))

        wizard = self.mapped('wizard_id')
        if len(wizard) != 1:
            raise UserError(_(
                'Baris yang dicentang harus berasal dari satu sesi Preview '
                'yang sama. Silakan buka ulang Preview dari menu laporan.'))

        return wizard._export_selected_lines(self)
