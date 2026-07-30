from odoo import models, fields


class KaroseriDocumentMixin(models.AbstractModel):
    """Field & helper yang dipakai bersama di semua dokumen cetak karoseri
    (Surat Penawaran, SPK, WO, SPKP): nama tanda tangan, format rupiah,
    format persen, dan terbilang."""
    _name = 'karoseri.document.mixin'
    _description = 'Karoseri Shared Document Fields & Helpers'

    perusahaan_nama_custom = fields.Char(
        string="Nama Perusahaan (Custom)",
        help="Nama yang tampil di baris 'Perusahaan' pada dokumen cetak. "
             "Terisi otomatis dari nama Customer, tapi bisa diedit bebas.")
    ttd_kiri_nama = fields.Char(
        string="Nama Tanda Tangan Kiri (Internal)",
        help="Nama yang tampil di kolom tanda tangan pihak perusahaan "
             "(Direktur / Marketing) pada dokumen cetak. "
             "Terisi otomatis dari Salesperson, tapi bisa diedit bebas.")
    ttd_kanan_nama = fields.Char(
        string="Nama Tanda Tangan Kanan (Customer)",
        help="Nama yang tampil di kolom tanda tangan pihak customer (Menyetujui) "
             "pada dokumen cetak. Terisi otomatis dari nama Customer, "
             "tapi bisa diedit bebas.")

    def _format_rupiah(self, amount):
        amount = amount or 0.0
        formatted = "{:,.0f}".format(amount).replace(',', '.')
        return "Rp %s" % formatted

    def _format_percent(self, value):
        value = value or 0.0
        if value == int(value):
            return str(int(value))
        return ("%g" % value)

    def _format_number_plain(self, amount):
        amount = amount or 0.0
        return "{:,.0f}".format(amount).replace(',', '.')

    def _format_number_comma(self, amount):
        amount = amount or 0.0
        return "{:,.0f}".format(amount)

    def _terbilang_rupiah(self, amount):
        n = int(amount or 0)
        if n == 0:
            return "Nol Rupiah"
        if n < 0:
            return "Minus " + self._terbilang_rupiah(-n)
        words = self._terbilang_number(n)
        words = " ".join(words.split())
        return words.title() + " Rupiah"

    def _terbilang_number(self, n):
        satuan = ["", "satu", "dua", "tiga", "empat", "lima", "enam",
                  "tujuh", "delapan", "sembilan", "sepuluh", "sebelas"]
        if n < 12:
            return satuan[n]
        elif n < 20:
            return self._terbilang_number(n - 10) + " belas"
        elif n < 100:
            return self._terbilang_number(n // 10) + " puluh " + self._terbilang_number(n % 10)
        elif n < 200:
            return "seratus " + self._terbilang_number(n - 100)
        elif n < 1000:
            return self._terbilang_number(n // 100) + " ratus " + self._terbilang_number(n % 100)
        elif n < 2000:
            return "seribu " + self._terbilang_number(n - 1000)
        elif n < 1000000:
            return self._terbilang_number(n // 1000) + " ribu " + self._terbilang_number(n % 1000)
        elif n < 1000000000:
            return self._terbilang_number(n // 1000000) + " juta " + self._terbilang_number(n % 1000000)
        elif n < 1000000000000:
            return self._terbilang_number(n // 1000000000) + " miliar " + self._terbilang_number(n % 1000000000)
        else:
            return self._terbilang_number(n // 1000000000000) + " triliun " + self._terbilang_number(n % 1000000000000)
