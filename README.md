# hinglish-keywords

People in India type the same search many ways: `ghar ka khana`, `ghar ka khaana`, `घर का खाना`.
Keyword tools list these as separate rows. This one joins them, drops irrelevant keywords, and
tells a business which web pages to build.

```
28 keywords -> 22 unique searches -> 12 pages
```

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

## Accuracy

Each pair of keywords is a yes/no question: is this the same phrase, spelled differently?

| Newest test: 140 unseen keywords (`holdout2.tsv`) | Precision | Recall | F1 |
|---|---|---|---|
| Fuzzy text match (0.85) | 37.5% | 28.8% | 0.326 |
| **hinglish-keywords** | **100.0%** | **53.8%** | **0.700** |

| Older test: 109 keywords (`holdout.tsv`) | Precision | Recall | F1 |
|---|---|---|---|
| Fuzzy text match (0.85) | 83.3% | 37.2% | 0.515 |
| **hinglish-keywords** | **100.0%** | **88.3%** | **0.938** |

On the newest test it made no wrong joins, but found only 28 of the 52 pairs it should join. Most
misses come from a few words: `lehenga`, and `fridge` and `makeup` written in Hindi script.

Run `python eval/run_eval.py --errors` to reproduce this and see every mistake.

Read these numbers with care:

- Both tests are small, and Claude (an AI) made the labels. No person has checked the `holdout2.tsv`
  labels yet. A Hindi speaker should review them.
- The rules were tuned on `dev.tsv` only. Each table is the first score on that file.
- The `holdout2.tsv` labels were committed before scoring. See `eval/LABELS.md`.
- Fuzzy matching cannot link Hindi script to Roman script, which lowers its recall.
- If you fix a mistake found in a test file, that file is no longer unseen. Label new keywords
  before you publish a new score.

## How it works

1. **Romanize.** Hindi script becomes Roman letters, without the silent "a" (`कमरा` → `kamra`).
2. **Fold.** Spellings that sound alike get one key (`sabzi`, `sabji` → `sabji`). Known English
   words are left alone, so `sale` and `sell` stay apart.
3. **Join.** Long words that differ by one inner vowel are merged (`mehndi`, `mehandi`).
4. **Filter.** Each keyword is marked keep, check or remove, with a reason.
5. **Group.** Keywords with the same topic and intent go on one page.

Variant volumes are not added up, because a keyword source may report one shared number for
close spellings. The largest is used.

## Known gaps

- Some different words are wrongly joined: `butter` / `better`, `pocket` / `packet`,
  `kia car` / `kya car`. The test sets above have no pairs like these, so 100% precision there
  does not mean the tool never joins wrongly.
- `ganna` (sugarcane) is read as `gana` (song), so `ganna juice` can be removed by mistake.
- `gaon` / `गांव`, `order` / `ऑर्डर` and `blouse` / `ब्लाउज` are not joined yet.
- `bachon`, `bacchon` and `bachchon` are not joined yet.
- `kamaye` and `कमाए` are not joined yet.
- English typos such as `tifin` are not corrected.
- Words with the same meaning (`dabba`, `tiffin`) are not linked.
- Only Hindi, Hinglish and English are supported.

Word lists live in `src/hinglish_keywords/lexicon.py`. They are the easiest place to start.

## Development

```bash
pip install -e ".[dev]"
pytest
```

MIT licensed.
