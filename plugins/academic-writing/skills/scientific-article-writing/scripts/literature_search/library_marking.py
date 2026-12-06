"""Marks search results already in the user's library: .bib (verify_references.parse_bib), .ris
(DO/TI/T1 lines, records end at ER), or a CSL-JSON .json list (DOI, title). A result is in the
library on DOI match (DOI_RE + clean_doi, case-insensitive), or on normalised title match
(verify_references.norm: lowercase, accents stripped, non-alphanumerics collapsed) when the result
or the library entry has no DOI. Two DOIs that differ mean two works, even under one title. A
library that cannot be read, has another extension, or is not a CSL-JSON list of objects with
string DOI and title raises SearchInputError."""

import json
import os
import re

import verify_references

from .errors import SearchInputError

RIS_FIELD = re.compile(r"^(DO|TI|T1)  - ?(.*?)\s*$", re.M)
RIS_RECORD_END = re.compile(r"^ER  -.*$", re.M)
RIS_FIELD_NAMES = {"DO": "doi", "TI": "title", "T1": "title"}


def load_library(path):
    extension = os.path.splitext(path)[1].lower()
    if extension not in READERS:
        raise SearchInputError(f"{path}: unsupported library format {extension or '(no extension)'}; "
                               f"use .bib, .ris or CSL-JSON .json")
    try:
        with open(path, encoding="utf-8-sig") as library_file:
            return library_index(READERS[extension](library_file.read()))
    except (OSError, ValueError) as error:
        raise SearchInputError(f"cannot read library {path}: {error}") from error


def library_index(entries):
    dois = {normal_doi(entry["doi"]) for entry in entries} - {None}
    titles_without_doi = title_set(entry for entry in entries if not normal_doi(entry["doi"]))
    return {"dois": dois, "titles": title_set(entries), "titles_without_doi": titles_without_doi}


def title_set(entries):
    return {verify_references.norm(entry["title"]) for entry in entries} - {""}


def mark_rows(rows, library):
    return [dict(row, in_library=in_library(row, library)) for row in rows]


def in_library(row, library):
    doi, title = normal_doi(row["doi"]), verify_references.norm(row["title"])
    if doi:
        return doi in library["dois"] or title in library["titles_without_doi"]
    return title in library["titles"]


def normal_doi(text):
    match = verify_references.DOI_RE.search(text or "")
    return verify_references.clean_doi(match.group(1)) if match else None


def read_bib(text):
    return [{"doi": entry["doi"], "title": entry["title"]}
            for entry in verify_references.parse_bib(text)]


def read_ris(text):
    records = RIS_RECORD_END.split(text)
    return [ris_entry(record) for record in records if RIS_FIELD.search(record)]


def ris_entry(record):
    fields = {}
    for tag, value in RIS_FIELD.findall(record):
        fields.setdefault(RIS_FIELD_NAMES[tag], value)
    return {"doi": fields.get("doi"), "title": fields.get("title", "")}


def read_csl_json(text):
    items = json.loads(text)
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError("CSL-JSON must be a list of objects")
    entries = [{"doi": item.get("DOI"), "title": item.get("title") or ""} for item in items]
    if not all(isinstance(entry["doi"] or "", str) and isinstance(entry["title"], str) for entry in entries):
        raise ValueError("CSL-JSON DOI and title must be strings")
    return entries


READERS = {".bib": read_bib, ".ris": read_ris, ".json": read_csl_json}
