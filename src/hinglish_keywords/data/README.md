# Word data

- `hindi_words.tsv` comes from the [Dakshina dataset](https://github.com/google-research-datasets/dakshina)
  by Google Research (Roark et al., 2020), licensed under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). This file keeps that licence.
  Changes: only the Hindi `train` and `dev` lexicons are used, each word is on one line, and rare
  spellings that do not sound like the word are left out. `scripts/build_dictionary.py` makes it.
  The dataset's `test` lexicon is left out on purpose, so it can be used as an unseen test.
- `extra_words.tsv` holds common shop words missing from Dakshina. Claude (an AI) wrote them. It is
  covered by this project's MIT licence.
- `real_words.txt` holds real English words that look like typos, such as `horse` for `house`. They
  come from Webster's Second International (1934), which is in the public domain.
  `scripts/build_real_words.py` makes it. Run it again after changing the English word list.

Each line of a `.tsv` file is a Hindi word, a Tab, then its spellings with the most common first. In
`hindi_words.tsv` the number after each spelling is how many people typed it that way.
