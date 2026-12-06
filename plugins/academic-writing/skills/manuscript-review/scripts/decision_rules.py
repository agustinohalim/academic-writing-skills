"""Decision and submission-readiness rules of a consolidated review (references/decision-rules.md).

putuskan() says how much revision the paper needs; kesiapan() says whether it should go to the
named journal now. MIN_SIGNIFICANCE and MIN_ORIGINALITY are 3 = "typical solid submission to the
target journal" (finding-schema.md): below that the editor is being asked to send an under-typical
paper to reviewers. The recorded case, and why the decision alone was not enough, is in
decision-rules.md, "Why readiness". FULL_PANEL is also the panel the late-finding guard requires of
the previous review (late_findings.py).
"""

FULL_PANEL = ["editor", "methods", "domain", "presentation", "devils-advocate"]
MIN_SIGNIFICANCE = 3
MIN_ORIGINALITY = 3


def putuskan(kl, skor, mesin_berat):
    kritis = [c for c in kl if c["severity"] == "critical"]
    mayor = [c for c in kl if c["severity"] == "major"]
    alasan = []
    med = {d: v["median"] for d, v in skor.items()}
    if any(c["consensus"] >= 2 for c in kritis):
        alasan.append("a critical issue raised independently by two or more roles")
    if med.get("originality", 5) <= 2 and med.get("significance", 5) <= 2:
        alasan.append("median originality and significance both at or below 2")
    if alasan:
        return "Reject in current form", alasan
    if kritis:
        alasan.append(f"{len(kritis)} critical issue(s) from a single role")
    if len(mayor) >= 3:
        alasan.append(f"{len(mayor)} major issues")
    if alasan:
        return "Major revision", alasan
    if mayor or mesin_berat:
        return "Minor revision", [f"{len(mayor)} major issue(s)",
                                  f"{mesin_berat} machine blocker(s)"]
    return "Accept with polishing", ["no critical or major issue"]


def kesiapan(keputusan, panel, ruang, galat):
    """Returns a list of (condition, passed, detail); ready only if all pass."""
    med = {d: v["median"] for d, v in panel.skor.items()}
    sig, ori = med.get("significance"), med.get("originality")
    kurang = [r for r in FULL_PANEL if r not in panel.peran_jalan]
    meja, mesin_berat = panel.meja, jumlah_berat(ruang.mesin)
    return [
        ("Full panel ran (all five roles)", not kurang,
         "all five" if not kurang else f"missing: {', '.join(kurang)}"),
        ("Decision is not 'Reject in current form'", keputusan != "Reject in current form",
         keputusan),
        ("Editor would send it to reviewers",
         bool(meja) and meja.get("verdict") == "send_to_review",
         f"{meja.get('verdict')}: {meja.get('reason')}" if meja
         else "editor role gave no desk verdict"),
        (f"Median significance >= {MIN_SIGNIFICANCE}", sig is not None and sig >= MIN_SIGNIFICANCE,
         "not scored" if sig is None else f"{sig:.1f}"),
        (f"Median originality >= {MIN_ORIGINALITY}", ori is not None and ori >= MIN_ORIGINALITY,
         "not scored" if ori is None else f"{ori:.1f}"),
        ("Fit evidence for the target journal (journal_fit.md)", ruang.ada_fit,
         "present" if ruang.ada_fit else "absent: re-run prepare_review.py with --fit"),
        ("No heavy machine finding", mesin_berat == 0, f"{mesin_berat} heavy"),
        ("No schema errors (every output file usable)", not galat,
         "none" if not galat else f"{len(galat)}, first: {galat[0]}"),
    ]


def jumlah_berat(mesin):
    return sum(1 for m in mesin if m["weight"] == "heavy")


def semua_lolos(syarat):
    return all(lolos for _, lolos, _ in syarat)
