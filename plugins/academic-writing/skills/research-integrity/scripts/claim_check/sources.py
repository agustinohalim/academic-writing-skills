"""The source file of a reference entry, and its text page by page. A PDF is read through a
cached extract, else pdftotext when installed, else a .txt extract beside it (also the fallback
when pdftotext fails); a source none of these can read is not_readable, with the reason."""

import os
import shutil
import subprocess
from typing import NamedTuple

import verify_references as vr

from .errors import ClaimInputError, PdfTextUnavailable

TEXT_EXTENSIONS = (".txt", ".md")
SOURCE_EXTENSIONS = TEXT_EXTENSIONS + (".pdf",)
PDFTOTEXT_MISSING = "install poppler's pdftotext or place a .txt extract next to the PDF"
TXT_ADVICE = "place a .txt extract next to the PDF"
PDFTOTEXT_TIMEOUT = 120
PAGE_BREAK = "\f"


class SourceText(NamedTuple):
    status: str
    pages: list[str]
    message: str


def locate_source(entry: dict, sources_dir: str, mapping: dict[str, str]) -> str | None:
    return _mapped_path(entry, mapping) or _folder_match(entry, sources_dir)


def read_source(path: str, text_dir: str) -> SourceText:
    try:
        return SourceText("found", _read_pages(_text_version(path, text_dir)), "")
    except PdfTextUnavailable as error:
        return SourceText("not_readable", [], str(error))
    except OSError as error:
        return SourceText("not_readable", [], f"cannot read {path}: {error}")


def _mapped_path(entry: dict, mapping: dict[str, str]) -> str | None:
    by_key = {vr.norm(key): path for key, path in mapping.items()}
    for key in (entry["doi"], f"{_surname(entry)} {entry['year']}"):
        if key and vr.norm(key) in by_key:
            return by_key[vr.norm(key)]
    return None


def _folder_match(entry: dict, sources_dir: str) -> str | None:
    surname, year = _surname(entry), str(entry["year"] or "")
    if not surname or not year:
        return None
    names = [name for name in sorted(os.listdir(sources_dir))
             if name.lower().endswith(SOURCE_EXTENSIONS)
             and surname in vr.norm(name) and year in name]
    names.sort(key=lambda name: name.lower().endswith(".pdf"))
    return os.path.join(sources_dir, names[0]) if names else None


def _surname(entry: dict) -> str:
    words = vr.norm(entry["author"]).split()
    return words[-1] if words else ""


def _text_version(path: str, text_dir: str) -> str:
    if path.lower().endswith(TEXT_EXTENSIONS):
        return path
    extract_path = _cache_path(path, text_dir)
    if os.path.isfile(extract_path):
        return extract_path
    sibling = os.path.splitext(path)[0] + ".txt"
    try:
        _extract_pdf_text(path, extract_path)
    except PdfTextUnavailable:
        if not os.path.isfile(sibling):
            raise
        return sibling
    return extract_path


def _cache_path(pdf_path: str, text_dir: str) -> str:
    return os.path.join(text_dir, os.path.splitext(os.path.basename(pdf_path))[0] + ".txt")


def _extract_pdf_text(pdf_path: str, text_path: str) -> None:
    if not shutil.which("pdftotext"):
        raise PdfTextUnavailable(PDFTOTEXT_MISSING)
    try:
        completed = subprocess.run(["pdftotext", "-layout", pdf_path, "-"], capture_output=True,
                                   timeout=PDFTOTEXT_TIMEOUT, check=True)
    except subprocess.TimeoutExpired as error:
        raise PdfTextUnavailable(f"pdftotext timed out after {PDFTOTEXT_TIMEOUT} s; "
                                 f"{TXT_ADVICE}") from error
    except subprocess.CalledProcessError as error:
        detail = " ".join((error.stderr or b"").decode("utf-8", errors="replace").split())
        raise PdfTextUnavailable(f"pdftotext failed (exit {error.returncode}): {detail}; "
                                 f"{TXT_ADVICE}") from error
    except OSError as error:
        raise PdfTextUnavailable(f"pdftotext could not run: {error}; {TXT_ADVICE}") from error
    try:
        os.makedirs(os.path.dirname(text_path), exist_ok=True)
        with open(text_path, "w", encoding="utf-8") as handle:
            handle.write(completed.stdout.decode("utf-8", errors="replace"))
    except OSError as error:
        raise ClaimInputError(f"cannot write the text cache {text_path}: {error}") from error


def _read_pages(text_path: str) -> list[str]:
    with open(text_path, encoding="utf-8", errors="replace") as handle:
        return handle.read().split(PAGE_BREAK)
