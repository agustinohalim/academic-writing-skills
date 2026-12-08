"""The report of compare_panels.py: a STABLE or MOVED title, the two workspaces and what the kind
holds fixed, a table item | baseline | control | moved?, the reasons, and a fixed "How to read this"
paragraph. json_stabilitas() is {"kind", "verdict", "reasons", "items"}.
"""

CARA_MEMBACA = ("A MOVED repeat means a verdict at this margin is within the panel's noise. A "
                "MOVED rewrite means the panel reacts to wording: check whether READY came from "
                "polish rather than from the science.")


def laporan_stabilitas(stabilitas):
    return ([f"# Panel stability ({stabilitas.jenis.nama}): {stabilitas.putusan}", "",
             f"Baseline: {stabilitas.ruang_dasar}. Control: {stabilitas.ruang_kontrol}. "
             f"Held fixed: {stabilitas.jenis.dipegang}.", ""]
            + tabel_butir(stabilitas.butir) + daftar_alasan(stabilitas.alasan)
            + ["", "## How to read this", "", CARA_MEMBACA])


def tabel_butir(butir):
    return (["| Item | Baseline | Control | Moved? |", "|---|---|---|---|"]
            + [f"| {b.nama} | {b.dasar} | {b.kontrol} | {'yes' if b.bergeser else 'no'} |"
               for b in butir])


def daftar_alasan(alasan):
    return (["", f"## Reasons ({len(alasan)})", ""]
            + ([f"- {sebab}" for sebab in alasan] or ["None: no item moved the verdict."]))


def json_stabilitas(stabilitas):
    return {"kind": stabilitas.jenis.nama, "verdict": stabilitas.putusan,
            "reasons": stabilitas.alasan,
            "items": [{"item": b.nama, "baseline": b.dasar, "control": b.kontrol,
                       "moved": b.bergeser} for b in stabilitas.butir]}
