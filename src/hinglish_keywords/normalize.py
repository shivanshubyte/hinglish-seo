"""Turn Hindi, Hinglish and English words into a comparable spelling key.

Words that sound the same should get the same key:

    khana, khaana, खाना  ->  khana
    sabji, sabzi, सब्जी  ->  sabji

English words are left alone, so "sale" and "sell" never merge.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from functools import lru_cache

from .lexicon import AFTER_ENGLISH_MAIN, ALIASES, DISTINCT, ENGLISH, LOANWORDS
from .typos import hindi_spellings, meant_word

CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "ळ": "l",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e",
}
MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e",
}
VIRAMA, NUKTA, VISARGA = "्", "़", "ः"
NASALS = {"ं", "ँ"}
SCHWA = "A"  # the unwritten "a" inside a Devanagari consonant

DEVANAGARI = re.compile(r"[\u0900-\u097F]")
TOKEN = re.compile(r"[a-z0-9]+|[\u0900-\u0963\u0966-\u097F]+")
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def tokenize(text: str) -> list[str]:
    """Split a keyword into lowercase words. Punctuation is dropped."""
    text = unicodedata.normalize("NFKD", text).lower().translate(DIGITS)
    # Drop Latin accents only. Devanagari vowel signs must survive.
    text = "".join(
        c for c in text
        if not (unicodedata.combining(c) and not DEVANAGARI.match(c))
    )
    text = re.sub("[\u200c\u200d'’]", "", text)
    return TOKEN.findall(text)


def has_other_script(text: str) -> bool:
    """True if the text has letters that are neither Latin nor Devanagari, such as Tamil."""
    text = unicodedata.normalize("NFKD", text).lower()
    return any(c.isalpha() and not ("a" <= c <= "z" or DEVANAGARI.match(c)) for c in text)


def devanagari_to_roman(word: str) -> str:
    """Romanize one Devanagari word, dropping the silent "a" sounds."""
    word = unicodedata.normalize("NFC", word).replace("ज्ञ", "ग्य")
    # Each syllable is [consonant, vowel, nasal].
    syllables: list[list[str]] = []
    for char in word:
        if char in CONSONANTS:
            syllables.append([CONSONANTS[char], SCHWA, ""])
        elif char in VOWELS:
            syllables.append(["", VOWELS[char], ""])
        elif not syllables or char in (NUKTA, VISARGA):
            continue
        elif char in MATRAS:
            syllables[-1][1] = MATRAS[char]
        elif char == VIRAMA:
            syllables[-1][1] = ""
        elif char in NASALS:
            syllables[-1][2] = "n"

    if len(syllables) > 1 and syllables[-1][1] == SCHWA and not syllables[-1][2]:
        syllables[-1][1] = ""
    # कमरा is "kamra", not "kamara": drop a schwa between two voiced syllables.
    for i in range(len(syllables) - 2, 0, -1):
        _, vowel, nasal = syllables[i]
        next_consonant, next_vowel, _ = syllables[i + 1]
        if (vowel == SCHWA and not nasal and syllables[i - 1][1]
                and next_consonant and next_vowel):
            syllables[i][1] = ""

    out = ""
    for i, (consonant, vowel, nasal) in enumerate(syllables):
        out += consonant + vowel.replace(SCHWA, "a")
        if nasal and i + 1 < len(syllables):  # a final nasal is not typed
            out += "m" if syllables[i + 1][0][:1] in ("p", "b") else "n"
    return out


_FOLDS = [
    (r"chh", "ch"), (r"c+h", "ch"), (r"chch", "ch"),
    (r"ph", "f"), (r"ck", "k"), (r"q", "k"), (r"x", "ks"),
    (r"z", "j"), (r"w", "v"),
    (r"a{2,}", "a"), (r"e{2,}|i{2,}", "i"), (r"o{2,}|u{2,}", "u"),
    (r"([b-df-hj-np-tv-z])\1+", r"\1"),      # pakka -> paka
    (r"iy(?=[aeiou])", "i"),                 # liye -> lie
    (r"(?<=[b-df-hj-np-tv-z])y(?=[aeiou])", "i"),  # biryani -> biriani
    (r"ou|au", "o"),                         # kaun -> kon
    (r"a[iy](?=[b-df-hj-np-tv-xz])", "e"),   # kaise -> kese
    (r"e[iy](?=[b-df-hj-np-tv-xz]|$)", "e"), # karein -> karen
    (r"ay$", "ai"),                          # chay -> chai
    (r"(?<=[b-df-hj-np-tv-xz])y$", "i"),
    (r"(?<=[a-z]{3})en$", "e"),              # karen -> kare
    (r"(?<=[a-z]{2})on$", "o"),              # balon -> balo
    (r"(?<=a)y(?=e$)", ""),                  # kamaye -> kamae
    (r"(?<=[b-df-hj-np-tv-z])a(?=ha?[b-df-gj-np-tv-z])", "e"),  # pahle -> pehle
]
FOLDS = [(re.compile(pattern), repl) for pattern, repl in _FOLDS]


def fold(roman: str) -> str:
    """Fold a romanized Hindi word down to its spelling key."""
    for pattern, repl in FOLDS:
        roman = pattern.sub(repl, roman)
    return roman


@lru_cache(maxsize=1)
def _hindi_sounds() -> dict[str, list[frozenset[str]]]:
    """Every sound in the Hindi dictionary, with the spellings of the words that have it."""
    sounds = defaultdict(list)
    for spellings in hindi_spellings():
        for sound in {fold(s) for s in spellings}:
            sounds[sound].append(spellings)
    return sounds


def _typo_of(word: str) -> str | None:
    """Return the English word that was meant, unless the word sounds like a Hindi one.

    A Hindi entry that also lists the English word is the same word: रेस्टोरेंट has both
    "restaurant" and "resturant".
    """
    meant = meant_word(word)
    if meant and all(meant in spellings for spellings in _hindi_sounds().get(fold(word), [])):
        return meant
    return None


@lru_cache(maxsize=50_000)
def word_key(word: str) -> str:
    """Return the spelling key for one token from `tokenize`."""
    hindi = bool(DEVANAGARI.match(word))
    if hindi:
        composed = unicodedata.normalize("NFC", word).replace(NUKTA, "")
        if composed in LOANWORDS:
            return LOANWORDS[composed]
        # A final "aa" is typed as "a": गन्ना is "ganna".
        word = re.sub(r"aa$", "a", devanagari_to_roman(word))
    if word in ALIASES:
        return ALIASES[word]
    if word in DISTINCT:
        return DISTINCT[word]
    if word in ENGLISH or word.isdigit():
        return word
    meant = None if hindi else _typo_of(word)
    if meant:
        return ALIASES.get(meant, meant)
    return fold(word)


def phrase_key(keyword: str) -> tuple[str, ...]:
    tokens = tokenize(keyword)
    return tuple(
        token if token == "main" and following in AFTER_ENGLISH_MAIN else word_key(token)
        for token, following in zip(tokens, tokens[1:] + [""])
    )
