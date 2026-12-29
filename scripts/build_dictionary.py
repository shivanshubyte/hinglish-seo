"""Make data/hindi_words.tsv from the Hindi lexicons of the Dakshina dataset.

    python scripts/build_dictionary.py hi.translit.sampled.train.tsv hi.translit.sampled.dev.tsv

Do not pass the test lexicon. It is kept as an unseen test.
"""

import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from hinglish_keywords.normalize import word_key  # noqa: E402


def main(paths: list[str]) -> None:
    if not paths or any(".test." in p for p in paths):
        sys.exit(__doc__)
    words: dict[str, dict[str, int]] = defaultdict(dict)
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            native, spelling, count = line.split("\t")
            words[native][spelling] = int(count)
    lines = []
    for native, spellings in sorted(words.items()):
        # One person's odd spelling is noise unless it sounds like the word.
        good = {s: n for s, n in spellings.items() if n > 1 or word_key(s) == word_key(native)}
        ranked = sorted((good or spellings).items(), key=lambda item: (-item[1], item[0]))
        lines.append(native + "\t" + " ".join(f"{s}:{n}" for s, n in ranked))
    out = ROOT / "src/hinglish_keywords/data/hindi_words.tsv"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} words saved to {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
