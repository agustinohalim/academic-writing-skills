"""The verdict report: counts per verdict and priority, heavy, light, and manual lists."""

from .priority import PRIORITIES
from .worksheet import VERDICTS

BLOCKING_VERDICTS = ("not_supported", "not_in_source")
MUST_JUDGE = ("high", "sample")
MISSING_SOURCE = ("not_found", "not_readable")
SENTENCE_LIMIT = 120


def invalid_verdicts(claims: list[dict]) -> list[str]:
    allowed = ", ".join(VERDICTS)
    return [f"{claim['id']}: verdict {claim['verdict']!r} is neither null nor one of {allowed}"
            for claim in claims if claim["verdict"] not in VERDICTS + (None,)]


def heavy_items(claims: list[dict]) -> list[dict]:
    return [claim for claim in claims
            if claim["verdict"] in BLOCKING_VERDICTS or _is_unchecked(claim)]


def report_md(claims: list[dict], problems: list[str]) -> str:
    lines = ["# Claim-to-source report", "", f"{len(claims)} claims.", ""] + _counts_table(claims)
    if problems:
        lines += ["", "## HEAVY: invalid verdicts", ""] + [f"- {problem}" for problem in problems]
    for verdict in BLOCKING_VERDICTS:
        lines += _claim_list(f"HEAVY: {verdict}", _with_verdict(claims, verdict))
    lines += _claim_list("HEAVY: not checked (high or sample, no verdict)",
                         [claim for claim in claims if _is_unchecked(claim)])
    lines += _claim_list("light: partial", _with_verdict(claims, "partial"))
    lines += _manual_list(claims)
    return "\n".join(lines) + "\n"


def _is_unchecked(claim: dict) -> bool:
    return claim["verdict"] is None and claim["priority"] in MUST_JUDGE


def _with_verdict(claims: list[dict], verdict: str | None) -> list[dict]:
    return [claim for claim in claims if claim["verdict"] == verdict]


def _counts_table(claims: list[dict]) -> list[str]:
    rows = ["| Verdict | " + " | ".join(PRIORITIES) + " |", "|---" * (len(PRIORITIES) + 1) + "|"]
    for verdict in VERDICTS + (None,):
        priorities = [claim["priority"] for claim in _with_verdict(claims, verdict)]
        counts = [str(priorities.count(priority)) for priority in PRIORITIES]
        rows.append(f"| {verdict or 'unjudged'} | " + " | ".join(counts) + " |")
    return rows


def _claim_list(title: str, claims: list[dict]) -> list[str]:
    if not claims:
        return []
    return ["", f"## {title}", ""] + [_claim_line(claim) for claim in claims]


def _claim_line(claim: dict) -> str:
    sentence = claim["sentence"][:SENTENCE_LIMIT]
    return f"- {claim['id']} L{claim['line']} [{claim['priority']}] {claim['citation']}: {sentence}"


def _manual_list(claims: list[dict]) -> list[str]:
    missing = {claim["entry"]: claim for claim in claims
               if claim["source_status"] in MISSING_SOURCE}
    if not missing:
        return []
    lines = ["", "## manual: source not found or not readable", ""]
    for entry, claim in missing.items():
        lines.append(f"- {claim['source_status']}: {entry} {claim['note']}".rstrip())
    return lines
