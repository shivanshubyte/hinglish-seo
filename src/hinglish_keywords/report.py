"""Write results as a CSV or as a one-file HTML report for a business owner."""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path

from .cluster import Cluster, Page, intent_of

# What each section of a page is for: its heading, then what to put there.
SECTION_TEXT = {
    "general": ("About it", "Say what you offer and who it is for."),
    "price": ("Prices", "List your prices clearly, with sizes or weights."),
    "local": ("Location", "Add your address, timings, map and phone number."),
    "buy": ("Ordering", "Add a call or WhatsApp button, and say where you deliver."),
    "how-to": ("Questions", "Answer these in a few lines, then mention what you sell."),
}
NEEDED = ("price", "local", "buy")  # every product page should have these
SHOWN = 5  # searches listed before "more"

CSS = """
:root{--ink:#1d2421;--soft:#5b6661;--line:#d9dfdb;--bg:#fff;--mark:#0b6b4f;--tint:#eef5f1}
@media(prefers-color-scheme:dark){:root{--ink:#e8edea;--soft:#a3afa9;--line:#35403b;--bg:#151a18;--mark:#6fd0ae;--tint:#1e2925}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 system-ui,"Noto Sans Devanagari",sans-serif}
main{max-width:760px;margin:0 auto;padding:40px 20px 64px}
h1{font-size:1.9rem;line-height:1.2;margin:0 0 8px;text-wrap:balance}
h2{font-size:1.25rem;margin:44px 0 4px}
p{margin:6px 0}.soft{color:var(--soft)}
article{border-top:1px solid var(--line);padding:20px 0}
.head{display:flex;gap:16px;justify-content:space-between;align-items:baseline}
h3{font-size:1.2rem;margin:0;overflow-wrap:anywhere}
h4{font-size:1rem;margin:16px 0 0}
.more{border:0;padding:0}.more summary{padding:8px 10px}.more ul{margin:0}.paper{display:none}
.vol{color:var(--mark);font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}
ul{padding:0;margin:10px 0 0;list-style:none}
ol.pages{columns:2;padding-left:28px;margin:16px 0 28px}ol.pages li{padding:2px 0;margin:0;background:none}a{color:var(--mark)}
ul li{padding:6px 10px;margin-top:4px;background:var(--tint);border-radius:6px;overflow-wrap:anywhere}
details{border-top:1px solid var(--line);padding:14px 0}summary{cursor:pointer}
@media print{body{font-size:12pt}li,h3,h4{break-inside:avoid}h3,h4{break-after:avoid}
.more summary{display:none}.more::details-content{content-visibility:visible;height:auto}.paper{display:block}}
"""


def _volume(volume: int | None) -> str:
    return f"{volume:,} searches a month" if volume is not None else "No search data"


def _spellings(cluster: Cluster) -> str:
    first, *others = [escape(v.text) for v in cluster.variants]
    return first + (f' <span class="soft">also typed: {", ".join(others)}</span>' if others else "")


def _section_html(section: str, clusters: list[Cluster]) -> str:
    heading, advice = SECTION_TEXT[section]
    rows = [f"<li>{_spellings(c)}</li>" for c in clusters]
    more = ""
    if len(rows) > SHOWN:
        more = (f'<details class="more"><summary>{len(rows) - SHOWN} more</summary>'
                f'<ul>{"".join(rows[SHOWN:])}</ul></details>')
    return (f'<h4>{heading}</h4><p class="soft">{advice}</p>'
            f'<ul>{"".join(rows[:SHOWN])}</ul>{more}')


def _title(page: Page) -> str:
    return escape(page.title[:1].upper() + page.title[1:])


def _page_html(page: Page, number: int, show_volume: bool) -> str:
    sections = page.sections
    volume = f'<span class="vol">{_volume(page.volume)}</span>' if show_volume else ""
    missing = [SECTION_TEXT[s][0] for s in NEEDED if s not in dict(sections)]
    also = f'<p class="soft">Also add: {", ".join(missing)}.</p>' if missing else ""
    return (
        f'<article id="page-{number}"><div class="head"><h3>{number}. {_title(page)}</h3>{volume}</div>'
        + "".join(_section_html(s, c) for s, c in sections) + also + "</article>"
    )


def _rejects_html(title: str, clusters: list[Cluster]) -> str:
    if not clusters:
        return ""
    items = "".join(
        f'<li>{_spellings(c)} <span class="soft">({escape(c.reason)})</span></li>'
        for c in clusters
    )
    return f"<details><summary>{title} ({len(clusters)})</summary><ul>{items}</ul></details>"


def render_html(name: str, seeds: list[str], clusters: list[Cluster], pages: list[Page]) -> str:
    total = sum(len(c.variants) for c in clusters)
    check = [c for c in clusters if c.verdict == "check"]
    removed = [c for c in clusters if c.verdict == "remove"]
    has_volume = any(p.volume is not None for p in pages)
    body = "".join(_page_html(p, i, has_volume) for i, p in enumerate(pages, 1))
    body = body or "<p>No keywords matched your topic.</p>"
    links = "".join(f'<li><a href="#page-{i}">{_title(p)}</a></li>' for i, p in enumerate(pages, 1))
    contents = f'<ol class="pages">{links}</ol>' if len(pages) > 1 else ""
    if has_volume:
        order = "The most searched pages come first, so start from the top."
    else:
        order = ("This file has no search counts, so the pages with the most different searches "
                 "come first.")
    pages_text = "1 page" if len(pages) == 1 else f"{len(pages)} pages"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)}: pages to build</title><style>{CSS}</style></head>
<body><main>
<h1>Pages {escape(name)} should build</h1>
<p>We checked {total} searches about {escape(", ".join(seeds))}. After joining different
spellings of the same search, they point to {pages_text}. {order}</p>
<p>Make one web page for each number below. The headings are the sections to put on it.</p>
{contents}
{body}
<h2>Left out</h2>
<p class="soft">Nothing is hidden. Move anything back that fits your business.
<span class="paper">The full list is in the web page and spreadsheet versions of this report.</span></p>
{_rejects_html("Please check these", check)}{_rejects_html("Removed", removed)}
<p class="soft">Search counts are estimates from the keyword source, not a promise of visitors.</p>
</main></body></html>
"""


def _safe(text: str) -> str:
    """Stop spreadsheet apps from running a keyword as a formula."""
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def write_csv(path: str | Path, clusters: list[Cluster], pages: list[Page]) -> None:
    page_of = {id(c): p for p in pages for c in p.clusters}
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        out = csv.writer(f)
        out.writerow(["page", "section", "keyword", "other spellings", "volume", "verdict", "reason"])
        for c in clusters:
            page = page_of.get(id(c))
            out.writerow([
                _safe(page.title) if page else "", intent_of(c.key) if page else "",
                _safe(c.main.text), _safe(" | ".join(v.text for v in c.variants[1:])),
                "" if c.volume is None else c.volume, c.verdict, c.reason,
            ])
