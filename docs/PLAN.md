# Plan

Do the tasks in order. Each one is finished only when everything under "Done when" is true.

**Starting point (version 0.1.0):** 36 tests pass. On 109 unseen keywords the tool scores 100%
precision, 88.3% recall and 0.938 F1.

## [x] 1. Put the project on GitHub

Create the repository and make sure the automatic tests run there.

**Done when:**
- The code is in a repository on the owner's account.
- The GitHub test run is green on Python 3.10 and 3.13.
- The README has the real clone link.
- No client files, passwords or reports are in the repository.

## [ ] 2. Build a new unseen test set

The mistakes in `holdout.tsv` have been seen, so fixing them makes that file unfair as a test.
A new set must exist first.

1. The owner writes down the labelling rules. Decide the unclear cases, such as `paisa` / `paise`
   and `kapda` / `kapde`. Done: see `eval/LABELS.md`.
2. Collect at least 100 real keywords from several kinds of business. Done: Claude collected them
   from Google's search suggestions, without labels.
3. A separate AI helper labels them from `eval/LABELS.md` only, without seeing the tool. The owner
   checks about 20 random pairs.
4. Save them as `eval/holdout2.tsv` and add the file to `run_eval.py`.
5. Score once, and write down the result before changing any rule.

**Done when:**
- The labelling rules are in `eval/LABELS.md`.
- The new file has 100 or more keywords, all labelled, and the owner has checked a sample.
- The first score is recorded, even if it is lower than the old one.

**First score, 30 December 2026** (140 keywords, 52 true pairs, labels by AI): precision 100%, recall
53.8% (28 of 52), F1 0.700. The labels were committed first, in `44fde90`.

**Still open:** the owner has not checked a sample of the labels. The owner chose to move on and
correct any mistakes later. If a label changes, publish the score before and after the change.

## [x] 3. Fix the known spelling mistakes

`holdout.tsv` now becomes tuning data. Join `bachon` / `bacchon` / `bachchon` / `बच्चों`, and
`kamaye` / `कमाए`.

Also fix these, found in the December 2026 audit. Fixed after the first `holdout2.tsv` score:
- Wrong joins: `butter` / `better`, `pocket` / `packet`, `sleeper` / `slipper`,
  `kia car` / `kya car`, `main door` / `mein door`.
- `ganna juice machine` is removed because `ganna` is read as `gana` (song).
- Missed joins: `gaon` / `गांव`, `order` / `ऑर्डर`, `blouse` / `ब्लाउज`.

**Done when:**
- Each fix has a test that failed before the fix and passes after it.
- Precision on the tuning files has not dropped.
- The README shows the new score on `holdout2.tsv` and says how it was measured.

**Result, 30 December 2026:** `holdout2.tsv` went from 53.8% to 100% recall and `holdout.tsv` from
88.3% to 96.8%, both with 100% precision. Both files are now tuning data. The 3 misses left in
`holdout.tsv` are pairs that `eval/LABELS.md` now calls different, such as `ghutne` / `ghutno`.
Collect a new unseen test before claiming a new accuracy score.

## [x] Extra: dictionary search

Added on 30 December 2026: `--search` shows a word's spellings and the matching keywords in a file.

## [x] 4. Make a practice report and review it

On 30 December 2026 the project owner chose to skip Google Keyword Planner for now and to review a
practice report first. Showing it to a real shop owner is now task 8.

**Result:** a sweet-shop report for Delhi, made from 357 Google suggestions with no search counts. It is
stored outside this repository. The project owner asked for these changes:
1. Keep "mithai" (the sweets) and "sweet shop" (the place) as two pages, with `mithai ki dukan`
   searches on the shop page.
2. Put `mithai box` and `mithai ka dabba` on one page.
3. Show one city only: Delhi.

## [x] 5. Improve the report using that review

**Result:**
- Each product gets one page with price, location and ordering sections. The practice report went from
  163 pages to 18, and the tiffin example from 12 to 2.
- `--same` puts words with one meaning on one page. `--block` removes the other cities.
- Pages are named after the product, and "delivery near me" is under Ordering.

## [x] 6. Handle English typos

`tifin` should join `tiffin`, but `sale` and `sell` must stay apart.

**Done when:**
- Tests cover typos that should join and real words that should not.
- Precision has not dropped.

**Result, 30 December 2026:** precision is still 100% on all three keyword files. These files have no
typos in them, so the rule was also checked on other text:
- 4,502 spellings of Hindi words typed by people (Dakshina test set): 1 wrongly changed, `charton`.
- 19,171 different words from the manuals and Python code on a Mac: 11 changed, mostly code names.
  `stats` was a real mistake and is now protected.

## [ ] 7. Get it ready for a resume

**Done when:**
- The README has a picture of a report made from example data.
- The owner can explain the pipeline, precision, recall and the unseen test set without notes.
- The resume line uses only numbers that `run_eval.py` can reproduce.

## [ ] 8. Show the report to a real shop owner

Use a Google Keyword Planner export if possible, so the report has search counts.

**Done when:**
- A business owner has read the report and given feedback.
- The three most useful changes they asked for are written in this file, and made.
- The client's files are stored outside this repository.
- The project owner is happy to charge for the report.

## Later

- Make joins not depend on the other keywords in the file.
- Know common words with the same meaning, such as `dabba` and `tiffin`, without `--same`.
- Support more Indian languages.
