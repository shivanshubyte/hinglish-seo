import pytest

from hinglish_keywords.cli import main
from hinglish_keywords.cluster import Keyword
from hinglish_keywords.search import _dictionary, find_keywords, look_up
from hinglish_keywords.normalize import tokenize


def natives(text):
    return [w.native for w in look_up(tokenize(text)[0])]


@pytest.mark.parametrize("typed, native", [
    ("doodh", "दूध"), ("dudh", "दूध"), ("दूध", "दूध"), ("uncle", "अंकल"),
    ("khaana", "खाना"),            # not listed, found by its sound
    ("khasi", "खांसी"), ("lehnga", "लहंगा"), ("mithai", "मिठाई"), ("fridge", "फ्रिज"),
])
def test_word_is_found_however_it_is_typed(typed, native):
    assert native in natives(typed)


def test_one_spelling_can_be_two_words():
    assert natives("kam") == ["कम", "काम"]


def test_closest_sound_comes_first():
    assert natives("khaana")[0] == "खाना"  # not the surname खन्ना


def test_unknown_word_is_not_invented():
    assert look_up("qwrtpsdf") == []


def test_every_dictionary_word_has_a_spelling():
    by_native, _, _ = _dictionary()
    assert len(by_native) > 27_000
    assert all(w.spellings for w in by_native.values())


def found(query, *texts):
    return [c.main.text for c in find_keywords([Keyword(t) for t in texts], query)]


def test_keywords_match_any_spelling_and_script():
    texts = ["bhains ka dudh", "गाय का दूध", "chai"]
    assert found("doodh", *texts) == texts[:2]


def test_every_searched_word_must_be_there():
    assert found("khana price", "ghar ka khaana price", "khana", "price") == ["ghar ka khaana price"]


def test_dictionary_links_words_that_do_not_sound_alike():
    assert found("अंकल", "uncle ki shop") == ["uncle ki shop"]


def test_different_words_do_not_match():
    assert found("kaam", "kam paise me business", "kaam se business") == ["kaam se business"]
    assert found("butter", "better paneer", "butter paneer") == ["butter paneer"]


def test_similar_long_words_match():
    assert found("mehndi", "mehandi design") == ["mehandi design"]


def test_search_command(tmp_path, capsys):
    path = tmp_path / "in.csv"
    path.write_text("keyword,volume\nghar ka khana,1200\nघर का खाना,10\nchai,5\n", encoding="utf-8")
    assert main([str(path), "--search", "khaana"]) == 0
    out = capsys.readouterr().out
    assert "खाना: " in out and "ghar ka khana (1,200 searches a month)" in out
    assert "also typed: घर का खाना" in out and "chai" not in out
    assert not (tmp_path / "report.html").exists()


def test_search_works_without_a_file(capsys):
    assert main(["--search", "doodh"]) == 0
    assert "दूध" in capsys.readouterr().out


@pytest.mark.parametrize("args", [
    ["--search", ""], ["--search", "சாப்பாடு"], ["--search", "chai", "--live"],
    ["--search", "chai", "--seed", "chai"], ["x.csv"],
])
def test_bad_options_are_refused(args):
    with pytest.raises(SystemExit):
        main(args)
