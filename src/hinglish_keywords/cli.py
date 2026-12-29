"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .cluster import group_pages, judge, merge_variants
from .lexicon import BLOCKED
from .normalize import word_key
from .report import render_html, write_csv
from .sources import SourceError, fetch_ideas, read_csv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hinglish-keywords",
        description="Turn messy Hindi and Hinglish keywords into a plan of pages to build.",
    )
    parser.add_argument("csv", nargs="?", help="CSV with a keyword column (volume is optional)")
    parser.add_argument("--live", action="store_true",
                        help="get ideas from DataForSEO instead of a CSV (costs money)")
    parser.add_argument("--seed", action="append", required=True, metavar="TOPIC",
                        help='what the business sells, e.g. "ghar ka khana" (repeatable)')
    parser.add_argument("--name", default="your business", help="business name for the report")
    parser.add_argument("--block", action="append", default=[], metavar="WORD",
                        help="remove keywords containing this word (repeatable)")
    parser.add_argument("--language", choices=("hi", "en"), default="hi",
                        help="DataForSEO language (default: hi)")
    parser.add_argument("--limit", type=int, default=200, help="most ideas to fetch with --live")
    parser.add_argument("--out", default="report.html", help="report file; a .csv is saved beside it")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if bool(args.csv) == args.live:
        parser.error("give a CSV file or --live, not both")
    if not 1 <= args.limit <= 1000:
        parser.error("--limit must be between 1 and 1000")
    html_path = Path(args.out).with_suffix(".html")
    csv_path = html_path.with_suffix(".csv")
    if args.csv and Path(args.csv).resolve() == csv_path.resolve():
        parser.error("--out would overwrite your input file; choose another name")

    try:
        if args.live:
            keywords, cost = fetch_ideas(args.seed, args.language, args.limit)
            print(f"DataForSEO charged ${cost:.4f} for {len(keywords)} ideas")
        else:
            keywords = read_csv(args.csv)
    except SourceError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    clusters = merge_variants(keywords)
    judge(clusters, args.seed, BLOCKED | {word_key(w.lower()) for w in args.block})
    pages = group_pages(clusters)
    html_path.write_text(render_html(args.name, args.seed, clusters, pages), encoding="utf-8")
    write_csv(csv_path, clusters, pages)

    counts = {v: sum(c.verdict == v for c in clusters) for v in ("keep", "check", "remove")}
    print(f"{len(keywords)} keywords -> {len(clusters)} unique searches -> {len(pages)} pages")
    print(f"{counts['keep']} kept, {counts['check']} to check, {counts['remove']} removed")
    print(f"Saved {html_path} and {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
