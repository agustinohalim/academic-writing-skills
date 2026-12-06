"""The claims.json and claims.md worksheet: written by build, read back by report. A worksheet
that cannot be written, or a claims.json that is missing, unreadable, or lacks a claim's fields,
raises ClaimInputError."""

import json
import os

from .errors import ClaimInputError

VERDICTS = ("supported", "partial", "not_supported", "not_in_source")
CLAIMS_JSON, CLAIMS_MD = "claims.json", "claims.md"
REQUIRED_KEYS = frozenset({"id", "line", "sentence", "citation", "entry", "source_status",
                           "priority", "verdict", "note"})
QUOTE_LIMIT = 400
HOW_TO_JUDGE = f"""# Claim-to-source worksheet

Fill `verdict` and `note` for each claim in `{CLAIMS_JSON}`; this file is for reading only.
Judge only against the passages quoted here and the source itself, never from memory.

- `supported`: the source says what the sentence claims.
- `partial`: the source supports part of the claim, or a weaker version of it.
- `not_supported`: the source says something different, or the opposite.
- `not_in_source`: the source was read and the claim is not there.

High and sample claims must carry a verdict before `check_claims.py report` passes;
optional claims may stay null.
"""


def write_worksheet(claims: list[dict], out: str) -> None:
    worksheet = "\n\n".join([HOW_TO_JUDGE] + [_claim_md(claim) for claim in claims]) + "\n"
    try:
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, CLAIMS_JSON), "w", encoding="utf-8") as handle:
            json.dump(claims, handle, ensure_ascii=False, indent=2)
        with open(os.path.join(out, CLAIMS_MD), "w", encoding="utf-8") as handle:
            handle.write(worksheet)
    except OSError as error:
        raise ClaimInputError(f"cannot write the worksheet to {out}: {error}") from error


def load_claims(folder: str) -> list[dict]:
    path = os.path.join(folder, CLAIMS_JSON)
    if not os.path.isfile(path):
        raise ClaimInputError(f"not found: {path} (run check_claims.py build first)")
    try:
        with open(path, encoding="utf-8") as handle:
            claims = json.load(handle)
    except (OSError, ValueError) as error:
        raise ClaimInputError(f"cannot read {path}: {error}") from error
    _check_claims(claims, path)
    return claims


def _check_claims(claims: object, path: str) -> None:
    if not isinstance(claims, list):
        raise ClaimInputError(f"{path}: expected a JSON list of claims")
    for number, claim in enumerate(claims, 1):
        missing = REQUIRED_KEYS - claim.keys() if isinstance(claim, dict) else REQUIRED_KEYS
        if missing:
            raise ClaimInputError(f"{path}: claim {number} lacks {', '.join(sorted(missing))}")


def _claim_md(claim: dict) -> str:
    source = claim["source_status"]
    if claim["source"]:
        source = f"{claim['source']} ({source})"
    lines = [f"## {claim['id']} · {claim['priority']} · L{claim['line']}", "",
             f"Sentence: {claim['sentence']}", f"Citation: {claim['citation']}",
             f"Entry: {claim['entry'] or '(no matching reference entry)'}", f"Source: {source}", ""]
    lines += [_passage_md(passage) for passage in claim["passages"]] or ["No candidate passage."]
    lines += ["", f"Verdict: ⬜ ({' | '.join(VERDICTS)})"]
    return "\n".join(lines)


def _passage_md(passage: dict) -> str:
    text = passage["text"]
    quoted = text if len(text) <= QUOTE_LIMIT else text[:QUOTE_LIMIT - 1] + "…"
    return f"- p. {passage['page']} (score {passage['score']}): \"{quoted}\""
