"""The Markdown report of check_retractions.py: counts per status, then one row per entry with its
notices and what to do."""

import datetime
import os
from collections import Counter

import verify_references as vr

HEAVY = ("retracted",)
ORDER = ("retracted", "concern", "corrected", "error", "no_doi", "clear")
ADVICE = {
    "retracted": "remove the citation, or cite the notice if the retraction itself is the point",
    "concern": "read the expression of concern; say so if the argument still rests on this work",
    "corrected": "cite the corrected version and check the notice",
    "clear": "",
    "no_doi": "check by hand; no title search, as a fuzzy match could attach a wrong retraction",
    "error": "network failure; run again",
}
REFERENCE_LIMIT = 90


def report_md(path: str, results: list[dict]) -> str:
    counts = Counter(result["status"] for result in results)
    lines = [f"# Retraction check: {os.path.basename(path)}", "",
             f"{len(results)} entries, checked against OpenAlex and Crossref, "
             f"{datetime.date.today().isoformat()}.", "", "| Status | Count |", "|---|---|"]
    lines += [f"| {status}{' (heavy)' if status in HEAVY else ''} | {counts[status]} |"
              for status in ORDER if counts[status]]
    lines += ["", "| # | Status | Reference | Notices | What to do |", "|---|---|---|---|---|"]
    lines += [_report_row(result) for result in results]
    return "\n".join(lines) + "\n"


def _report_row(result: dict) -> str:
    text = result["text"]
    reference = text if len(text) <= REFERENCE_LIMIT else text[:REFERENCE_LIMIT - 1] + "…"
    notices = "; ".join(f"{notice['kind']} {notice['doi']} ({notice['date']})"
                        for notice in result["notices"])
    advice = result["note"] or ADVICE[result["status"]]
    cells = [str(result["n"]), result["status"], reference, notices, advice]
    return "| " + " | ".join(vr.cell(value) for value in cells) + " |"
