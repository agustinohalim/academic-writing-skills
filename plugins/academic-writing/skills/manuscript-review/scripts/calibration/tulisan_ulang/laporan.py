"""The report of check_rewrite.py: a PASS or FAIL title, one table row per check, one section per
failing check listing what differs, and the light findings. json_tulisan() is the same result as
{"pass", "checks": [{"check", "passed", "details"}], "light"}.
"""


def laporan_tulisan(hasil):
    return ([f"# Presentation-only rewrite check: {'PASS' if hasil.lolos else 'FAIL'}", ""]
            + tabel_cek(hasil.cek)
            + [baris for cek in hasil.cek if not cek.lolos for baris in bagian_gagal(cek)]
            + bagian_ringan(hasil.ringan))


def tabel_cek(cek):
    return (["| Check | Result | Detail |", "|---|---|---|"]
            + [f"| {c.nama} | {'pass' if c.lolos else 'FAIL'} | {ringkasan(c)} |" for c in cek])


def ringkasan(cek):
    if not cek.rincian:
        return "same in both"
    return f"{len(cek.rincian)} difference(s), listed below"


def bagian_gagal(cek):
    return ["", f"## {cek.nama.capitalize()}", ""] + [f"- {baris}" for baris in cek.rincian]


def bagian_ringan(ringan):
    return (["", f"## Light findings ({len(ringan)})", ""]
            + ([f"- {catatan}" for catatan in ringan] or ["None."]))


def json_tulisan(hasil):
    return {"pass": hasil.lolos,
            "checks": [{"check": c.nama, "passed": c.lolos, "details": c.rincian}
                       for c in hasil.cek],
            "light": hasil.ringan}
