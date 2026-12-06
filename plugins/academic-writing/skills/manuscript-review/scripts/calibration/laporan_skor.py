"""The Markdown report of score_planted.py: detection rate k/K, one row per planted defect, detection
per type, detection per role (every FULL_PANEL role listed, also those that caught nothing), and the
defects hit only at minor severity, listed apart as seen but under-rated.
"""

from decision_rules import FULL_PANEL

from .penilaian import per_jenis, per_peran, terdeteksi


def laporan_skor(kunci, deteksi):
    return ([f"# Panel calibration: {terdeteksi(deteksi)}/{len(deteksi)} planted defects detected",
             "", f"Planted from {kunci['source']} (seed {kunci['seed']}).", ""]
            + tabel_cacat(deteksi) + tabel_jenis(deteksi) + tabel_peran(deteksi)
            + daftar_kurang_dinilai(deteksi))


def tabel_cacat(deteksi):
    return (["## Defects", "", "| ID | Type | Section | Line | Detected | Roles | Severity |",
             "|---|---|---|---|---|---|---|"]
            + [f"| {d.cacat['id']} | {d.cacat['type']} | {d.cacat['section'] or '-'} | "
               f"{d.cacat['line']} | {'yes' if d.peran else 'no'} | {', '.join(d.peran) or '-'} | "
               f"{d.keparahan or '-'} |" for d in deteksi])


def tabel_jenis(deteksi):
    return (["", "## Detection per type", "", "| Type | Detected |", "|---|---|"]
            + [f"| {jenis} | {kena}/{total} |"
               for jenis, (kena, total) in per_jenis(deteksi).items()])


def tabel_peran(deteksi):
    tangkapan = per_peran(deteksi)
    peran = FULL_PANEL + sorted(set(tangkapan) - set(FULL_PANEL))
    return (["", "## Detection per role", "", "| Role | Caught |", "|---|---|"]
            + [f"| {p} | {tangkapan.get(p, 0)}/{len(deteksi)} |" for p in peran])


def daftar_kurang_dinilai(deteksi):
    kurang = [d for d in deteksi if d.keparahan == "minor"]
    return (["", f"## Seen but under-rated ({len(kurang)}): hit only at minor severity", ""]
            + [f"- {d.cacat['id']} {d.cacat['type']} (L{d.cacat['line']}; roles: "
               f"{', '.join(d.peran)})" for d in kurang])
