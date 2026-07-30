import re

from odoo import models, fields


class ResCompany(models.Model):
    _inherit = 'res.company'

    karoseri_tagline = fields.Text(
        string="Tagline Kop Surat",
        help="Baris tagline di bawah nama perusahaan, contoh:\n"
             "DUMP TRUK - FLAT/DROP/FIX SIDE - TANGKI - FLATDECK - BOX/WINGBOX\n"
             "TRAILER 20'/40'/45' - SELFLOADER - LOWBED - HIBLOW - DLL")
    karoseri_workshop_address = fields.Char(string="Alamat Workshop")
    karoseri_signature = fields.Binary(
        string="Tanda Tangan / Stempel Direktur",
        help="Gambar tanda tangan + stempel Direktur. Akan ditampilkan di kolom "
             "tanda tangan 'Direktur' pada dokumen Surat Penawaran, SPK, dan SPKP.")

    def _get_tagline_display(self):
        """Rapikan teks tagline kop surat: kasih spasi di sekitar '-',
        dan pecah jadi 2 baris (di kata 'TRAILER' kalau ada, atau di
        tengah) supaya tidak jadi satu baris panjang yang menyambung.
        Kalau admin sudah menulis dengan baris baru sendiri (Enter),
        format itu akan dihormati apa adanya."""
        self.ensure_one()
        text = (self.karoseri_tagline or '').strip()
        if not text:
            return ''
        if '\n' in text:
            return text
        normalized = re.sub(r'\s*-\s*', ' - ', text)
        normalized = ' '.join(normalized.split())
        upper = normalized.upper()
        if 'TRAILER' in upper:
            idx = upper.index('TRAILER')
            line1 = normalized[:idx].strip(' -')
            line2 = normalized[idx:].strip(' -')
            lines = [l for l in (line1, line2) if l]
        else:
            words = normalized.split(' ')
            mid = len(words) // 2 or 1
            lines = [' '.join(words[:mid]), ' '.join(words[mid:])]
        return '\n'.join(lines)
