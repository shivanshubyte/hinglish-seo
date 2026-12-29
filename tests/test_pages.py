"""One page for each product, with prices, location and ordering as sections."""

import csv

import pytest

from hinglish_keywords.cli import main
from hinglish_keywords.cluster import Keyword, group_pages, judge, merge_variants, same_seeds
from hinglish_keywords.report import render_html


def pages_for(seeds, *texts, volume=None):
    clusters = merge_variants([Keyword(t, volume) for t in texts])
    judge(clusters, seeds)
    return group_pages(clusters, seeds)


def contents(pages):
    return sorted(sorted(c.main.text for c in p.clusters) for p in pages)


def test_intents_become_sections_of_one_page():
    [page] = pages_for(["jalebi"], "jalebi", "jalebi price", "jalebi near me", "jalebi online order")
    assert [(intent, [c.main.text for c in found]) for intent, found in page.sections] == [
        ("general", ["jalebi"]), ("price", ["jalebi price"]),
        ("local", ["jalebi near me"]), ("buy", ["jalebi online order"]),
    ]


def test_sizes_and_distances_do_not_make_pages():
    texts = [f"jalebi price {n}" for n in ("1 kg", "500g", "per kg", "250 gm", "per piece")]
    texts += [f"jalebi near me within {n}" for n in ("400m", "500m", "1.6 km", "800m")]
    assert len(pages_for(["jalebi"], *texts)) == 1


def test_each_product_gets_its_own_page():
    pages = pages_for(["jalebi", "barfi"], "jalebi price", "barfi price")
    assert contents(pages) == [["barfi price"], ["jalebi price"]]


def test_most_exact_product_wins():
    pages = pages_for(["mithai", "sugar free mithai"], "mithai", "sugar free mithai price")
    assert len(pages) == 2


def test_theme_needs_three_searches():
    two = ["mithai", "bengali mithai", "bengali mithai price"]
    assert len(pages_for(["mithai"], *two)) == 1
    assert contents(pages_for(["mithai"], *two, "bengali mithai near me")) == [
        ["bengali mithai", "bengali mithai near me", "bengali mithai price"], ["mithai"]]


def test_no_theme_page_is_left_too_small():
    # "design" is in three searches, but two of them belong with "box".
    pages = pages_for(["mithai"], "mithai", "mithai box", "mithai box small", "mithai box design",
                      "mithai box design ideas", "mithai design")
    assert contents(pages) == [["mithai", "mithai design"], [
        "mithai box", "mithai box design", "mithai box design ideas", "mithai box small"]]


def test_occasion_comes_before_a_more_common_word():
    pages = pages_for(["mithai"], "mithai box", "mithai box small", "mithai box big", "mithai box red",
                      "diwali mithai", "diwali mithai box", "diwali mithai hamper")
    assert ["diwali mithai", "diwali mithai box", "diwali mithai hamper"] in contents(pages)


def test_every_kept_keyword_is_on_exactly_one_page():
    texts = ["jalebi", "jalebi price", "barfi jalebi", "jalebi box", "jalebi rakhi box", "barfi"]
    pages = pages_for(["jalebi", "barfi"], *texts)
    assert sorted(c.main.text for p in pages for c in p.clusters) == sorted(texts)


def test_product_page_is_named_after_the_product():
    [page] = pages_for(["kaju katli"], "kaju katli price", "kaju katli near me")
    assert page.title == "kaju katli"


def test_theme_page_is_named_after_its_simplest_search():
    pages = pages_for(["mithai"], "rakhi mithai lucknow", "rakhi mithai price 1 kg", "rakhi mithai online")
    assert [p.title for p in pages] == ["rakhi mithai online"]


def test_ordering_near_me_is_ordering_not_location():
    [page] = pages_for(["tiffin service"], "tiffin service near me", "tiffin service delivery near me",
                       "tiffin service delivery price")
    assert {s: [c.main.text for c in found] for s, found in page.sections} == {
        "local": ["tiffin service near me"], "buy": ["tiffin service delivery near me"],
        "price": ["tiffin service delivery price"]}


def test_report_shows_sections_and_says_when_counts_are_missing():
    def html(volume):
        clusters = merge_variants([Keyword("jalebi", volume), Keyword("jalebi price", volume)])
        judge(clusters, ["jalebi"])
        return render_html("x", ["jalebi"], clusters, group_pages(clusters, ["jalebi"]))

    assert html(None).count("<article ") == 1
    assert "Prices" in html(None)
    assert "This file has no search counts" in html(None)
    assert "This file has no search counts" not in html(5)


def test_example_makes_two_pages(tmp_path):
    out = tmp_path / "r.html"
    assert main(["examples/tiffin.csv", "--seed", "ghar ka khana", "--seed", "tiffin service",
                 "--out", str(out)]) == 0
    with out.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        assert {r["page"] for r in csv.DictReader(f) if r["page"]} == {"ghar ka khana", "tiffin service"}


def test_school_questions_are_not_customers():
    clusters = merge_variants([Keyword(t) for t in (
        "मिठाई का बहुवचन", "मिठाई की स्पेलिंग", "मिठाई का तुकांत शब्द", "बर्फी मूवी")])
    judge(clusters, ["mithai", "barfi"])
    assert {c.verdict for c in clusters} == {"remove"}


def test_sweet_names_join_across_scripts():
    assert len(merge_variants([Keyword("milk cake"), Keyword("मिल्क केक"), Keyword("मिलक केक")])) == 1
    assert len(merge_variants([Keyword("soan papdi"), Keyword("सोन पापड़ी")])) == 1


def test_title_does_not_pick_one_city():
    [page] = pages_for(["sweet shop"], "sweet shop lucknow", "sweet shop near me")
    assert page.title == "sweet shop"


def test_equal_products_choose_the_less_common_one():
    pages = pages_for(["mithai", "barfi"], "mithai", "mithai price", "barfi", "barfi mithai")
    assert contents(pages) == [["barfi", "barfi mithai"], ["mithai", "mithai price"]]


def test_plural_theme_joins_its_singular():
    pages = pages_for(["mithai"], "mithai box", "mithai box small", "mithai box red", "mithai boxes",
                      "mithai boxes wholesale", "mithai boxes blue")
    assert len(pages) == 1


def test_sugar_free_joins_across_scripts():
    assert len(merge_variants([Keyword("sugar free mithai"), Keyword("शुगर फ्री मिठाई")])) == 1


def report(seeds, *keywords):
    clusters = merge_variants(list(keywords))
    judge(clusters, seeds)
    return render_html("x", seeds, clusters, group_pages(clusters, seeds))


def test_every_page_covers_price_location_and_ordering():
    html = report(["jalebi"], Keyword("jalebi price"))
    assert "Also add: Location, Ordering" in html
    full = report(["jalebi"], Keyword("jalebi price"), Keyword("jalebi near me"), Keyword("jalebi order"))
    assert "Also add" not in full


def test_report_starts_with_a_list_of_pages():
    html = report(["jalebi <b>", "barfi"], Keyword("jalebi b", 5), Keyword("barfi", 3))
    top = html[:html.index("<article")]
    assert 'href="#page-1">Jalebi &lt;b&gt;</a>' in top and 'href="#page-2">Barfi</a>' in top


def test_missing_counts_are_said_once_not_on_every_page():
    html = report(["jalebi", "barfi"], Keyword("jalebi"), Keyword("barfi"))
    assert "No search data" not in html
    assert "No search data" in report(["jalebi", "barfi"], Keyword("jalebi", 5), Keyword("barfi"))


def grouped(seeds, same, *texts):
    clusters = merge_variants([Keyword(t) for t in texts])
    judge(clusters, list(same_seeds(seeds, same)))
    return {p.title: sorted(c.main.text for c in p.clusters) for p in group_pages(clusters, seeds, same)}


def test_same_joins_two_themes():
    texts = ["mithai box", "mithai box price", "mithai dabba", "mithai ka dibba", "mithai"]
    assert grouped(["mithai"], [["box", "dabba", "dibba"]], *texts) == {
        "mithai": ["mithai"],
        "mithai box": ["mithai box", "mithai box price", "mithai dabba", "mithai ka dibba"]}


def test_same_moves_shop_searches_to_the_shop_page():
    same = [["sweet shop", "mithai ki dukan", "mithai shop"]]
    texts = ["mithai", "mithai price", "sweet shop near me", "mithai ki dukan near me",
             "मिठाई की दुकान", "mithai shop near me"]
    assert grouped(["mithai", "sweet shop"], same, *texts) == {
        "mithai": ["mithai", "mithai price"],
        "sweet shop": sorted(texts[2:])}


def test_same_word_counts_as_the_product():
    # Without --same, "dabba service" is only a partial match.
    assert grouped(["tiffin service"], [["tiffin", "dabba"]], "tiffin service", "dabba service price") == {
        "tiffin service": ["dabba service price", "tiffin service"]}


def test_same_does_not_join_spellings():
    clusters = merge_variants([Keyword("mithai box"), Keyword("mithai dabba")])
    judge(clusters, ["mithai"])
    assert sum(len(p.clusters) for p in group_pages(clusters, ["mithai"], [["box", "dabba"]])) == 2


def test_same_option(tmp_path):
    source, out = tmp_path / "in.csv", tmp_path / "r.html"
    source.write_text("keyword\ntiffin service\ndabba service\n")
    assert main([str(source), "--seed", "tiffin service", "--same", "tiffin, dabba", "--out", str(out)]) == 0
    with out.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        assert {r["page"] for r in csv.DictReader(f)} == {"tiffin service"}


@pytest.mark.parametrize("same", ["box", "box,", "box,??"])
def test_same_needs_two_words(tmp_path, same):
    with pytest.raises(SystemExit):
        main(["examples/tiffin.csv", "--seed", "tiffin", "--same", same, "--out", str(tmp_path / "r.html")])
