"""English typos join the right word. Real words, English or Hindi, are never "corrected"."""

import pytest

from hinglish_keywords.cluster import Keyword, judge, merge_variants
from hinglish_keywords.lexicon import ALIASES, ENGLISH
from hinglish_keywords.normalize import word_key
from hinglish_keywords.typos import english_fingerprint, saved_fingerprint


@pytest.mark.parametrize("typo, word", [
    ("tifin", "tiffin"), ("tiffn", "tiffin"), ("servce", "service"), ("servise", "service"),
    ("resturant", "restaurant"), ("restaurent", "restaurant"), ("recipie", "recipe"),
    ("docter", "doctor"), ("hosptial", "hospital"), ("hospitl", "hospital"),
    ("electrican", "electrician"), ("plumer", "plumber"), ("delivary", "delivery"),
    ("furnitre", "furniture"), ("insurence", "insurance"), ("weding", "wedding"),
    ("mattres", "mattress"),
    ("plumer", "plumber"), ("tution", "tuition"), ("mobail", "mobile"), ("bussiness", "business"),
    ("jewelery", "jewellery"), ("choclate", "chocolate"), ("grocry", "grocery"),
])
def test_typo_joins_the_word(typo, word):
    assert word_key(typo) == word_key(word)


@pytest.mark.parametrize("a, b", [
    # real English words that are one letter apart
    ("sale", "sell"), ("horse", "house"), ("prize", "price"), ("beard", "board"), ("stone", "store"),
    ("coarse", "course"), ("planet", "plant"), ("score", "store"), ("hater", "heater"),
    ("latter", "letter"), ("batter", "butter"), ("stoves", "stores"), ("prizes", "prices"),
    ("horses", "houses"), ("switching", "stitching"), ("stats", "status"),
    # another form of the word is not a typo
    ("services", "service"), ("tiffins", "tiffin"), ("hospitals", "hospital"), ("doctors", "doctor"),
    # Hindi words that look like English ones
    ("mandir", "minder"), ("bartan", "barton"), ("kapda", "kappa"), ("chandi", "candi"),
    ("masale", "male"), ("sasta", "pasta"), ("sadak", "salad"), ("paani", "paint"),
    ("pital", "petal"), ("peetal", "petal"),
    # too short to be sure
    ("hotl", "hotel"), ("cak", "cake"), ("shp", "shop"),
])
def test_real_words_are_left_alone(a, b):
    assert word_key(a) != word_key(b)


def test_listed_words_never_change():
    assert not [w for w in ENGLISH if word_key(w) != ALIASES.get(w, w)]


def test_two_possible_words_means_no_guess():
    assert word_key("bttter") not in {"butter", "better", "bitter", "batter"}


def test_typo_is_kept_in_the_right_topic():
    clusters = merge_variants([Keyword("tifin servce near me"), Keyword("tiffin service near me")])
    judge(clusters, ["tiffin service"])
    assert len(clusters) == 1 and clusters[0].verdict == "keep"


def test_real_word_list_is_up_to_date():
    # If this fails, English words were added: run scripts/build_real_words.py
    assert saved_fingerprint() == english_fingerprint()
