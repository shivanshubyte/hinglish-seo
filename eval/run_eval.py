"""Score variant matching against hand-labelled keywords.

    python eval/run_eval.py              # score every file
    python eval/run_eval.py --errors     # also list the mistakes

Every pair of keywords is a yes/no question: same phrase or not?
Precision: of the pairs we merged, how many were right.
Recall: of the pairs we should have merged, how many we found.
"""

from __future__ import annotations

import csv
import sys
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "src"))

from hinglish_keywords.cluster import Keyword, merge_variants  # noqa: E402


def load(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8") as f:
        return {r["keyword"]: r["cluster"] for r in csv.DictReader(f, delimiter="\t")}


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


def main() -> None:
    show_errors = "--errors" in sys.argv
    for name in ("dev", "holdout", "holdout2"):
        labels = load(HERE / f"{name}.tsv")
        if not labels:
            print(f"\n{name}: no keywords yet, skipped")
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
        if show_errors:
            predicted = methods["hinglish-keywords"]
            for label, pairs in (("WRONG MERGE", predicted - truth), ("MISSED", truth - predicted)):
                for pair in sorted(sorted(p) for p in pairs):
                    print(f"  {label}: {' | '.join(pair)}")


if __name__ == "__main__":
    main()
