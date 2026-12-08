"""Runs every rewrite check on the lines of the original and of the rewrite: the heavy checks in the
report's order (numbers, citations, references, tables, headings, claim strength) and the light
findings.
"""

from typing import NamedTuple

from .isi import angka, baca_versi, baris_tabel, judul, pustaka, sitasi
from .kata import catatan_panjang, catatan_terlalu_mirip, cek_kekuatan
from .selisih import cek_himpunan, cek_urutan

HIMPUNAN = (("numbers", angka), ("citations", sitasi), ("references", pustaka))
URUTAN = (("tables", baris_tabel), ("headings", judul))


class HasilTulisan(NamedTuple):
    lolos: bool
    cek: list
    ringan: list


def periksa_tulisan(baris_asli, baris_ulang):
    asli, ulang = baca_versi(baris_asli), baca_versi(baris_ulang)
    cek = ([cek_himpunan(nama, ambil(asli), ambil(ulang)) for nama, ambil in HIMPUNAN]
           + [cek_urutan(nama, ambil(asli), ambil(ulang)) for nama, ambil in URUTAN]
           + [cek_kekuatan(asli, ulang)])
    catatan = (catatan_panjang(asli, ulang), catatan_terlalu_mirip(asli, ulang))
    return HasilTulisan(all(c.lolos for c in cek), cek, [c for c in catatan if c])
