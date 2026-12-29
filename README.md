# hinglish-keywords

[![test](https://github.com/shivanshubyte/hinglish-seo/actions/workflows/test.yml/badge.svg)](https://github.com/shivanshubyte/hinglish-seo/actions/workflows/test.yml)

People in India type the same search many ways: `ghar ka khana`, `ghar ka khaana`, `घर का खाना`.
Keyword tools list these as separate rows. This one joins them, drops irrelevant keywords, and
tells a business which web pages to build.

```
28 keywords -> 21 unique searches -> 2 pages
```

<img src="docs/report.png" width="600" alt="Example report: a Tiffin service page with sections for prices, location and ordering, and the searches for each one">

## What testing it showed

- **A second test told a different story.** The first test gave 88% recall. A new one, made from real
  Google suggestions, gave 54%. Both are published below. The new labels
  were committed before scoring.
- **100% precision hid wrong joins.** The test files had no traps such as `butter` / `better`, so an
  audit looked for them. Each fix has a test.
- **Real data broke the design.** A trial with 357 Google suggestions for a sweet shop gave 163 web
  pages. Grouping by product brought that down to 19.
- **Fixing typos can do harm.** Joining every word that is one letter off would change 755 real words,
  such as `horse` to `house`. The tool checks that a word is not real before it changes it.

## Try it

You need Python 3.10 or newer. There are no other dependencies.

```bash
git clone https://github.com/shivanshubyte/hinglish-seo.git
cd hinglish-seo
pip install -e .
hinglish-keywords examples/tiffin.csv --seed "ghar ka khana" --seed "tiffin service" --name "Asha Tiffins"
```

Open `report.html` to see the plan. `report.csv` has the same results for a spreadsheet.
The example business and its search volumes are made up.

## Use your own keywords

- **From a file:** pass any CSV with a `keyword` column. Google Keyword Planner exports work as they are.
- **From DataForSEO:** set `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD`, then run the command
  below. Each run costs money, and the tool prints the charge.

```bash
hinglish-keywords --live --seed "tiffin service" --limit 100
```

Add `--block WORDS` to remove keywords containing a word or phrase, such as `--block "near me"`.
Add `--same "box, dabba"` to put words with one meaning on one page. It does not change the accuracy
score, because it groups pages and does not join spellings.

## Search it like a dictionary

Type any Hindi, Hinglish or English word. Add a keyword file to see matching keywords too.

```bash
hinglish-keywords examples/tiffin.csv --search "khaana"
```

It shows the Hindi word, how people type it, and every matching keyword in your file. The built-in
dictionary has about 27,600 words. The keywords come only from the file you give it.

## Accuracy

Each pair of keywords is a yes/no question: is this the same phrase, spelled differently?

**First score on keywords the tool had never seen** (the fair measure):

| Test file | Precision | Recall | F1 | Fuzzy match F1 |
|---|---|---|---|---|
| `holdout2.tsv`, 140 keywords from Google suggestions | 100.0% | **53.8%** | 0.700 | 0.326 |
| `holdout.tsv`, 109 keywords | 100.0% | 88.3% | 0.938 | 0.515 |

**After fixing the mistakes those tests showed:**

| Test file | Precision | Recall | F1 |
|---|---|---|---|
| `holdout2.tsv` | 100.0% | 100.0% | 1.000 |
| `holdout.tsv` | 100.0% | 96.8% | 0.984 |

The second table shows the fixes work. It does not show how well the tool does on new keywords,
because the rules were changed after seeing these files. That needs a new unseen test.

Run `python eval/run_eval.py --errors` to reproduce the second table and see every mistake.
The first `holdout2.tsv` score can be reproduced from commit `44fde90`.

Read these numbers with care:

- Both tests are small, and Claude (an AI) made the labels. No person has checked the `holdout2.tsv`
  labels yet. A Hindi speaker should review them.
- For the first scores, the rules had been tuned on `dev.tsv` only.
- The `holdout2.tsv` labels were committed before scoring. See `eval/LABELS.md`.
- Fuzzy matching cannot link Hindi script to Roman script, which lowers its recall.
- If you fix a mistake found in a test file, that file is no longer unseen. Label new keywords
  before you publish a new score.

## How it works

1. **Romanize.** Hindi script becomes Roman letters, without the silent "a" (`कमरा` → `kamra`).
2. **Fix typos.** `tifin` becomes `tiffin`, unless the word is a real English or Hindi word itself.
3. **Fold.** Spellings that sound alike get one key (`sabzi`, `sabji` → `sabji`). Known English
   words are left alone, so `sale` and `sell` stay apart.
4. **Join.** Long words that differ by one inner vowel are merged (`mehndi`, `mehandi`).
5. **Filter.** Each keyword is marked keep, check or remove, with a reason.
6. **Group.** Each `--seed` is a product and gets one page, with sections for prices, location and
   ordering. A theme such as `rakhi` or `box` gets its own page if at least 3 searches mention it.

Variant volumes are not added up, because a keyword source may report one shared number for
close spellings. The largest is used.

## Known gaps

- English words missing from the word list can be wrongly joined when they sound alike. The test
  files have few such pairs, so 100% precision does not mean the tool never joins wrongly.
- English words in Hindi script are only joined if they are in the word list.
- Whether two words join can sometimes depend on the other keywords in the file.
- English typos are fixed only when one letter is wrong (`tifin`) or the misspelling is listed. Short
  words, and words that could be Hindi or another English word, are left alone.
- Words with the same meaning (`dabba`, `tiffin`) are linked only if you say so with `--same`.
- The 3-search rule for theme pages is a simple choice, not a measured one. Check the page list by eye.
- Only Hindi, Hinglish and English are supported.

Word lists live in `src/hinglish_keywords/lexicon.py`. They are the easiest place to start.

## Development

```bash
pip install -e ".[dev]"
pytest
```

The code is MIT licensed. The word list in `src/hinglish_keywords/data/hindi_words.tsv` comes from
Google's Dakshina dataset and is licensed under CC BY-SA 4.0. See the README in that folder.
