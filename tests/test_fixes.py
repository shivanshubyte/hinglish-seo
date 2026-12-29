"""Tests for the bugs found in the December 2026 audit, plus nearby cases that must keep working."""

import http.client
import io
import json

import pytest

import run_eval
from hinglish_keywords.cli import main, output_paths
from hinglish_keywords.cluster import Keyword, group_pages, judge, merge_variants
from hinglish_keywords.lexicon import BLOCKED
from hinglish_keywords.report import render_html
from hinglish_keywords.sources import parse_volume


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "in.csv"
    path.write_text("keyword,volume\nchai,5\nchai near me,4\n", encoding="utf-8")
    return path


@pytest.fixture
def api(monkeypatch):
    """Fake the paid API. Set `reply` to bytes or an error; `calls` counts requests."""
    class Fake:
        reply = json.dumps({"status_code": 20000, "cost": 0.02, "tasks": [
            {"status_code": 20000, "result": [{"items": [{"keyword": "chai"}, {}]}]}]}).encode()
        calls = 0

    fake = Fake()

    def fake_open(request, timeout):
        fake.calls += 1
        if isinstance(fake.reply, Exception):
            raise fake.reply
        return io.BytesIO(fake.reply)

    monkeypatch.setenv("DATAFORSEO_LOGIN", "test")
    monkeypatch.setenv("DATAFORSEO_PASSWORD", "test")
    monkeypatch.setattr("urllib.request.urlopen", fake_open)
    return fake


def verdicts(texts, seeds, blocked=BLOCKED):
    clusters = merge_variants([Keyword(t) for t in texts])
    judge(clusters, seeds, blocked)
    return {v.text: c.verdict for c in clusters for v in c.variants}


# Paid results must not be lost.

def test_missing_output_folder_is_created(api, tmp_path):
    out = tmp_path / "new" / "folder" / "r.html"
    assert main(["--live", "--seed", "chai", "--out", str(out)]) == 0
    assert out.exists() and out.with_suffix(".csv").exists()


def test_bad_output_path_stops_before_paying(api, tmp_path, capsys):
    (tmp_path / "file").write_text("x")
    assert main(["--live", "--seed", "chai", "--out", str(tmp_path / "file" / "r.html")]) == 1
    (tmp_path / "r.csv").mkdir()
    assert main(["--live", "--seed", "chai", "--out", str(tmp_path / "r.html")]) == 1
    assert api.calls == 0
    assert "could not save" in capsys.readouterr().err


@pytest.mark.parametrize("reply", [
    b"<html>oops", b"\xff\xfe\x00", b"[]", http.client.IncompleteRead(b""), ConnectionResetError(),
])
def test_unreadable_reply_is_a_clear_error(api, tmp_path, capsys, reply):
    api.reply = reply
    assert main(["--live", "--seed", "chai", "--out", str(tmp_path / "r.html")]) == 1
    assert "may have been charged" in capsys.readouterr().err


# Blocking and topics.

@pytest.mark.parametrize("word", sorted(BLOCKED))
def test_every_blocked_word_blocks(word):
    assert verdicts([f"chai {word}"], ["chai"]) == {f"chai {word}": "remove"}


def test_block_accepts_a_phrase(source, tmp_path):
    out = tmp_path / "r.html"
    assert main([str(source), "--seed", "chai", "--block", "Near Me", "--out", str(out)]) == 0
    assert 'chai near me,,4,remove,"contains ""Near Me"""' in out.with_suffix(".csv").read_text(encoding="utf-8-sig")


def test_blocked_phrase_needs_its_words_side_by_side():
    found = verdicts(["chai near me", "chai near delhi", "me chai near"], ["chai"], {"near me"})
    assert found == {"chai near me": "remove", "chai near delhi": "keep", "me chai near": "keep"}


@pytest.mark.parametrize("extra", [
    ["--seed", ""], ["--seed", "best"], ["--seed", "சாப்பாடு"],
    ["--seed", "chai", "--seed", "ka"], ["--seed", "chai", "--block", "!!"],
])
def test_empty_seed_or_block_is_refused(source, tmp_path, extra):
    with pytest.raises(SystemExit):
        main([str(source), "--out", str(tmp_path / "r.html"), *extra])


# Reading and showing numbers.

@pytest.mark.parametrize("raw, expected", [
    ("2 lakhs", 200_000), ("1.5 lac", 150_000), ("5 crore", 50_000_000), ("1 thousand", 1000),
    ("10 million", 10_000_000), ("10K+", 10_000), ("1300 searches", 1300), ("0", 0),
])
def test_volume_units(raw, expected):
    assert parse_volume(raw) == expected


def test_zero_volume_is_not_missing_data():
    def report(volume):
        clusters = merge_variants([Keyword("chai", volume), Keyword("coffee", 5)])
        judge(clusters, ["chai", "coffee"])
        return render_html("x", ["chai"], clusters, group_pages(clusters, ["chai", "coffee"]))

    assert "0 searches a month" in report(0)
    assert "No search data" in report(None)


# Nothing is hidden.

def test_other_scripts_are_reported_and_never_joined():
    texts = ["chai price", "சாப்பாடு chai price", "சாப்பாடு", "???"]
    clusters = merge_variants([Keyword(t) for t in texts])
    judge(clusters, ["chai"])
    assert {c.main.text: c.verdict for c in clusters} == {
        "chai price": "keep", "சாப்பாடு chai price": "check", "சாப்பாடு": "check", "???": "remove",
    }
    assert all(c.reason for c in clusters if c.verdict != "keep")


# Output names.

@pytest.mark.parametrize("out, html", [
    ("asha.v1", "asha.v1.html"), ("asha.v1.html", "asha.v1.html"),
    ("report", "report.html"), ("report.csv", "report.html"),
])
def test_output_name_keeps_its_dots(out, html):
    html_path, csv_path = output_paths(out)
    assert (html_path.name, csv_path.name) == (html, html[:-5] + ".csv")


# The scoring script.

@pytest.mark.parametrize("body, problem", [
    ("n01\tchai\nn02\tchai\n", "already on line 2"),
    ("n01\tchai\nn02\tChai\n", "already on line 2"),
    ("\tchai\nn01\tdudh\n", "1 of 2 keywords have no label yet"),
    ("n01 \tchai\n", "should look like n01"),
    ("n01\tchai\nn001\tdudh\n", "look like one label"),
    ("n01 chai\n", "one Tab"),
    ("n01\t\n", "empty"),
])
def test_bad_labels_are_refused(tmp_path, body, problem):
    path = tmp_path / "x.tsv"
    path.write_text("cluster\tkeyword\n" + body, encoding="utf-8")
    with pytest.raises(run_eval.LabelError, match=problem):
        run_eval.load(path)


def test_score_drop_fails_the_run(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["run_eval.py"])
    monkeypatch.setattr(run_eval, "FILES", ("dev",))
    assert run_eval.main() == 0
    monkeypatch.setattr(run_eval, "tool_pairs", lambda words: set())
    assert run_eval.main() == 1
    assert "FAILED" in capsys.readouterr().out


def test_unfinished_test_file_is_not_scored(monkeypatch, tmp_path, capsys):
    (tmp_path / "holdout2.tsv").write_text("cluster\tkeyword\n\tchai\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["run_eval.py"])
    monkeypatch.setattr(run_eval, "HERE", tmp_path)
    monkeypatch.setattr(run_eval, "FILES", ("holdout2",))
    monkeypatch.setattr(run_eval, "MINIMUMS", {})  # a new file has no minimum yet
    assert run_eval.main() == 0
    assert "not scored" in capsys.readouterr().out


def test_check_never_runs_the_tool(monkeypatch):
    def fail(words):
        raise AssertionError("the tool was run")

    monkeypatch.setattr("sys.argv", ["run_eval.py", "--check"])
    monkeypatch.setattr(run_eval, "FILES", ("dev", "holdout"))
    monkeypatch.setattr(run_eval, "tool_pairs", fail)
    assert run_eval.main() == 0


def test_left_out_keywords_show_every_spelling():
    clusters = merge_variants([Keyword("chai naukri", 5), Keyword("chaay nokri", 4)])
    judge(clusters, ["chai"])
    page = render_html("x", ["chai"], clusters, group_pages(clusters, ["chai"]))
    assert "chai naukri" in page and "also typed: chaay nokri" in page
