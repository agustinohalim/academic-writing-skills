"""Writing what check_rewrite.py and compare_panels.py produce: the Markdown report (printed when no
path is given) and, when asked, the same result as JSON. The JSON is written first and the report
last, so a run that fails to write removes the files it had written and prints no report.
"""

import contextlib
import json
import os

from markdown_output import write_markdown

from .galat import KeluaranGagal


def tulis_keluaran(laporan, jalur_laporan, data, jalur_json):
    """Writes both outputs; raises KeluaranGagal after removing the files this call wrote."""
    tertulis = []
    try:
        if jalur_json:
            tulis_berkas(jalur_json, json.dumps(data, ensure_ascii=False, indent=1), tertulis)
        tulis_laporan(jalur_laporan, "\n".join(laporan) + "\n", tertulis)
    except OSError as e:
        hapus(tertulis)
        raise KeluaranGagal(e) from e


def tulis_laporan(jalur, teks, tertulis):
    if jalur:
        tulis_berkas(jalur, teks, tertulis)
    else:
        write_markdown(None, teks)


def tulis_berkas(jalur, teks, tertulis):
    with open(jalur, "w", encoding="utf-8") as f:
        tertulis.append(jalur)
        f.write(teks)


def hapus(tertulis):
    for jalur in tertulis:
        with contextlib.suppress(OSError):  # best effort: the write error is what gets reported
            os.remove(jalur)
