"""Finding schema of the review role files (references/finding-schema.md).

Holds the fixed vocabularies a role file must use (dimensions, severities, desk verdicts) and
validasi(), which lists every way one findings/<role>.json breaks the schema. review_workspace.py
validates each role file with it; review_report.py takes the dimension order of the scorecard
from it. galat_landasan() checks the two optional fields a finding may carry for the grounding
checks (grounding/): "absent" search terms and a "literature_query"; a malformed one is a schema
error and the finding stays usable.
BERKAS_FINAL names the consolidated output that consolidate_review.py writes and diff_review.py and
late_findings.py read.
"""

DIMENSIONS = ["originality", "rigour", "evidence", "argument", "presentation", "literature",
              "significance"]
SEVERITIES = ["critical", "major", "minor"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
VERDICTS = ["send_to_review", "desk_reject"]
BERKAS_FINAL = "findings_final.json"
JUMLAH_ISTILAH = (1, 5)
PANJANG_ISTILAH_MIN = 3
JUMLAH_KATA_KUERI = (2, 15)


def validasi(role, data):
    galat = []
    if not isinstance(data, dict):
        return [f"{role}: top level must be an object"]
    for k in ("role", "scores", "findings"):
        if k not in data:
            galat.append(f"{role}: missing '{k}'")
    for d, v in (data.get("scores") or {}).items():
        if d not in DIMENSIONS:
            galat.append(f"{role}: unknown dimension '{d}'")
        elif not isinstance(v, (int, float)) or not 1 <= v <= 5:
            galat.append(f"{role}: score for {d} must be 1-5")
    for i, t in enumerate(data.get("findings") or []):
        for k in ("title", "severity", "dimension", "quote", "problem", "fix"):
            if not t.get(k):
                galat.append(f"{role} finding {i + 1}: missing '{k}'")
        if t.get("severity") not in SEVERITIES:
            galat.append(f"{role} finding {i + 1}: severity must be one of {SEVERITIES}")
        if t.get("dimension") not in DIMENSIONS:
            galat.append(f"{role} finding {i + 1}: dimension must be one of {DIMENSIONS}")
        galat += galat_landasan(role, i + 1, t)
    for i, n in enumerate(data.get("not_assessable") or []):
        if not isinstance(n, dict) or not n.get("question") or not n.get("missing"):
            galat.append(f"{role} not_assessable {i + 1}: needs 'question' and 'missing'")
    if role == "editor":
        dd = data.get("desk_decision")
        if not isinstance(dd, dict) or dd.get("verdict") not in VERDICTS or not dd.get("reason"):
            galat.append(f"editor: 'desk_decision' needs 'verdict' ({' or '.join(VERDICTS)}) "
                         "and 'reason'")
    return galat


def galat_landasan(role, nomor, temuan):
    """Schema errors of the finding's optional 'absent' and 'literature_query' fields."""
    awalan = f"{role} finding {nomor}"
    galat = []
    if "absent" in temuan and not daftar_istilah_sah(temuan["absent"]):
        galat.append(f"{awalan}: 'absent' must be a list of "
                     f"{JUMLAH_ISTILAH[0]}-{JUMLAH_ISTILAH[1]} search terms")
    if "literature_query" in temuan and not kueri_sah(temuan["literature_query"]):
        galat.append(f"{awalan}: 'literature_query' must be "
                     f"{JUMLAH_KATA_KUERI[0]}-{JUMLAH_KATA_KUERI[1]} words")
    return galat


def daftar_istilah_sah(daftar):
    terkecil, terbesar = JUMLAH_ISTILAH
    return (isinstance(daftar, list) and terkecil <= len(daftar) <= terbesar
            and all(istilah_sah(istilah) for istilah in daftar))


def istilah_sah(istilah):
    return isinstance(istilah, str) and len(istilah.strip()) >= PANJANG_ISTILAH_MIN


def kueri_sah(kueri):
    terkecil, terbesar = JUMLAH_KATA_KUERI
    return isinstance(kueri, str) and terkecil <= len(kueri.split()) <= terbesar
