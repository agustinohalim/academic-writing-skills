"""The check report in Markdown: profile summary, the measure table, the marker words the author
never used, and the closing statement that these are comparisons, not errors."""

from .banding import Aturan, Temuan, TemuanPenanda, aturan_bahasa, dapat_dibandingkan
from .laju import LAJU_ORANG_PERTAMA, LAJU_PENGUAT, LAJU_PISAH, LAJU_RAGU, LAJU_TRANSISI
from .profil import Profil, Rentang
from .ukuran import (PANJANG_CV, PANJANG_RATA, PORSI_NARASI, PORSI_PANJANG, PORSI_PASIF,
                     PORSI_PENDEK, Ukuran)

PENUTUP = ("These are comparisons with your own earlier writing, not errors. "
           "Revise in your own words or keep the text.")
DALAM_RENTANG = "within your range"
TAK_DIBANDINGKAN = "not compared: nothing to measure in the draft or in your samples"
TANPA_NILAI = "—"
LABEL = {
    PANJANG_CV: "Sentence-length variation (CV)",
    PANJANG_RATA: "Mean sentence length (words)",
    PORSI_PANJANG: "Long sentences (share)",
    PORSI_PENDEK: "Short sentences (share)",
    LAJU_TRANSISI: "Transition openers per 1000 words",
    LAJU_RAGU: "Hedges per 1000 words",
    LAJU_PENGUAT: "Boosters per 1000 words",
    LAJU_PISAH: "Em dashes per 1000 words",
    LAJU_ORANG_PERTAMA: "First person per 1000 words",
    PORSI_NARASI: "Narrative citations (share)",
    PORSI_PASIF: "Passive sentences (share, approximate)",
}
PERSEN = (PORSI_PANJANG, PORSI_PENDEK, PORSI_NARASI, PORSI_PASIF)


def laporan(profil: Profil, ukuran: Ukuran, temuan: list[Temuan],
            penanda: list[TemuanPenanda]) -> str:
    bagian = kepala(profil) + tabel(profil, ukuran, temuan) + daftar_penanda(penanda)
    return "\n".join(bagian + ["", PENUTUP]) + "\n"


def kepala(profil: Profil) -> list[str]:
    kata = sum(satu.kata for satu in profil.sampel)
    nama = ", ".join(f"{satu.nama} ({satu.kata} words)" for satu in profil.sampel)
    return ["# Style profile check", "",
            f"Profile: {len(profil.sampel)} samples, {kata} words, language {profil.bahasa}, "
            f"built {profil.tanggal}.", f"Samples: {nama}.", ""]


def tabel(profil: Profil, ukuran: Ukuran, temuan: list[Temuan]) -> list[str]:
    catatan = {satu.kunci: satu.catatan for satu in temuan}
    baris = [baris_tabel(aturan, profil, ukuran, catatan)
             for aturan in aturan_bahasa(profil.bahasa)]
    return [f"Draft: {ukuran.kata} words; {len(temuan)} measures outside your range.", "",
            "| Measure | Draft | Your range | Note |", "|---|---|---|---|", *baris, ""]


def baris_tabel(aturan: Aturan, profil: Profil, ukuran: Ukuran, catatan: dict[str, str]) -> str:
    draf = nilai_teks(aturan.kunci, ukuran.angka.get(aturan.kunci))
    rentang = rentang_teks(aturan.kunci, profil.rentang.get(aturan.kunci))
    biasa = DALAM_RENTANG if dapat_dibandingkan(aturan, ukuran, profil) else TAK_DIBANDINGKAN
    return f"| {LABEL[aturan.kunci]} | {draf} | {rentang} | {catatan.get(aturan.kunci, biasa)} |"


def daftar_penanda(penanda: list[TemuanPenanda]) -> list[str]:
    baris = [f"- {satu.kata}: {satu.jumlah} ({', '.join(f'L{nomor}' for nomor in satu.baris)})"
             for satu in penanda]
    return ["## Marker words absent from your samples", "", *(baris or ["None."])]


def rentang_teks(kunci: str, rentang: Rentang | None) -> str:
    if rentang is None:
        return TANPA_NILAI
    return f"{nilai_teks(kunci, rentang.minimum)}–{nilai_teks(kunci, rentang.maksimum)}"


def nilai_teks(kunci: str, nilai: float | None) -> str:
    if nilai is None:
        return TANPA_NILAI
    return f"{nilai:.0%}" if kunci in PERSEN else f"{nilai:.2f}"
