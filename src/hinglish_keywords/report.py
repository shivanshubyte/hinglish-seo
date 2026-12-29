"""Write results as a CSV or as a one-file HTML report for a business owner."""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path

from .cluster import Cluster, Page

INTENT_LABELS = {
    "price": "Wants a price",
    "how-to": "Wants to learn how",
    "local": "Looking for a place nearby",
    "buy": "Ready to buy or book",
    "general": "General interest",
}
ADVICE = {
    "price": "Show your prices clearly near the top of this page.",
    "how-to": "Answer the question step by step, then mention what you sell.",
    "local": "Put your address, timings, map and phone number on this page.",
    "buy": "Make ordering easy, with a call or WhatsApp button at the top.",
    "general": "Explain what you offer and who it is for.",
}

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
h3{font-size:1.1rem;margin:0;overflow-wrap:anywhere}
.vol{color:var(--mark);font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}
ul{padding:0;margin:10px 0 0;list-style:none}
li{padding:6px 10px;margin-top:4px;background:var(--tint);border-radius:6px;overflow-wrap:anywhere}
details{border-top:1px solid var(--line);padding:14px 0}summary{cursor:pointer}
@media print{body{font-size:12pt}article{break-inside:avoid}}
"""


def _volume(volume: int | None) -> str:
    return f"{volume:,} searches a month" if volume is not None else "No search data"


def _spellings(cluster: Cluster) -> str:
    first, *others = [escape(v.text) for v in cluster.variants]
    return first + (f' <span class="soft">also typed: {", ".join(others)}</span>' if others else "")


def _page_html(page: Page) -> str:
    rows = [f"<li>{_spellings(cluster)}</li>" for cluster in page.clusters]
    return (
        f'<article><div class="head"><h3>{escape(page.title)}</h3>'
        f'<span class="vol">{_volume(page.volume)}</span></div>'
        f'<p class="soft">{INTENT_LABELS[page.intent]}. {ADVICE[page.intent]}</p>'
        f'<ul>{"".join(rows)}</ul></article>'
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
    body = "".join(_page_html(p) for p in pages) or "<p>No keywords matched your topic.</p>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)}: pages to build</title><style>{CSS}</style></head>
<body><main>
<h1>Pages {escape(name)} should build</h1>
<p>We checked {total} searches about {escape(", ".join(seeds))}. After joining different
spellings of the same search, they point to {len(pages)} pages. Start from the top.</p>
{body}
<h2>Left out</h2>
<p class="soft">Nothing is hidden. Move anything back that fits your business.</p>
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
        out.writerow(["page", "intent", "keyword", "other spellings", "volume", "verdict", "reason"])
        for c in clusters:
            page = page_of.get(id(c))
            out.writerow([
                _safe(page.title) if page else "", page.intent if page else "",
                _safe(c.main.text), _safe(" | ".join(v.text for v in c.variants[1:])),
                "" if c.volume is None else c.volume, c.verdict, c.reason,
            ])
