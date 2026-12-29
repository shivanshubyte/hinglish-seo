"""Make data/real_words.txt: real English words that look like typos of our listed words.

    python scripts/build_real_words.py /usr/share/dict/words /usr/share/dict/propernames

Run it again after changing ENGLISH in lexicon.py. The word lists on macOS come from
Webster's Second International (1934), which is in the public domain.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from hinglish_keywords.lexicon import ENGLISH  # noqa: E402
from hinglish_keywords.typos import close_words, english_fingerprint  # noqa: E402


def forms(word: str) -> set[str]:
    """The word with common endings, because the old list has few plurals."""
    stem = word[:-1] if word.endswith("e") else word
    if re.fullmatch(r"[^aeiou]*[aeiou][^aeiouwxy]", word):  # wed -> wedding, not weding
        stem += word[-1]
    found = {word, word + "s", word + "es", stem + "ed", stem + "ing"}
    if word.endswith("y"):
        found |= {word[:-1] + "ies", word[:-1] + "ied"}
    return found


def main(paths: list[str]) -> None:
    if not paths:
        sys.exit(__doc__)
    words = {
        word.strip().lower() for path in paths
        for word in Path(path).read_text(encoding="utf-8").splitlines() if word.strip().isalpha()
    }
    near = sorted(
        form for form in set().union(*map(forms, words))
        if form not in ENGLISH and close_words(form, any_letter=True)
    )
    out = ROOT / "src/hinglish_keywords/data/real_words.txt"
    out.write_text(f"# {english_fingerprint()}\n" + "\n".join(near) + "\n", encoding="utf-8")
    print(f"{len(near)} words saved to {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
