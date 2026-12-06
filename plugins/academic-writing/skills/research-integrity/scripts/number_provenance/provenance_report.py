"""The number-provenance report: summary counts (numbers checked, sourced, unsourced heavy and
light), the results files read, and a Markdown table line · section · number · context · weight.
findings_json gives the same content as a JSON-ready dict."""

import verify_references as vr

from .result_values import ResultValues
from .section_weight import HEAVY, LIGHT
from .unsourced_numbers import Finding, ManuscriptCheck

WEIGHT_LABEL = {HEAVY: "HEAVY", LIGHT: "light"}
TABLE_HEADER = ["| Line | Section | Number | Context | Weight |", "|---|---|---|---|---|"]


def report_md(manuscript: str, check: ManuscriptCheck, results: ResultValues) -> str:
    summary = _summary(check)
    lines = [f"# Number provenance: {manuscript}", "",
             f"- Numbers checked: {summary['checked']}",
             f"- Sourced: {summary['sourced']}",
             f"- Unsourced: {summary['unsourced_heavy']} HEAVY, {summary['unsourced_light']} light",
             "", "## Results files read", ""]
    lines += [f"- {path}" for path in results.files]
    lines += ["", "## Unsourced numbers", ""] + (_table(check.findings) or ["None."])
    return "\n".join(lines) + "\n"


def findings_json(manuscript: str, check: ManuscriptCheck, results: ResultValues) -> dict:
    return {"manuscript": manuscript, "results_files": results.files,
            "summary": _summary(check),
            "findings": [finding._asdict() for finding in check.findings]}


def _summary(check: ManuscriptCheck) -> dict[str, int]:
    heavy = sum(finding.weight == HEAVY for finding in check.findings)
    return {"checked": check.checked, "sourced": check.checked - len(check.findings),
            "unsourced_heavy": heavy, "unsourced_light": len(check.findings) - heavy}


def _table(findings: list[Finding]) -> list[str]:
    if not findings:
        return []
    return TABLE_HEADER + [
        f"| {finding.line} | {vr.cell(finding.section)} | {vr.cell(finding.token)} "
        f"| {vr.cell(finding.context)} | {WEIGHT_LABEL[finding.weight]} |"
        for finding in findings]
