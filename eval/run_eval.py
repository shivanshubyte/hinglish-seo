"""Score variant matching against hand-labelled keywords.

    python eval/run_eval.py              # score every file
    python eval/run_eval.py --errors     # also list the mistakes
    python eval/run_eval.py --check      # check the files only, without running the tool

It exits with an error if a file is badly formatted or a score drops below MINIMUMS.

Every pair of keywords is a yes/no question: same phrase or not?
Precision: of the pairs we merged, how many were right.
Recall: of the pairs we should have merged, how many we found.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "src"))

from hinglish_keywords.cluster import Keyword, merge_variants  # noqa: E402


FILES = ("dev", "holdout", "holdout2")
# Lowest allowed precision and recall. Raise these when the tool improves.
MINIMUMS = {"dev": (1.0, 1.0), "holdout": (1.0, 0.96), "holdout2": (1.0, 1.0)}
# Do not score the new test set until it is big enough to be finished.
NEEDED = {"holdout2": 100}


class LabelError(Exception):
    """One line for each problem in a label file."""


class Unfinished(LabelError):
    """The only problem is that some keywords have no label yet."""


def load(path: Path) -> dict[str, str]:
    """Read keyword -> label. Raise LabelError listing every bad line."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    problems = []
    unlabelled = 0
    if not lines or lines[0] != "cluster\tkeyword":
        problems.append('line 1: must be "cluster", one Tab, "keyword"')
    labels: dict[str, str] = {}
    seen: dict[str, int] = {}
    names: dict[int, str] = {}
    for number, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != 2:
            problems.append(f"line {number}: needs a label, one Tab and a keyword")
            continue
        label, keyword = parts
        if not label:
            unlabelled += 1
        elif not re.fullmatch(r"[a-z][0-9]{2,}", label):
            problems.append(f'line {number}: label "{label}" should look like n01')
        elif names.setdefault(int(label[1:]), label) != label:
            problems.append(f'line {number}: "{label}" and "{names[int(label[1:])]}" look like one label')
        if not keyword.strip() or keyword != keyword.strip():
            problems.append(f"line {number}: keyword is empty or has extra spaces around it")
            continue
        same = " ".join(unicodedata.normalize("NFC", keyword).casefold().split())
        if same in seen:
            problems.append(f'line {number}: "{keyword}" is already on line {seen[same]}')
        seen.setdefault(same, number)
        labels[keyword] = label
    if unlabelled and not problems:
        raise Unfinished(f"{path.name}: {unlabelled} of {len(labels)} keywords have no label yet")
    if unlabelled:
        problems.append(f"has {unlabelled} keywords with no label yet")
    if problems:
        raise LabelError("\n".join(f"{path.name} {p}" for p in problems))
    return labels


def same_label(labels: dict[str, str]) -> set[frozenset]:
    return {frozenset(p) for p in combinations(labels, 2) if labels[p[0]] == labels[p[1]]}


def tool_pairs(words: list[str]) -> set[frozenset]:
    clusters = merge_variants([Keyword(w) for w in words])
    return {
        frozenset(p) for c in clusters
        for p in combinations([v.text for v in c.variants], 2)
    }


def fuzzy_pairs(words: list[str], threshold: float) -> set[frozenset]:
    return {
        frozenset(p) for p in combinations(words, 2)
        if SequenceMatcher(None, *p).ratio() >= threshold
    }


def score(predicted: set, truth: set) -> tuple[float, float, float]:
    hits = len(predicted & truth)
    precision = hits / len(predicted) if predicted else 1.0
    recall = hits / len(truth) if truth else 1.0
    f1 = 2 * precision * recall / (precision + recall) if hits else 0.0
    return precision, recall, f1


def below_minimum(name: str, precision: float, recall: float) -> bool:
    lowest_precision, lowest_recall = MINIMUMS.get(name, (0.0, 0.0))
    return precision < lowest_precision or recall < lowest_recall


def main() -> int:
    show_errors = "--errors" in sys.argv
    failed = False
    for name in FILES:
        try:
            labels = load(HERE / f"{name}.tsv")
        except Unfinished as e:
            print(f"\n{e}, not scored")
            failed = failed or name in MINIMUMS or "--check" in sys.argv
            continue
        except LabelError as e:
            print(f"\n{e}")
            failed = True
            continue
        if "--check" in sys.argv:
            print(f"{name}: format is fine, {len(labels)} keywords, {len(set(labels.values()))} labels")
            continue
        if len(labels) < NEEDED.get(name, 1):
            print(f"\n{name}: {len(labels)} of {NEEDED.get(name, 1)} keywords, not scored yet")
            continue
        blank = sum(not (label or "").strip() for label in labels.values())
        if blank:
            print(f"\n{name}: {blank} of {len(labels)} keywords still need a label, skipped")
            continue
        words, truth = list(labels), same_label(labels)
        print(f"\n{name}: {len(words)} keywords, {len(truth)} true pairs")
        print(f"{'method':<22}{'precision':>10}{'recall':>9}{'F1':>8}")
        methods = {
            "fuzzy match (0.85)": fuzzy_pairs(words, 0.85),
            "fuzzy match (0.95)": fuzzy_pairs(words, 0.95),
            "hinglish-keywords": tool_pairs(words),
        }
        for method, predicted in methods.items():
            p, r, f = score(predicted, truth)
            print(f"{method:<22}{p:>10.1%}{r:>9.1%}{f:>8.3f}")
        if below_minimum(name, *score(methods["hinglish-keywords"], truth)[:2]):
            print(f"  FAILED: {name} is below its lowest allowed score")
            failed = True
        if show_errors:
            predicted = methods["hinglish-keywords"]
            for label, pairs in (("WRONG MERGE", predicted - truth), ("MISSED", truth - predicted)):
                for pair in sorted(sorted(p) for p in pairs):
                    print(f"  {label}: {' | '.join(pair)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
