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

## [ ] 4. Make one report for a real business

Use a Google Keyword Planner export, or another file the owner is allowed to use.

**Done when:**
- A business owner has read the report and given feedback.
- The three most useful changes they asked for are written in this file.
- The client's files are stored outside this repository.

**So far, 30 December 2026:** a practice sweet-shop report was made from 357 Google suggestions and is
stored outside this repository. It has no search counts. No business owner has read it yet.

## [ ] 5. Improve the report using that feedback

**Done before the feedback, 30 December 2026:** the practice report suggested 163 pages, too many to
show anyone. Each product now gets one page with sections, which gives 19. The tiffin example went
from 12 pages to 2. The changes the business owner asks for are still to do.

**Done when:**
- The chosen changes are made and tested.
- The owner is happy to charge for the report.

## [ ] 6. Handle English typos

`tifin` should join `tiffin`, but `sale` and `sell` must stay apart.

**Done when:**
- Tests cover typos that should join and real words that should not.
- Precision has not dropped.

## [ ] 7. Get it ready for a resume

**Done when:**
- The README has a picture of a report made from example data.
- The owner can explain the pipeline, precision, recall and the unseen test set without notes.
- The resume line uses only numbers that `run_eval.py` can reproduce.

## Later

- Make joins not depend on the other keywords in the file.
- Link words with the same meaning, such as `dabba` and `tiffin`.
- Support more Indian languages.
