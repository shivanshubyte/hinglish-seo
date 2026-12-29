"""Merge spelling variants, filter by relevance, and group keywords into pages."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .lexicon import BLOCKED, ENGLISH, INTENTS, LOANWORDS, STOPWORDS
from .normalize import phrase_key

VOWELS = set("aeiou")
PROTECTED = ENGLISH | set(LOANWORDS.values())


@dataclass(frozen=True)
class Keyword:
    text: str
    volume: int | None = None
    cpc: float | None = None


@dataclass
class Cluster:
    """One search idea, with every spelling people use for it."""

    key: tuple[str, ...]
    variants: list[Keyword]
    verdict: str = "keep"  # keep, check or remove
    reason: str = ""

    @property
    def main(self) -> Keyword:
        return self.variants[0]

    @property
    def volume(self) -> int | None:
        # Google may report one shared number for close variants, so adding
        # them up could count the same searches twice. Use the largest.
        volumes = [v.volume for v in self.variants if v.volume is not None]
        return max(volumes) if volumes else None


@dataclass
class Page:
    """A group of clusters that one web page can target."""

    intent: str
    clusters: list[Cluster] = field(default_factory=list)

    @property
    def title(self) -> str:
        return self.clusters[0].main.text

    @property
    def volume(self) -> int:
        return sum(c.volume or 0 for c in self.clusters)


def _skeleton(key: str) -> str:
    return "".join(c for c in key if c not in VOWELS)


def _one_inner_vowel_apart(a: str, b: str) -> bool:
    """True for mehndi/mehandi. False for kapda/kapde, where the end differs."""
    if a[-1] != b[-1] or a[0] != b[0]:
        return False
    if len(a) == len(b):
        diffs = [(x, y) for x, y in zip(a, b) if x != y]
        return len(diffs) == 1 and set(diffs[0]) <= VOWELS
    if len(a) > len(b):
        a, b = b, a
    return len(b) - len(a) == 1 and any(
        b[i] in VOWELS and b[:i] + b[i + 1:] == a for i in range(1, len(b) - 1)
    )


def _similar_words(words: set[str]) -> dict[str, str]:
    """Map near-identical long Hindi words to one shared key."""
    parent = {w: w for w in words}

    def find(w: str) -> str:
        while parent[w] != w:
            w = parent[w]
        return w

    buckets = defaultdict(list)
    for word in sorted(words):
        skeleton = _skeleton(word)
        if len(word) >= 5 and len(skeleton) >= 3 and word not in PROTECTED:
            buckets[skeleton].append(word)
    for bucket in buckets.values():
        for i, a in enumerate(bucket):
            for b in bucket[i + 1:]:
                if _one_inner_vowel_apart(a, b):
                    parent[find(b)] = find(a)
    return {w: find(w) for w in words}


def merge_variants(keywords: list[Keyword]) -> list[Cluster]:
    """Group keywords that are the same phrase spelled differently."""
    keyed = [(phrase_key(k.text), k) for k in keywords]
    shared = _similar_words({word for key, _ in keyed for word in key})
    groups: dict[tuple[str, ...], dict[str, Keyword]] = defaultdict(dict)
    for key, keyword in keyed:
        if not key:
            continue
        group = groups[tuple(shared[w] for w in key)]
        seen = group.get(keyword.text)
        if seen is None or (keyword.volume or 0) > (seen.volume or 0):
            group[keyword.text] = keyword
    clusters = [
        Cluster(key, sorted(g.values(), key=lambda k: -(k.volume or 0)))
        for key, g in groups.items()
    ]
    return sorted(clusters, key=lambda c: -(c.volume or 0))


def _topic(key: tuple[str, ...]) -> set[str]:
    return {w for w in key if w not in STOPWORDS}


def judge(clusters: list[Cluster], seeds: list[str], blocked=BLOCKED) -> None:
    """Mark each cluster keep, check or remove, and record why."""
    words = {w for c in clusters for w in c.key}
    seed_keys = [phrase_key(s) for s in seeds]
    shared = _similar_words(words | {w for k in seed_keys for w in k})
    seed_topics = [t for t in ({shared[w] for w in _topic(k)} for k in seed_keys) if t]
    seed_words = set().union(*seed_topics) if seed_topics else set()

    for cluster in clusters:
        key = {shared[w] for w in cluster.key}
        bad = sorted(w for w in key if w in blocked and w not in seed_words)
        if bad:
            cluster.verdict, cluster.reason = "remove", f'contains "{bad[0]}"'
        elif not seed_topics or any(topic <= key for topic in seed_topics):
            cluster.verdict, cluster.reason = "keep", ""
        elif key & seed_words:
            cluster.verdict = "check"
            cluster.reason = "matches only part of your topic"
        else:
            cluster.verdict = "remove"
            cluster.reason = "shares no word with your topic"


def intent_of(key: tuple[str, ...]) -> str:
    for intent, words in INTENTS.items():
        if any(w in words for w in key):
            return intent
    return "general"


def group_pages(clusters: list[Cluster]) -> list[Page]:
    """Group kept clusters that share both a topic and a search intent."""
    intent_words = {w for words in INTENTS.values() for w in words}
    pages: dict[tuple, Page] = {}
    for cluster in clusters:
        if cluster.verdict != "keep":
            continue
        intent = intent_of(cluster.key)
        topic = frozenset(_topic(cluster.key) - intent_words)
        page = pages.setdefault((intent, topic), Page(intent))
        page.clusters.append(cluster)
    return sorted(pages.values(), key=lambda p: -p.volume)
