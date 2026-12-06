"""Tests for manuscript-proofreading/scripts/style_profile.py and its profil_gaya package. Standard
library only; the .docx sample is built with zipfile, and no test needs pdftotext (its absence is
simulated).

    python -m unittest discover tests
"""

import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "academic-writing", "skills", "manuscript-proofreading",
                       "scripts")
sys.path.insert(0, SCRIPTS)
import profil_gaya  # noqa: E402
import style_profile  # noqa: E402

KALIMAT_KHAS = "The nurse counted seventeen paper cranes on the windowsill."
SAMPEL_EN = (
    "We recorded the heart rate of forty adults during a quiet morning session. The recordings "
    f"were short. {KALIMAT_KHAS} Each participant sat still for ten minutes while the device "
    "stored one value per beat, and the nurse wrote down anything unusual that happened in the "
    "room. Noise was rare.\n\nAfter the session we removed beats that the device had marked as "
    "artefacts, which left most recordings intact and a few with long gaps that we could not "
    "fill. Lee et al. (2019) handled gaps the same way. We kept the rest.\n",
    "Our second cohort came from a rural clinic. Travel took most of the day, so the visits were "
    "scheduled early and the clinic staff prepared the room before we arrived with the equipment "
    "and the consent forms. It rained. The signals from this group were cleaner than we expected "
    "(Smith, 2020).\n\nWe asked why. One explanation is that the rural participants walked to the "
    "clinic and sat down rested, while the urban group often came straight from work in a hurry "
    "and needed several minutes before their heart rate settled into a steady pattern.\n",
    "The analysis used the same steps for both groups. First, we computed the mean interval for "
    "each five-minute window. Then we compared windows across the morning, looking for drift "
    "that could come from posture, caffeine, or the slow warming of the room over two hours. "
    "Drift was small.\n\nA reader may ask whether five minutes is long enough. Earlier work used "
    "the same length [4], and our results did not change when we tried windows of three or seven "
    "minutes, which suggests the choice matters less than the cleaning of artefacts. That was "
    "reassuring.\n",
)
SAMPEL_ID = (
    "Kami merekam denyut jantung empat puluh orang dewasa pada pagi hari. Rekaman ini pendek dan "
    "sebagian besar bersih dari gangguan yang biasanya muncul di klinik.\n",
    "Data dari klinik desa ternyata lebih bersih daripada data kota. Salah satu sebabnya adalah "
    "peserta yang datang dengan berjalan kaki dan duduk tenang sebelum perekaman dimulai.\n",
    "Analisis memakai langkah yang sama untuk kedua kelompok. Kami menghitung rata-rata interval "
    "untuk setiap jendela lima menit dan membandingkan jendela itu sepanjang pagi.\n",
)
KALIMAT_SERAGAM = ("Moreover, we delve into the recorded signals of every adult in the study to "
                   "describe how each heart rate changed.")
DRAF_SERAGAM = " ".join([KALIMAT_SERAGAM] * 6) + "\n"
DRAF_SEPERTI_SAMPEL = (f"# Draft\n\n{SAMPEL_EN[1]}\n## References\n\n"
                       "Smith, A. (2020). Delve into the tapestry of rural clinics. J. Health.\n")
DAFTAR_PUSTAKA = ("\n## References\n\n"
                  "Lee, B. (2019). Delve into the intricate tapestry of beats. J. Cardiol. 12.\n")


def tulis(folder: str, nama: str, isi: str) -> str:
    jalur = os.path.join(folder, nama)
    with open(jalur, "w", encoding="utf-8") as berkas:
        berkas.write(isi)
    return jalur


def docx(jalur: str, paragraf: list[str]) -> None:
    ruang_nama = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    badan = "".join(f"<w:p><w:r><w:t>{teks}</w:t></w:r></w:p>" for teks in paragraf)
    with zipfile.ZipFile(jalur, "w") as arsip:
        arsip.writestr("word/document.xml", f'<?xml version="1.0"?><w:document {ruang_nama}>'
                                            f"<w:body>{badan}</w:body></w:document>")


def jalankan(argv: list[str]) -> tuple[int, str, str]:
    keluaran, galat = io.StringIO(), io.StringIO()
    with redirect_stdout(keluaran), redirect_stderr(galat):
        kode = style_profile.main(argv)
    return kode, keluaran.getvalue(), galat.getvalue()


class Folder(unittest.TestCase):
    def setUp(self):
        self.sementara = tempfile.TemporaryDirectory()
        self.folder = self.sementara.name
        self.addCleanup(self.sementara.cleanup)

    def sampel(self, isi: tuple[str, ...], awalan: str = "sampel") -> list[str]:
        return [tulis(self.folder, f"{awalan}{nomor}.md", teks) for nomor, teks in enumerate(isi)]

    def bangun(self, berkas: list[str]) -> tuple[dict, str]:
        jalur_profil = os.path.join(self.folder, "profil.json")
        kode, _, galat = jalankan(["build", *berkas, "--out", jalur_profil])
        self.assertEqual(kode, 0, galat)
        with open(jalur_profil, encoding="utf-8") as berkas_profil:
            return json.load(berkas_profil), galat

    def periksa(self, draf: str) -> tuple[int, str]:
        self.bangun(self.sampel(SAMPEL_EN))
        self.jalur_draf = tulis(self.folder, "draf.md", draf)
        self.jalur_profil = os.path.join(self.folder, "profil.json")
        kode, laporan, _ = jalankan(["check", self.jalur_draf, "--profile", self.jalur_profil])
        return kode, laporan


class BangunProfil(Folder):
    def test_profil_tanpa_teks_sampel(self):
        profil, _ = self.bangun(self.sampel(SAMPEL_EN))
        with open(os.path.join(self.folder, "profil.json"), encoding="utf-8") as berkas:
            isi = berkas.read()
        self.assertNotIn(KALIMAT_KHAS, isi)
        self.assertNotIn("paper cranes", isi)
        self.assertEqual([sampel["nama"] for sampel in profil["sampel"]],
                         ["sampel0.md", "sampel1.md", "sampel2.md"])
        self.assertEqual(profil["bahasa"], "en")

    def test_daftar_pustaka_diabaikan(self):
        tanpa, _ = self.bangun(self.sampel(SAMPEL_EN[:1], "tanpa"))
        dengan, _ = self.bangun(self.sampel((SAMPEL_EN[0] + DAFTAR_PUSTAKA,), "dengan"))
        self.assertEqual(dengan["sampel"][0]["kata"], tanpa["sampel"][0]["kata"])
        self.assertEqual(dengan["sampel"][0]["penanda"]["delve"], 0)
        self.assertEqual(dengan["sampel"][0]["penanda"]["tapestry"], 0)

    def test_sampel_indonesia_terdeteksi(self):
        profil, _ = self.bangun(self.sampel(SAMPEL_ID))
        self.assertEqual(profil["bahasa"], "id")
        self.assertIn("krusial", profil["sampel"][0]["penanda"])

    def test_kurang_dari_tiga_sampel_memperingatkan(self):
        _, galat = self.bangun(self.sampel(SAMPEL_EN[:2]))
        self.assertIn("2 samples", galat)
        self.assertIn("the range is thin; findings will be noisy", galat)

    def test_sampel_docx_lewat_docx_text(self):
        jalur_docx = os.path.join(self.folder, "sampel.docx")
        docx(jalur_docx, [paragraf.strip() for paragraf in SAMPEL_EN[0].split("\n\n")])
        dari_docx, _ = self.bangun([jalur_docx])
        dari_md, _ = self.bangun(self.sampel(SAMPEL_EN[:1]))
        self.assertEqual(dari_docx["sampel"][0]["nama"], "sampel.docx")
        self.assertGreater(dari_docx["sampel"][0]["kata"], 0)
        self.assertEqual(dari_docx["sampel"][0]["kata"], dari_md["sampel"][0]["kata"])

    def test_ekstensi_tak_dikenal_keluar_2(self):
        jalur = tulis(self.folder, "sampel.rtf", SAMPEL_EN[0])
        kode, _, galat = jalankan(["build", jalur, "--out", os.path.join(self.folder, "p.json")])
        self.assertEqual(kode, 2)
        self.assertIn("sampel.rtf", galat)
        self.assertEqual(len(galat.strip().splitlines()), 1)


class PeriksaDraf(Folder):
    def test_draf_seragam_memicu_cv_transisi_penanda(self):
        _, laporan = self.periksa(DRAF_SERAGAM)
        self.assertIn("| rhythm more uniform than your own writing |", laporan)
        self.assertIn("more sentence-initial transitions than you use", laporan)
        self.assertIn("- delve: 6 (L1)", laporan)
        self.assertNotIn("- moreover", laporan.lower())

    def test_draf_seperti_sampel_tanpa_temuan(self):
        _, laporan = self.periksa(DRAF_SEPERTI_SAMPEL)
        self.assertIn("0 measures outside your range", laporan)
        self.assertIn("## Marker words absent from your samples\n\nNone.", laporan)
        profil = profil_gaya.muat_profil(self.jalur_profil)
        ukuran = profil_gaya.ukur(profil_gaya.prosa_berkas(self.jalur_draf), profil.bahasa)
        self.assertEqual(profil_gaya.bandingkan(ukuran, profil), [])
        self.assertEqual(profil_gaya.penanda_baru(ukuran, profil), [])

    def test_periksa_keluar_0_dengan_temuan(self):
        kode, laporan = self.periksa(DRAF_SERAGAM)
        self.assertEqual(kode, 0)
        self.assertRegex(laporan, r"Draft: \d+ words; [1-9]\d* measures outside your range")
        self.assertIn("These are comparisons with your own earlier writing, not errors.", laporan)


TEKS_PDF = (
    "International Journal of\nINTELLIGENT SYSTEMS\nKeywords: heart rate, deep learning, CNN\n"
    "1. Introduction\nWe recorded the heart rate of forty adults during a quiet session and "
    "kept every beat that the device\n\nJOURNAL, 2023, 11(4s), 558-564 | 559\n\n"
    "marked as clean.\n3.1. Dataset. The data came from a public archive of long recordings.\n"
    "TABLE 1.\nModel\nAcc\n0.91\n")


class TeksPolos(unittest.TestCase):
    def test_kepala_tabel_dan_judul_dibuang(self):
        prosa = profil_gaya.teks.prosa_dari(TEKS_PDF, polos=True)
        self.assertEqual([satu.text for satu in prosa.kalimat],
                         ["We recorded the heart rate of forty adults during a quiet session and "
                          "kept every beat that the device marked as clean.",
                          "The data came from a public archive of long recordings."])

    def test_markdown_tidak_disaring(self):
        prosa = profil_gaya.teks.prosa_dari("It rained.\n\nWe stopped.\n")
        self.assertEqual([satu.text for satu in prosa.kalimat], ["It rained.", "We stopped."])


class GalatPemakaian(Folder):
    def pastikan_keluar_2(self, argv: list[str], nama: str) -> str:
        kode, _, galat = jalankan(argv)
        self.assertEqual(kode, 2, galat)
        self.assertIn(nama, galat)
        self.assertEqual(len(galat.strip().splitlines()), 1, galat)
        return galat

    def profil_sah(self) -> tuple[dict, str]:
        profil, _ = self.bangun(self.sampel(SAMPEL_EN))
        return profil, tulis(self.folder, "draf.md", SAMPEL_EN[0])

    def test_pdf_tanpa_pdftotext_keluar_2(self):
        jalur = os.path.join(self.folder, "sampel.pdf")
        with open(jalur, "wb") as berkas:
            berkas.write(b"%PDF-1.4\n")
        keluaran = os.path.join(self.folder, "p.json")
        with mock.patch("claim_check.sources.shutil.which", return_value=None):
            galat = self.pastikan_keluar_2(["build", jalur, "--out", keluaran], "sampel.pdf")
        self.assertIn(".txt", galat)
        self.assertFalse(os.path.exists(keluaran))

    def test_sampel_tak_terbaca_keluar_2(self):
        rusak = {"rusak.docx": b"bukan arsip zip", "rusak.md": b"\xff\xfe teks bukan UTF-8"}
        for nama, isi in rusak.items():
            with self.subTest(nama=nama):
                jalur = os.path.join(self.folder, nama)
                with open(jalur, "wb") as berkas:
                    berkas.write(isi)
                self.pastikan_keluar_2(["build", jalur, "--out", os.path.join(self.folder,
                                                                              "p.json")], nama)

    def test_tanpa_prosa_keluar_2(self):
        kosong = tulis(self.folder, "kosong.md", "# Judul\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
        self.pastikan_keluar_2(["build", kosong, "--out", os.path.join(self.folder, "p.json")],
                               "kosong.md")
        self.profil_sah()
        self.pastikan_keluar_2(["check", kosong, "--profile",
                                os.path.join(self.folder, "profil.json")], "kosong.md")

    def test_profil_tak_ada_keluar_2(self):
        _, draf = self.profil_sah()
        hilang = os.path.join(self.folder, "hilang.json")
        self.pastikan_keluar_2(["check", draf, "--profile", hilang], "hilang.json")

    def test_profil_rusak_keluar_2(self):
        profil, draf = self.profil_sah()
        rusak = {"bukan_json": "{not json", "tanpa_bidang": '{"versi": 1}', "daftar": "[]",
                 "bahasa_asing": json.dumps(profil | {"bahasa": "fr"}),
                 "versi_lain": json.dumps(profil | {"versi": 2})}
        for nama, isi in rusak.items():
            with self.subTest(nama=nama):
                jalur = tulis(self.folder, f"{nama}.json", isi)
                self.pastikan_keluar_2(["check", draf, "--profile", jalur], f"{nama}.json")

    def test_keluaran_tak_bisa_ditulis_keluar_2(self):
        _, draf = self.profil_sah()
        tak_ada = os.path.join(self.folder, "tak_ada", "keluaran")
        self.pastikan_keluar_2(["build", *self.sampel(SAMPEL_EN), "--out", tak_ada], "tak_ada")
        self.pastikan_keluar_2(["check", draf, "--profile", os.path.join(self.folder,
                                                                         "profil.json"),
                                "--out", tak_ada], "tak_ada")


if __name__ == "__main__":
    unittest.main()
