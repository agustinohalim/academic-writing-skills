"""Builds a claim-to-source worksheet for a manuscript, and reports the verdicts filled into it.

A reference can exist, carry the right DOI, and still not say what the sentence citing it claims.
No script can judge that; this one makes the judgement cheap and traceable. `build` pairs every
citing sentence with the entry it cites, finds the source file, and quotes the three passages of
the source that share the most words and numbers with the claim. The model or the author then
fills a verdict per claim (supported, partial, not_supported, not_in_source) in claims.json,
judging only against the passages and the source, never from memory. `report` counts the
verdicts and lists what still blocks.

Priority: high for sentences in the Abstract, with a number, or with a comparison or novelty cue
("first", "outperform", "consistent with", "reported" ...); every 10th remaining citing sentence
is a deterministic 10 % sample; the rest are optional.

Sources: a --map JSON {"<doi or 'Surname Year'>": "relative/path.pdf"} first, otherwise a file in
--sources whose name holds the first author's surname and the year (.pdf, .txt, .md). PDFs are
read with poppler's pdftotext when it is installed; otherwise place a .txt extract beside the PDF.

Usage:
    python check_claims.py build naskah.md --sources pustaka/ --out cek_klaim/
    python check_claims.py build naskah.md --sources pustaka/ --out cek_klaim/ --map sumber.json
    python check_claims.py report cek_klaim/

Exit status (report): 1 when any claim is not_supported or not_in_source, any high or sample
claim is still unjudged, or a verdict is invalid; 0 otherwise. 2 on usage errors (both commands),
with one line on stderr naming the file: a manuscript or --sources folder not found, a manuscript
without a reference-list heading, a --map that is not a JSON object naming existing files, a
claims.json that is missing, unreadable, or lacks a claim's fields, or an output that cannot be
written. A PDF that pdftotext cannot read (failure, timeout) marks that source not_readable, with
the reason, and the build goes on.
"""

import argparse
import json
import os
import sys

import claim_check

REPORT_MD = "claims_report.md"


def build(manuscript: str, sources: str, out: str, map_path: str | None) -> int:
    _check_build_paths(manuscript, sources)
    mapping = _load_mapping(map_path) if map_path else {}
    claims = claim_check.collect_claims(manuscript, sources, mapping, os.path.join(out, "text"))
    claim_check.write_worksheet(claims, out)
    high = sum(claim["priority"] == "high" for claim in claims)
    print(f"{len(claims)} claims ({high} high); worksheet: {os.path.join(out, 'claims.md')}",
          file=sys.stderr)
    return 0


def _check_build_paths(manuscript: str, sources: str) -> None:
    if not os.path.isfile(manuscript):
        raise claim_check.ClaimInputError(f"not found: {manuscript}")
    if not os.path.isdir(sources):
        raise claim_check.ClaimInputError(f"--sources: not a folder: {sources}")


def _load_mapping(map_path: str) -> dict[str, str]:
    try:
        with open(map_path, encoding="utf-8") as handle:
            mapping = json.load(handle)
    except (OSError, ValueError) as error:
        raise claim_check.ClaimInputError(f"--map: cannot read {map_path}: {error}") from error
    if not isinstance(mapping, dict) or not all(isinstance(path, str) for path in mapping.values()):
        raise claim_check.ClaimInputError(f"--map: {map_path} must be a JSON object "
                                          "{\"<doi or 'Surname Year'>\": \"path\"}")
    base = os.path.dirname(os.path.abspath(map_path))
    resolved = {key: os.path.join(base, path) for key, path in mapping.items()}
    missing = [key for key, path in resolved.items() if not os.path.isfile(path)]
    if missing:
        raise claim_check.ClaimInputError(f"--map: {map_path}: no file for {missing[0]!r} "
                                          f"at {resolved[missing[0]]}")
    return resolved


def report(folder: str) -> int:
    claims = claim_check.load_claims(folder)
    problems = claim_check.invalid_verdicts(claims)
    report_path = os.path.join(folder, REPORT_MD)
    try:
        with open(report_path, "w", encoding="utf-8") as handle:
            handle.write(claim_check.report_md(claims, problems))
    except OSError as error:
        raise claim_check.ClaimInputError(f"cannot write {report_path}: {error}") from error
    heavy = claim_check.heavy_items(claims)
    print(f"{len(claims)} claims; {len(heavy)} heavy, {len(problems)} invalid verdicts; "
          f"report: {os.path.join(folder, REPORT_MD)}", file=sys.stderr)
    return 1 if heavy or problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Claim-to-source worksheet and verdict report.")
    commands = parser.add_subparsers(dest="command", required=True)
    build_command = commands.add_parser("build", help="write claims.json and claims.md")
    build_command.add_argument("manuscript")
    build_command.add_argument("--sources", required=True, help="folder holding the cited sources")
    build_command.add_argument("--out", required=True, help="folder for the worksheet")
    build_command.add_argument("--map", dest="map_path", help="JSON {doi or 'Surname Year': path}")
    report_command = commands.add_parser("report", help="check the verdicts in claims.json")
    report_command.add_argument("folder")
    args = parser.parse_args(argv)

    try:
        if args.command == "build":
            return build(args.manuscript, args.sources, args.out, args.map_path)
        return report(args.folder)
    except claim_check.ClaimInputError as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
