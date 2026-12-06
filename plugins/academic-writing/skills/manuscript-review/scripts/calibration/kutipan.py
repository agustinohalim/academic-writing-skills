"""Whether a reviewer's quote points at the text a planter changed.

Both texts are normalised by verify_quotes.normal() and compared word by word, case ignored. They
meet when they share a run of whole words at least PANJANG_MIN characters long that holds a word
the planting changed: a word of the planted span absent from the original span or, for an inserted
sentence (no original span), any of its words. A quote sharing only unchanged words with the
planted span, or a fragment such as " patient" inside "patients", does not meet it.
"""

import re

from verify_quotes import normal

PANJANG_MIN = 20
KATA = re.compile(r"\w+(?:[.,']\w+)*")


def kutipan_bertemu(kutipan, sebelum, sesudah):
    berubah = {kata for kata, _, _ in token(sesudah)} - {kata for kata, _, _ in token(sebelum)}
    return any(panjang >= PANJANG_MIN and berubah & set(kata)
               for kata, panjang in runtun_bersama(token(kutipan), token(sesudah)))


def token(teks):
    """(word, start, end) for each word of the normalised, lower-cased text."""
    return [(m.group(0), m.start(), m.end()) for m in KATA.finditer(normal(teks).lower())]


def runtun_bersama(kutipan, teks):
    """Each maximal shared run of words: (its words, its length in the quote's characters)."""
    for i, j in awal_runtun(kutipan, teks):
        k = 1
        while i + k < len(kutipan) and j + k < len(teks) and kutipan[i + k][0] == teks[j + k][0]:
            k += 1
        yield [kata for kata, _, _ in kutipan[i:i + k]], kutipan[i + k - 1][2] - kutipan[i][1]


def awal_runtun(a, b):
    return [(i, j) for i in range(len(a)) for j in range(len(b))
            if a[i][0] == b[j][0] and not (i and j and a[i - 1][0] == b[j - 1][0])]
