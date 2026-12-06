"""Every numeric value in the results files: files named directly, and the .md, .txt, .csv,
.json, and .tsv files of a named folder (not recursive). Text is scanned as text, JSON and CSV
included. A token takes every reading it allows: 0,89 is 0.89 (decimal comma); 1.234 and 1,234
are both 1.234 and 1234; 1.234,5 is 1234.5; and 0.81,0.89 also gives 0.81 and 0.89, as a CSV
row does. values holds every reading, sorted; percents holds, sorted, the readings of tokens
printed with %, which state a percentage. A path that is missing, a folder that cannot be
listed, a file that cannot be read, or a list with no results file raises NumberInputError."""

import os
import re
from typing import NamedTuple

from .errors import NumberInputError, read_text

RESULT_SUFFIXES = (".md", ".txt", ".csv", ".json", ".tsv")
RESULT_TOKEN = re.compile(r"(?<![\w.])([-−–]?(?:\d+(?:[.,]\d+)*|[.,]\d+))(\s?%)?")
MINUS_SIGNS = ("-", "−", "–")
GROUPED_BY_DECIMAL_MARK = {
    ".": (re.compile(r"(?:\d{1,3}(?:,\d{3})+|\d*)(?:\.\d+)?"), ","),
    ",": (re.compile(r"(?:\d{1,3}(?:\.\d{3})+|\d*)(?:,\d+)?"), "."),
}
PLAIN_DECIMAL = re.compile(r"\d+(?:\.\d+)?|\.\d+")


class ResultValues(NamedTuple):
    files: list[str]
    values: list[float]
    percents: list[float]


def load_result_values(paths: list[str]) -> ResultValues:
    files = _result_files(paths)
    if not files:
        raise NumberInputError("--results: no results file found (.md, .txt, .csv, .json, .tsv)")
    scanned = [_scan(read_text(path)) for path in files]
    values = sorted(value for file_values, _ in scanned for value in file_values)
    percents = sorted(value for _, file_percents in scanned for value in file_percents)
    return ResultValues(files, values, percents)


def _result_files(paths: list[str]) -> list[str]:
    files = []
    for path in paths:
        files += _folder_files(path) if os.path.isdir(path) else [_existing_file(path)]
    return files


def _folder_files(folder: str) -> list[str]:
    return [os.path.join(folder, name) for name in _folder_names(folder)
            if name.lower().endswith(RESULT_SUFFIXES)
            and os.path.isfile(os.path.join(folder, name))]


def _folder_names(folder: str) -> list[str]:
    try:
        return sorted(os.listdir(folder))
    except OSError as error:
        raise NumberInputError(f"--results: cannot list {folder}: {error}") from error


def _existing_file(path: str) -> str:
    if not os.path.isfile(path):
        raise NumberInputError(f"--results: not found: {path}")
    return path


def _scan(text: str) -> tuple[list[float], list[float]]:
    values, percents = [], []
    for token in RESULT_TOKEN.finditer(text):
        readings = _readings(token.group(1))
        values += readings
        percents += readings if token.group(2) else []
    return values, percents


def _readings(token: str) -> list[float]:
    unsigned = token.lstrip("".join(MINUS_SIGNS))
    sign = -1.0 if unsigned != token else 1.0
    grouped = [_grouped_reading(unsigned, mark) for mark in GROUPED_BY_DECIMAL_MARK]
    parts = [float(part) for part in unsigned.split(",") if PLAIN_DECIMAL.fullmatch(part)]
    return [sign * reading for reading in set(grouped + parts) if reading is not None]


def _grouped_reading(unsigned: str, decimal_mark: str) -> float | None:
    pattern, group_mark = GROUPED_BY_DECIMAL_MARK[decimal_mark]
    if not pattern.fullmatch(unsigned):
        return None
    return float(unsigned.replace(group_mark, "").replace(decimal_mark, "."))
