"""Command line entry point."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .cluster import group_pages, has_topic, judge, merge_variants, same_seeds
from .lexicon import BLOCKED
from .normalize import has_other_script, phrase_key
from .report import render_html, write_csv
from .search import search_text
from .sources import SourceError, fetch_ideas, read_csv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hinglish-keywords",
        description="Turn messy Hindi and Hinglish keywords into a plan of pages to build.",
    )
    parser.add_argument("csv", nargs="?", help="CSV with a keyword column (volume is optional)")
    parser.add_argument("--live", action="store_true",
                        help="get ideas from DataForSEO instead of a CSV (costs money)")
    parser.add_argument("--seed", action="append", default=[], metavar="TOPIC",
                        help='what the business sells, e.g. "ghar ka khana" (repeatable)')
    parser.add_argument("--search", metavar="WORDS",
                        help="look up words like a dictionary; add a CSV to see matching keywords")
    parser.add_argument("--name", default="your business", help="business name for the report")
    parser.add_argument("--block", action="append", default=[], metavar="WORDS",
                        help="remove keywords containing this word or phrase (repeatable)")
    parser.add_argument("--same", action="append", default=[], metavar="WORDS",
                        help='words with one meaning, e.g. "box, dabba", to put on one page (repeatable)')
    parser.add_argument("--language", choices=("hi", "en"), default="hi",
                        help="DataForSEO language (default: hi)")
    parser.add_argument("--limit", type=int, default=200, help="most ideas to fetch with --live")
    parser.add_argument("--out", default="report.html", help="report file; a .csv is saved beside it")
    return parser


def output_paths(out: str) -> tuple[Path, Path]:
    """Return the .html and .csv paths. Other dots in the name are kept."""
    path = Path(out)
    if path.suffix.lower() in (".html", ".htm", ".csv"):
        path = path.with_suffix("")
    return path.with_name(path.name + ".html"), path.with_name(path.name + ".csv")


def prepare_output(paths: tuple[Path, Path]) -> None:
    """Make the folder and check we can write, before any money is spent."""
    folder = paths[0].parent
    folder.mkdir(parents=True, exist_ok=True)
    for path in paths:
        if path.is_dir():
            raise IsADirectoryError(None, "it is a folder", str(path))
        if not os.access(path if path.exists() else folder, os.W_OK):
            raise PermissionError(None, "no permission to write", str(path))


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.search is not None:
        if args.live or args.seed or args.block or args.same:
            parser.error("--search works on its own, without --live, --seed, --block or --same")
        if has_other_script(args.search) or not phrase_key(args.search):
            parser.error("--search needs a word in Hindi, Hinglish or English")
        try:
            keywords = read_csv(args.csv) if args.csv else None
        except SourceError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
        print(search_text(args.search.strip(), keywords, args.csv or ""))
        return 0
    if not args.seed:
        parser.error("say what the business sells with --seed, or look up a word with --search")
    if bool(args.csv) == args.live:
        parser.error("give a CSV file or --live, not both")
    if not 1 <= args.limit <= 1000:
        parser.error("--limit must be between 1 and 1000")
    for seed in args.seed:
        if not has_topic(seed):
            parser.error(f'--seed "{seed}" does not name a topic; say what the business sells, '
                         "in Hindi, Hinglish or English")
    for words in args.block:
        if not phrase_key(words):
            parser.error(f'--block "{words}" has no words the tool can read')
    same = [[phrase.strip() for phrase in group.split(",")] for group in args.same]
    for text, group in zip(args.same, same):
        if len(group) < 2 or not all(phrase_key(phrase) for phrase in group):
            parser.error(f'--same "{text}" needs two or more words with commas between them')
    if Path(args.out).name in ("", ".."):
        parser.error("--out needs a file name")
    html_path, csv_path = output_paths(args.out)
    if args.csv and os.path.exists(args.csv) and any(
        p.exists() and p.samefile(args.csv) for p in (html_path, csv_path)
    ):
        parser.error("--out would overwrite your input file; choose another name")

    try:
        prepare_output((html_path, csv_path))
        if args.live:
            keywords, cost = fetch_ideas(args.seed, args.language, args.limit)
            print(f"DataForSEO charged ${cost:.4f} for {len(keywords)} ideas")
        else:
            keywords = read_csv(args.csv)
    except SourceError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error: could not save to {e.filename}: {e.strerror}", file=sys.stderr)
        return 1

    clusters = merge_variants(keywords)
    judge(clusters, list(same_seeds(args.seed, same)), BLOCKED | set(args.block))
    pages = group_pages(clusters, args.seed, same)
    html_path.write_text(render_html(args.name, args.seed, clusters, pages), encoding="utf-8")
    write_csv(csv_path, clusters, pages)

    counts = {v: sum(c.verdict == v for c in clusters) for v in ("keep", "check", "remove")}
    print(f"{len(keywords)} keywords -> {len(clusters)} unique searches -> {len(pages)} pages")
    print(f"{counts['keep']} kept, {counts['check']} to check, {counts['remove']} removed")
    print(f"Saved {html_path} and {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
