"""The Markdown report of check_response.py: summary counts, then one table row per finding
(reviewer · row · check · weight · detail), heavy findings first."""

from .findings import HEAVY, LIGHT, Finding

TABLE_HEADER = ["| Reviewer | Row | Check | Weight | Detail |", "|---|---|---|---|---|"]
ESCAPED_PIPE = "\\|"


def response_report(findings: list[Finding], row_count: int, comment_count: int | None) -> str:
    lines = ["# Response letter check", "", *summary_lines(findings, row_count, comment_count), ""]
    lines += findings_table(findings) if findings else ["No findings."]
    return "\n".join(lines) + "\n"


def summary_lines(findings: list[Finding], row_count: int, comment_count: int | None) -> list[str]:
    weights = [finding.weight for finding in findings]
    lines = [f"Response rows: {row_count}."]
    if comment_count is not None:
        lines.append(f"Reviewer comments: {comment_count}.")
    lines.append(f"Heavy findings: {weights.count(HEAVY)}. Light findings: {weights.count(LIGHT)}.")
    return lines


def findings_table(findings: list[Finding]) -> list[str]:
    heavy_first = sorted(findings, key=lambda finding: finding.weight != HEAVY)
    return TABLE_HEADER + [table_row(finding) for finding in heavy_first]


def table_row(finding: Finding) -> str:
    cells = [cell.replace("|", ESCAPED_PIPE) for cell in finding]
    return "| " + " | ".join(cells) + " |"
