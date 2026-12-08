"""The report.md lines for absence claims: the "Check." line under an issue whose absent terms the
manuscript mentions, and the two appendix sections review_report.lampiran() places before the
findings set aside: clusters the manuscript may contradict, and counted clusters that claim an
absence without search terms (ketiadaan.klaim_tanpa_istilah).
"""

from late_findings import terhitung

from .ketiadaan import klaim_tanpa_istilah

PENGANTAR_TANPA_ISTILAH = ("These absence claims were not checked; roles should give `absent` "
                           "terms.")


def baris_cek(klaster):
    """The "Check." line for one cluster entry, or [] when no absent term was found."""
    ketemu = klaster.get("absence_found") or []
    if not ketemu:
        return []
    sebutan = daftar_sebutan(ketemu, " at ", ", ")
    return [f"**Check.** The manuscript mentions {sebutan}; confirm the absence before acting.\n"]


def bagian_ketiadaan(kl):
    """Both appendix sections on absence claims, each omitted when empty."""
    return bagian_bertentangan(kl) + bagian_tanpa_istilah(kl)


def bagian_bertentangan(kl):
    bertentangan = [c for c in kl if c.get("absence_found")]
    if not bertentangan:
        return []
    return ([f"\n## Absence claims the manuscript may contradict ({len(bertentangan)})\n"]
            + [f"{butir_klaster(c)} — {daftar_sebutan(c['absence_found'], ': ', '; ')}"
               for c in bertentangan])


def bagian_tanpa_istilah(kl):
    tanpa_istilah = [c for c in kl if terhitung(c) and klaim_tanpa_istilah(c)]
    if not tanpa_istilah:
        return []
    return ([f"\n## Absence claimed without search terms ({len(tanpa_istilah)})\n",
             PENGANTAR_TANPA_ISTILAH + "\n"] + [butir_klaster(c) for c in tanpa_istilah])


def butir_klaster(klaster):
    return f"- ({', '.join(klaster['roles'])}) {klaster['title']}"


def daftar_sebutan(ketemu, penghubung, pemisah):
    """Each found term with its lines, "<term><penghubung>L1, L2", joined by pemisah."""
    return pemisah.join(sebutan_istilah(k, penghubung) for k in ketemu)


def sebutan_istilah(ketemu, penghubung):
    return f"{ketemu['term']}{penghubung}{', '.join(f'L{nomor}' for nomor in ketemu['lines'])}"
