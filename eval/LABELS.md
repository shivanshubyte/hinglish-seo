# Labelling rules for holdout2.tsv

**The rule:** two keywords get the same label only if they are the same words in the same form,
spelled differently. Different grammar or a different word means a different label.

| Pair | Label | Why |
|---|---|---|
| `khana` / `khaana` / `खाना` | Same | One word, spelled differently |
| `paisa` / `paise` | Different | Different form of the word |
| `kapda` / `kapde` | Different | Different form of the word |
| `ghutne` / `ghutno` | Different | Different form of the word |
| `sona` / `sone` | Different | Different form of the word |
| `dawa` / `dawai` | Different | Different word |

## How to label

1. Start from the keywords already in `holdout2.tsv` (see below).
2. Label them without running the tool.
3. In `holdout2.tsv`, write one keyword per line: label, one Tab, keyword.
4. Give keywords the same label (`n01`, `n02`, ...) only when the rule says "same".
5. Do not list the same keyword twice.
6. Check the format with `.venv/bin/python eval/run_eval.py --check`. This does not run the tool.
7. Finish all the labels before scoring. Do not change them to improve the score.

The older `holdout.tsv` was labelled before this rule existed. It treats `paisa` / `paise`,
`ghutne` / `ghutno` and `dawa` / `dawai` as the same.

## Where the keywords came from

Claude (an AI) collected them from Google's search suggestions for India on 29 December 2026. It
searched for topics from six kinds of business, using several spellings and Hindi script, and kept
the first four new suggestions from each search. It did not add labels or run the tool on them.

## Who labelled them

A separate AI helper (Claude) added the labels on 30 December 2026. It opened only the rules above
and the keywords, not the tool's code or results. Its session also showed it the general project notes
in `CLAUDE.md` and some of the owner's messages, which it reported not using. These are not human
labels. The owner started labelling by voice, but those answers were not used.

The owner was given 20 random pairs to check, but only glanced at them. Treat these labels as **not
checked by a person**. They were committed before the tool was first scored on them.
