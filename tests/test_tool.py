import csv
import json

import pytest

from hinglish_keywords.cli import main
from hinglish_keywords.cluster import Keyword, group_pages, judge, merge_variants
from hinglish_keywords.normalize import devanagari_to_roman, phrase_key, tokenize
from hinglish_keywords.sources import SourceError, parse_response, parse_volume, read_csv


def clusters_for(*texts):
    return merge_variants([Keyword(t) for t in texts])


@pytest.mark.parametrize("a, b", [
    ("khana", "khaana"), ("khana", "खाना"), ("sabji", "sabzi"),
    ("kaise kare", "kese karein"), ("chai", "चाय"), ("ke liye", "के लिए"),
    ("sasta mobile", "सस्ता मोबाइल"), ("beauty parlour", "beauty parlor"),
])
def test_same_sound_same_key(a, b):
    assert phrase_key(a) == phrase_key(b)


@pytest.mark.parametrize("a, b", [
    ("kam", "kaam"), ("pata", "patta"), ("sale", "sell"),
    ("kapda", "kapde"), ("ladka", "ladki"), ("men shoes", "mein shoes"),
])
def test_different_words_stay_apart(a, b):
    assert len(clusters_for(a, b)) == 2


@pytest.mark.parametrize("word, roman", [
    ("कमरा", "kamraa"), ("समझना", "samajhnaa"), ("मुंबई", "mumbaee"), ("नमकीन", "namkeen"),
])
def test_silent_a_is_dropped(word, roman):
    assert devanagari_to_roman(word) == roman


def test_tokenize_keeps_vowel_signs_and_converts_digits():
    assert tokenize("  Café, की १० ") == ["cafe", "की", "10"]


def test_volume_uses_largest_variant_not_the_sum():
    [cluster] = merge_variants([Keyword("khana", 100), Keyword("khaana", 90)])
    assert cluster.volume == 100
    assert cluster.main.text == "khana"


def test_judge_explains_every_rejection():
    clusters = clusters_for("ghar ka khana near me", "ghar ka design", "photographer", "ghar ka khana song")
    judge(clusters, ["ghar ka khaana"])
    verdicts = {c.main.text: c.verdict for c in clusters}
    assert verdicts == {
        "ghar ka khana near me": "keep", "ghar ka design": "check",
        "photographer": "remove", "ghar ka khana song": "remove",
    }
    assert all(c.reason for c in clusters if c.verdict != "keep")


def test_blocked_word_is_allowed_when_it_is_the_topic():
    clusters = clusters_for("wallpaper shop")
    judge(clusters, ["wallpaper"])
    assert clusters[0].verdict == "keep"


def test_page_sections_follow_intent():
    clusters = clusters_for("tiffin service price", "tiffin service near me")
    judge(clusters, ["tiffin"])
    [page] = group_pages(clusters, ["tiffin"])
    assert [section for section, _ in page.sections] == ["price", "local"]


@pytest.mark.parametrize("raw, expected", [
    ("1,300", 1300), ("1K – 10K", 1000), ("1.5M", 1_500_000), ("2 lakh", 200_000),
    ("", None), (None, None), ("-", None),
])
def test_parse_volume(raw, expected):
    assert parse_volume(raw) == expected


def test_reads_keyword_planner_export(tmp_path):
    path = tmp_path / "planner.csv"
    path.write_text(
        "Keyword Stats\nDecember 2026\nKeyword\tCurrency\tAvg. monthly searches\nचाय\tINR\t1,000\n",
        encoding="utf-16",
    )
    assert read_csv(path) == [Keyword("चाय", 1000)]


def test_missing_keyword_column_is_a_clear_error(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("name,volume\nchai,10\n")
    with pytest.raises(SourceError, match='column named "keyword"'):
        read_csv(path)


def test_parse_api_response():
    body = {"status_code": 20000, "cost": 0.01, "tasks": [{"status_code": 20000, "result": [
        {"items": [{"keyword": "chai", "keyword_info": {"search_volume": 50, "cpc": None}}]}]}]}
    assert parse_response(body) == ([Keyword("chai", 50, None)], 0.01)
    with pytest.raises(SourceError, match="no money"):
        parse_response({"status_code": 20000, "tasks": [
            {"status_code": 40200, "status_message": "no money"}]})


def test_live_request_shape(monkeypatch, capsys, tmp_path):
    sent = {}

    class Reply:
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self, *_):
            return json.dumps({"status_code": 20000, "cost": 0.02, "tasks": [
                {"status_code": 20000, "result": [{"items": [{"keyword": "chai"}]}]}]}).encode()

    def fake_open(request, timeout):
        sent.update(json.loads(request.data)[0])
        return Reply()

    monkeypatch.setenv("DATAFORSEO_LOGIN", "test")
    monkeypatch.setenv("DATAFORSEO_PASSWORD", "test")
    monkeypatch.setattr("urllib.request.urlopen", fake_open)
    assert main(["--live", "--seed", "chai", "--out", str(tmp_path / "r.html")]) == 0
    assert sent == {"keywords": ["chai"], "location_code": 2356, "language_code": "hi", "limit": 200}
    assert "$0.0200" in capsys.readouterr().out


def test_end_to_end_escapes_html_and_formulas(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text('keyword,volume\n"chai <script>x</script>",5\n=chai(1),4\n', encoding="utf-8")
    out = tmp_path / "report.html"
    assert main([str(source), "--seed", "chai", "--out", str(out)]) == 0
    assert "<script>" not in out.read_text(encoding="utf-8")
    with out.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        assert all(not row["keyword"].startswith("=") for row in csv.DictReader(f))


def test_will_not_overwrite_input(tmp_path):
    source = tmp_path / "words.csv"
    source.write_text("keyword\nchai\n")
    with pytest.raises(SystemExit):
        main([str(source), "--seed", "chai", "--out", str(tmp_path / "words.html")])
    assert source.read_text() == "keyword\nchai\n"
