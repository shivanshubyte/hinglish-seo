"""Merge spelling variants, filter by relevance, and group keywords into pages."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .lexicon import BLOCKED, DETAILS, ENGLISH, INTENTS, LOANWORDS, OCCASIONS, ORDERING, STOPWORDS
from .normalize import has_other_script, phrase_key, tokenize, word_key

VOWELS = set("aeiou")
PROTECTED = ENGLISH | set(LOANWORDS.values())
SECTIONS = ("general", "price", "local", "buy", "how-to")  # order on a page
LEAST_FOR_THEME = 3  # searches needed before a theme gets its own page
SIZE = re.compile(r"\d+[a-z]{0,2}")  # 1, 500g, 2kg
DETAIL_KEYS = (
    {word_key(w) for w in DETAILS} | STOPWORDS | {w for words in INTENTS.values() for w in words}
)
OCCASION_KEYS = {word_key(w) for w in OCCASIONS}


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
    """The searches that one web page can answer."""

    clusters: list[Cluster] = field(default_factory=list)
    product: str = ""  # the seed, if this is a product's main page

    @property
    def title(self) -> str:
        """The product, or for a theme its most searched (or simplest) keyword."""
        if self.product:
            return self.product
        best = min(
            self.clusters, key=lambda c: (-(c.volume or 0), len(_extra_words(set(c.key))), len(c.key))
        )
        return best.main.text

    @property
    def volume(self) -> int | None:
        volumes = [c.volume for c in self.clusters if c.volume is not None]
        return sum(volumes) if volumes else None

    @property
    def sections(self) -> list[tuple[str, list[Cluster]]]:
        """The page's searches split by what the person wants."""
        found = [(s, [c for c in self.clusters if intent_of(c.key) == s]) for s in SECTIONS]
        return [(section, clusters) for section, clusters in found if clusters]


def _extra_words(words: set[str]) -> set[str]:
    """Drop words that only add a detail: sizes, distances, prices and small words."""
    return {w for w in words if w not in DETAIL_KEYS and not SIZE.fullmatch(w)}


def _singular(word: str, words: set[str]) -> str:
    """Return "box" for "boxes" when both are used."""
    for ending in ("es", "s"):
        if word.endswith(ending) and word[: -len(ending)] in words:
            return word[: -len(ending)]
    return word


def _skeleton(key: str) -> str:
    return "".join(c for c in key if c not in VOWELS)


def _one_inner_vowel_apart(a: str, b: str) -> bool:
    """True for mehndi/mehandi. False for kapda/kapde, where the end differs.

    An extra vowel must sit between consonants, so ladkio (girls) and ladko (boys)
    stay apart.
    """
    if a[-1] != b[-1] or a[0] != b[0]:
        return False
    if len(a) == len(b):
        diffs = [(x, y) for x, y in zip(a, b) if x != y]
        return len(diffs) == 1 and set(diffs[0]) <= VOWELS
    if len(a) > len(b):
        a, b = b, a
    return len(b) - len(a) == 1 and any(
        b[i] in VOWELS and not {b[i - 1], b[i + 1]} & VOWELS and b[:i] + b[i + 1:] == a
        for i in range(1, len(b) - 1)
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
    # Text we cannot read gets an empty key, so it is reported but never joined.
    keyed = [(() if has_other_script(k.text) else phrase_key(k.text), k) for k in keywords]
    shared = _similar_words({word for key, _ in keyed for word in key})
    groups: dict[tuple[str, ...], dict[str, Keyword]] = defaultdict(dict)
    unread: dict[str, dict[str, Keyword]] = defaultdict(dict)
    for key, keyword in keyed:
        group = groups[tuple(shared[w] for w in key)] if key else unread[keyword.text]
        seen = group.get(keyword.text)
        if seen is None or (keyword.volume or 0) > (seen.volume or 0):
            group[keyword.text] = keyword
    clusters = [
        Cluster(key, sorted(g.values(), key=lambda k: -(k.volume or 0)))
        for key, g in groups.items()
    ]
    for text, g in unread.items():
        if has_other_script(text):
            verdict, reason = "check", "uses a script this tool cannot read yet"
        else:
            verdict, reason = "remove", "has no words"
        clusters.append(Cluster((), list(g.values()), verdict, reason))
    return sorted(clusters, key=lambda c: -(c.volume or 0))


def _topic(key: tuple[str, ...]) -> set[str]:
    return {w for w in key if w not in STOPWORDS}


def _match_seeds(
    clusters: list[Cluster], seeds: list[str]
) -> tuple[dict[str, str], list[frozenset[str]]]:
    """Return the shared key of every word, and the topic words of every seed."""
    seed_keys = [phrase_key(s) for s in seeds]
    shared = _similar_words({w for c in clusters for w in c.key} | {w for k in seed_keys for w in k})
    topics = [frozenset(shared[w] for w in _topic(k)) for k in seed_keys]
    return shared, [t for t in topics if t]


def has_topic(seed: str) -> bool:
    """False for seeds such as "best" that do not name anything to sell."""
    return not has_other_script(seed) and bool(_topic(phrase_key(seed)))


def _contains(key: tuple[str, ...], phrase: tuple[str, ...]) -> bool:
    """True if the words of `phrase` appear in `key`, side by side and in order."""
    size = len(phrase)
    return any(key[i:i + size] == phrase for i in range(len(key) - size + 1))


def judge(clusters: list[Cluster], seeds: list[str], blocked=BLOCKED) -> None:
    """Mark each cluster keep, check or remove, and record why.

    `blocked` holds words or phrases as people type them. One that is part of a
    seed is ignored, because the business sells it.
    """
    seed_keys = [phrase_key(s) for s in seeds]
    shared, seed_topics = _match_seeds(clusters, seeds)
    seed_words = set().union(*seed_topics) if seed_topics else set()

    blocked_keys = [(text, phrase_key(text)) for text in sorted(blocked)]
    blocked_keys = [
        (text, key) for text, key in blocked_keys
        if key and not any(_contains(seed, key) for seed in seed_keys)
    ]

    for cluster in clusters:
        if not cluster.key:  # merge_variants already explained this one
            continue
        key = {shared[w] for w in cluster.key}
        spellings = {phrase_key(v.text) for v in cluster.variants}
        bad = [text for text, b in blocked_keys if any(_contains(s, b) for s in spellings)]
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
            return "buy" if intent == "local" and ORDERING & set(key) else intent
    return "general"


def same_seeds(seeds: list[str], same: list[list[str]]) -> dict[str, str]:
    """Return every way to say each seed, mapped to the seed itself.

    With the seed "tiffin service" and the group ["tiffin", "dabba"], the result also
    has "dabba service".
    """
    found = {seed: seed for seed in seeds}
    for seed in seeds:
        words, key = tokenize(seed), phrase_key(seed)
        for group in same:
            for phrase in group:
                part = phrase_key(phrase)
                for i in range(len(key) - len(part) + 1):
                    if key[i:i + len(part)] == part:
                        for other in group:
                            new = words[:i] + tokenize(other) + words[i + len(part):]
                            found.setdefault(" ".join(new), seed)
    return found


def group_pages(
    clusters: list[Cluster], seeds: list[str], same: list[list[str]] | None = None
) -> list[Page]:
    """Make one page for each product, plus pages for its most common themes.

    A seed is a product. A theme is another word, such as "box" or "diwali", that
    appears in at least LEAST_FOR_THEME of that product's searches. Each group in
    `same` holds words with one meaning, such as ["box", "dabba"].
    """
    same = same or []
    ways = same_seeds(seeds, same)
    shared, topics = _match_seeds(clusters, list(ways))
    names: dict[frozenset[str], str] = {}
    for way, seed in ways.items():
        names.setdefault(frozenset(shared[w] for w in _topic(phrase_key(way))), seed)
    same_theme: dict[str, str] = {}
    for group in same:
        single = [key[0] for key in map(phrase_key, group) if len(key) == 1]
        for word in single:
            same_theme[shared.get(word, word)] = shared.get(single[0], single[0])
    kept = [(c, {shared[w] for w in c.key}) for c in clusters if c.verdict == "keep"]
    used = Counter(topic for topic in set(topics) for _, key in kept if topic <= key)
    words = {w for _, key in kept for w in key}
    items: list[tuple[Cluster, str, set[str]]] = []
    for cluster, key in kept:
        # "barfi mithai" is about barfi: with equal lengths, the less common product is more exact.
        topic = min(
            (topic for topic in topics if topic <= key),
            key=lambda t: (-len(t), used[t], sorted(t)), default=frozenset(),
        )
        themes = {_singular(w, words) for w in _extra_words(key - topic)}
        items.append((cluster, names.get(topic, ""), {same_theme.get(w, w) for w in themes}))

    counts = Counter((product, w) for _, product, themes in items for w in themes)
    allowed = {theme for theme, n in counts.items() if n >= LEAST_FOR_THEME}

    def theme_of(product: str, themes: set[str]) -> str:
        options = [w for w in themes if (product, w) in allowed]
        return min(
            options, key=lambda w: (w not in OCCASION_KEYS, -counts[product, w], w), default=""
        )

    # A theme can lose searches to a stronger one. Drop it if too few are left.
    while True:
        pages: dict[tuple[str, str], Page] = {}
        for cluster, product, themes in items:
            theme = theme_of(product, themes)
            page = pages.setdefault((product, theme), Page(product="" if theme else product))
            page.clusters.append(cluster)
        small = {k for k, p in pages.items() if k[1] and len(p.clusters) < LEAST_FOR_THEME}
        if not small:
            break
        allowed -= small
    return sorted(pages.values(), key=lambda p: (-(p.volume or 0), -len(p.clusters)))
