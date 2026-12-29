"""Look up a word like a dictionary, and find it in a keyword file."""

from __future__ import annotations

import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

from .cluster import Cluster, Keyword, _similar_words, merge_variants
from .lexicon import LOANWORDS
from .normalize import DEVANAGARI, NUKTA, devanagari_to_roman, phrase_key, tokenize, word_key

DATA = Path(__file__).parent / "data"
MOST_WORDS = 3  # one spelling can stand for several Hindi words, such as "kam"


@dataclass(frozen=True)
class Word:
    """A Hindi word and the ways people type it, most common first."""

    native: str
    spellings: tuple[str, ...]


def _plain(native: str) -> str:
    """Ignore the nukta dot, which many people leave out."""
    return unicodedata.normalize("NFD", native).replace(NUKTA, "")


@lru_cache(maxsize=1)
def _dictionary() -> tuple[dict[str, Word], dict[str, list[Word]], dict[str, list[Word]]]:
    """Return the words by Hindi form, by exact spelling and by sound."""
    by_native: dict[str, Word] = {}
    votes: dict[str, list[tuple[int, Word]]] = defaultdict(list)
    for name in ("extra_words.tsv", "hindi_words.tsv"):
        for line in (DATA / name).read_text(encoding="utf-8").splitlines():
            native, _, rest = line.partition("\t")
            pairs = [s.partition(":") for s in rest.split()]
            word = Word(native, tuple(s for s, _, _ in pairs))
            if by_native.setdefault(_plain(native), word) is word:
                for spelling, _, count in pairs:
                    votes[spelling].append((int(count or 1), word))
    for native, english in LOANWORDS.items():
        word = Word(native, (english,))
        if by_native.setdefault(_plain(native), word) is word:
            votes[english].append((1, word))
    by_spelling = {
        s: [word for _, word in sorted(found, key=lambda pair: -pair[0])]
        for s, found in votes.items()
    }
    by_sound: dict[str, list[Word]] = defaultdict(list)
    for word in by_native.values():
        by_sound[word_key(word.native)].append(word)
    return by_native, by_spelling, by_sound


def look_up(token: str) -> list[Word]:
    """Find a word from `tokenize`: first as typed, then by its sound."""
    by_native, by_spelling, by_sound = _dictionary()
    key = word_key(token)
    if DEVANAGARI.match(token):
        exact = by_native.get(_plain(token))
        found = [exact] if exact else []
        typed = devanagari_to_roman(token)
    else:
        found = by_spelling.get(token, [])
        typed = token
    # Add words that sound the same, unless a word found above already does.
    if not any(word_key(word.native) == key for word in found):
        close = sorted(
            (word for word in by_sound.get(key, []) if word not in found),
            key=lambda word: -SequenceMatcher(None, typed, devanagari_to_roman(word.native)).ratio(),
        )
        found = found + close
    return found[:MOST_WORDS]


def find_keywords(keywords: list[Keyword], query: str) -> list[Cluster]:
    """Return the searches that contain every word of the query, in any order."""
    wanted = []
    for token, key in zip(tokenize(query), phrase_key(query)):
        keys = {key}
        # The Hindi form links spellings that sound rules cannot, such as uncle and अंकल.
        for word in look_up(token)[:1]:
            keys |= {word_key(word.native), word_key(word.spellings[0])}
        wanted.append(keys)
    clusters = merge_variants(keywords)
    shared = _similar_words({w for c in clusters for w in c.key} | set().union(*wanted))
    wanted = [{shared[k] for k in keys} for keys in wanted]
    return [
        c for c in clusters
        if c.key and all(keys & {shared[w] for w in c.key} for keys in wanted)
    ]


def search_text(query: str, keywords: list[Keyword] | None, source: str = "", most: int = 50) -> str:
    """Return the search result as plain text."""
    lines = [f"Search: {query}", "", "Spellings"]
    for token in dict.fromkeys(tokenize(query)):
        shown = unicodedata.normalize("NFC", token)
        words = look_up(token)
        for word in words:
            lines.append(f"  {word.native}: {', '.join(word.spellings)}")
        if not words:
            lines.append(f"  {shown}: not in the dictionary")
    lines.append("")
    if keywords is None:
        lines.append("Add a keyword file to see matching keywords too.")
        return "\n".join(lines)
    found = find_keywords(keywords, query)
    lines.append(f"Matching keywords in {source}: {len(found)}")
    for cluster in found[:most]:
        volume = f" ({cluster.volume:,} searches a month)" if cluster.volume is not None else ""
        lines.append(f"  {cluster.main.text}{volume}")
        if cluster.variants[1:]:
            lines.append(f"    also typed: {', '.join(v.text for v in cluster.variants[1:])}")
    if len(found) > most:
        lines.append(f"  ... and {len(found) - most} more")
    return "\n".join(lines)
