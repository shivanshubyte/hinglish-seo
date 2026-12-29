"""Spelling rules: what should join, and what must stay apart."""

import pytest

from hinglish_keywords.cluster import Keyword, judge, merge_variants


def joined(*texts):
    return len(merge_variants([Keyword(t) for t in texts])) == 1


@pytest.mark.parametrize("texts", [
    # "a" before "h" sounds like "e"
    ("lehenga", "lehnga", "lahanga", "लहंगा"), ("pehle", "pahle", "पहले"),
    ("shahar", "shehar", "शहर"), ("mehnga", "mahnga", "महंगा"),
    # plural -on, whose nasal sound is often not typed
    ("balon", "baalon", "balo", "बालों"), ("bachon", "bacchon", "bachchon", "bacho", "बच्चों"),
    ("kapdon", "kapdo", "कपड़ों"), ("logon", "लोगों"),
    # silent y
    ("kamaye", "kamaaye", "कमाए", "कमाये"), ("banaye", "बनाए"),
    # irregular words
    ("khansi", "khasi", "खांसी", "खाँसी"), ("gaon", "gaanv", "गांव", "गाँव"),
    # English words in Hindi script
    ("fridge", "फ्रिज"), ("makeup", "मेकअप"), ("dress", "ड्रेस"), ("order", "ऑर्डर"), ("number", "नंबर"),
    ("blouse", "ब्लाउज", "ब्लाउज़"), ("repair", "रिपेयर"), ("hospital", "हॉस्पिटल"),
    ("patta", "पत्ता"), ("ganna", "गन्ना"), ("kiya", "किया"),
])
def test_same_word_joins(texts):
    assert joined(*texts)


@pytest.mark.parametrize("a, b", [
    ("butter paneer", "better paneer"), ("butter", "bitter"), ("pocket", "packet"),
    ("sleeper", "slipper"), ("jeep", "zip"), ("ship", "sheep"), ("wine", "vine"),
    ("nirmal", "normal"), ("letter", "litter"), ("rubber", "robber"), ("pital", "petal"),
    ("kia car", "kya car"), ("kia car", "kiya car"), ("main door", "mein door"),
    ("main gate design", "mein gate design"), ("ganna", "gana"), ("गन्ना", "गाना"),
    ("पत्ता", "पता"), ("logon ke liye", "logo ke liye"), ("लोगों", "logo"),
    ("saans", "saas"), ("bans", "bas"), ("kaun", "ko"), ("dress", "dresses"),
    ("ladkiyon", "ladkon"), ("लड़कियों", "लड़कों"),
])
def test_different_words_do_not_join(a, b):
    assert not joined(a, b)


def test_main_is_still_read_as_hindi_elsewhere():
    assert joined("kam paise main business", "kam paise mein business")


def test_sugarcane_is_not_blocked_as_a_song():
    clusters = merge_variants([Keyword("ganna juice machine"), Keyword("juice gana")])
    judge(clusters, ["juice"])
    assert {c.main.text: c.verdict for c in clusters} == {
        "ganna juice machine": "keep", "juice gana": "remove"}
