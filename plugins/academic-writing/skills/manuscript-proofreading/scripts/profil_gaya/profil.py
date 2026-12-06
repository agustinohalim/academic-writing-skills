"""The author's profile: per-sample measures, the range across samples, and the profile file.
Stores file names (basename), word counts, and numbers only, never sample text. A profile file
that is missing, unreadable, or not shaped as build writes it raises BerkasTakTerpakai."""

import datetime
import json
import os
import statistics
from typing import NamedTuple

from .errors import BerkasTakTerpakai
from .leksikon import LEKSIKON
from .teks import baca_polos, tulis_teks
from .ukuran import Ukuran

PROFIL_RUSAK = (ValueError, KeyError, TypeError, AttributeError)
VERSI = 1
SAMPEL_MINIMUM = 3
KATA_MINIMUM = 3000


class Rentang(NamedTuple):
    rata: float
    minimum: float
    maksimum: float
    nilai: list[float]


class Sampel(NamedTuple):
    nama: str
    kata: int
    angka: dict[str, float]
    penanda: dict[str, float]


class Profil(NamedTuple):
    versi: int
    bahasa: str
    tanggal: str
    sampel: list[Sampel]
    rentang: dict[str, Rentang]


def bangun_profil(ukuran_sampel: list[tuple[str, Ukuran]], bahasa: str) -> Profil:
    sampel = [Sampel(os.path.basename(jalur), ukuran.kata, ukuran.angka,
                     {kata: hitungan.per_seribu for kata, hitungan in ukuran.penanda.items()})
              for jalur, ukuran in ukuran_sampel]
    return Profil(VERSI, bahasa, datetime.date.today().isoformat(), sampel,
                  rentang_sampel(sampel))


def rentang_sampel(sampel: list[Sampel]) -> dict[str, Rentang]:
    nilai_per_kunci: dict[str, list[float]] = {}
    for satu in sampel:
        for kunci, nilai in satu.angka.items():
            nilai_per_kunci.setdefault(kunci, []).append(nilai)
    return {kunci: Rentang(statistics.fmean(nilai), min(nilai), max(nilai), nilai)
            for kunci, nilai in nilai_per_kunci.items()}


def simpan_profil(profil: Profil, jalur: str) -> None:
    isi = profil._asdict() | {
        "sampel": [satu._asdict() for satu in profil.sampel],
        "rentang": {kunci: rentang._asdict() for kunci, rentang in profil.rentang.items()},
    }
    tulis_teks(jalur, json.dumps(isi, ensure_ascii=False, indent=2))


def muat_profil(jalur: str) -> Profil:
    try:
        return profil_dari_json(json.loads(baca_polos(jalur)))
    except OSError as galat:
        raise BerkasTakTerpakai(f"--profile: cannot read {jalur}: {galat}") from galat
    except PROFIL_RUSAK as galat:
        raise BerkasTakTerpakai(f"--profile: {jalur} is not a profile from build "
                                f"({type(galat).__name__}: {galat})") from galat


def profil_dari_json(data: dict[str, object]) -> Profil:
    if data["versi"] != VERSI:
        raise ValueError(f"version {data['versi']!r}, expected {VERSI}")
    if data["bahasa"] not in LEKSIKON:
        raise ValueError(f"language {data['bahasa']!r}, expected {' or '.join(LEKSIKON)}")
    return Profil(data["versi"], data["bahasa"], data["tanggal"],
                  [Sampel(**satu) for satu in data["sampel"]],
                  {kunci: Rentang(**rentang) for kunci, rentang in data["rentang"].items()})


def peringatan_tipis(profil: Profil) -> str | None:
    kata = sum(satu.kata for satu in profil.sampel)
    if len(profil.sampel) >= SAMPEL_MINIMUM and kata >= KATA_MINIMUM:
        return None
    return f"{len(profil.sampel)} samples, {kata} words: the range is thin; findings will be noisy"
