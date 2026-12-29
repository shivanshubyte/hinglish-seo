"""Fix one-letter typos of listed English words, such as "tifin" for "tiffin".

A word is changed only if it is not a real word itself, and only one listed word is
close to it. When in doubt it is left alone, because a wrong join is worse than a miss.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from .lexicon import ENGLISH

DATA = Path(__file__).parent / "data"
SHORTEST = 5  # shorter words are one letter away from too many others
VOWELS = set("aeiouy")
SOUND_ALIKE = set("csz")


def one_edit(a: str, b: str, any_letter: bool = False) -> bool:
    """True if one small slip inside the word turns a into b.

    A slip is a missing or extra letter, two swapped neighbours, or a mixed-up vowel or
    c/s/z. The first and last letters must match, so service and services stay apart.
    With `any_letter`, any one letter may differ.
    """
    if a == b or a[0] != b[0] or a[-1] != b[-1]:
        return False
    if len(a) == len(b):
        diffs = [i for i in range(len(a)) if a[i] != b[i]]
        if len(diffs) == 1:
            pair = {a[diffs[0]], b[diffs[0]]}
            # In a word this short, a changed letter is too often another real word.
            return any_letter or len(a) > SHORTEST and (pair <= VOWELS or pair <= SOUND_ALIKE)
        return len(diffs) == 2 and diffs[1] == diffs[0] + 1 and a[diffs[0]:diffs[1] + 1] == (
            b[diffs[1]] + b[diffs[0]])
    if len(a) > len(b):
        a, b = b, a
    return len(b) - len(a) == 1 and any(b[:i] + b[i + 1:] == a for i in range(1, len(b) - 1))


@lru_cache(maxsize=1)
def _by_ends() -> dict[str, list[str]]:
    groups = defaultdict(list)
    for word in sorted(ENGLISH):
        if len(word) >= SHORTEST:
            groups[word[0] + word[-1]].append(word)
    return groups


def close_words(word: str, any_letter: bool = False) -> list[str]:
    """Return the listed English words that are one slip away."""
    if len(word) < SHORTEST:
        return []
    return [w for w in _by_ends().get(word[0] + word[-1], []) if one_edit(word, w, any_letter)]


def english_fingerprint() -> str:
    """Changes when the English word list changes, so a stale real-word file is noticed."""
    return hashlib.sha256(" ".join(sorted(ENGLISH)).encode()).hexdigest()[:16]


def _real_word_lines() -> list[str]:
    return (DATA / "real_words.txt").read_text(encoding="utf-8").splitlines()


def saved_fingerprint() -> str:
    return _real_word_lines()[0].removeprefix("# ")


@lru_cache(maxsize=1)
def real_words() -> frozenset[str]:
    """English words that look like typos of listed ones, such as horse and house."""
    return frozenset(_real_word_lines()[1:])


def hindi_spellings() -> list[frozenset[str]]:
    """The spellings of every word in the Hindi dictionary."""
    return [
        frozenset(s.partition(":")[0] for s in line.partition("\t")[2].split())
        for name in ("hindi_words.tsv", "extra_words.tsv")
        for line in (DATA / name).read_text(encoding="utf-8").splitlines()
    ]


def meant_word(word: str) -> str | None:
    """Return the English word that was probably meant, or None if unsure.

    `normalize.word_key` also checks that the word is not Hindi.
    """
    found = close_words(word)
    if len(found) != 1 or word in real_words():
        return None
    return found[0]
