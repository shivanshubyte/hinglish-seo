# hinglish-keywords

A Python tool that joins different spellings of Hindi and Hinglish search keywords, then tells a
business which web pages to build.

This is a portfolio project, built to practise industry-level work: tests, honest evaluation, clear
docs and automatic checks. It is not a product, and reports are not sold. The owner needs to be able to
explain every part of it in an interview.

Read `docs/PLAN.md` for the current task.

## How to work

- Use simple English.
- Do one task at a time, in the order in `docs/PLAN.md`.
- Before changing code, show a short plan and wait for a yes.
- After each change, explain what changed, why, and how to describe it in an interview.
- Ask before every commit, every push, and anything that costs money.
- Report real results. If a test fails or a score drops, say so.
- When a task is done, tick it in `docs/PLAN.md`.

## Commands

Run these from the project folder.

```bash
python3 -m venv .venv                      # first time only
.venv/bin/pip install -e ".[dev]"          # first time only
.venv/bin/pytest                           # tests
.venv/bin/python eval/run_eval.py --errors # accuracy score and every mistake
.venv/bin/hinglish-keywords examples/tiffin.csv --seed "ghar ka khana" --seed "tiffin service" --name "Asha Tiffins"
```

Run the tests and the accuracy score after every change to `src/`.

## Where things are

| File | What it does |
|---|---|
| `src/hinglish_keywords/normalize.py` | Turns each word into a spelling key |
| `src/hinglish_keywords/lexicon.py` | Word lists and exceptions |
| `src/hinglish_keywords/typos.py` | Fixes one-letter typos of listed English words |
| `src/hinglish_keywords/cluster.py` | Joins spellings, filters keywords, groups them into pages |
| `src/hinglish_keywords/sources.py` | Reads CSV files and the paid DataForSEO API |
| `src/hinglish_keywords/report.py` | Writes the HTML report and the CSV |
| `src/hinglish_keywords/search.py` | Dictionary search for one or more words |
| `src/hinglish_keywords/data/` | The dictionary words and their licence |
| `src/hinglish_keywords/cli.py` | The command people run |
| `eval/` | Labelled keywords and the scoring script |

## Rules for a fair accuracy score

- Tune rules on `eval/dev.tsv` only.
- Never fix a mistake found in an unseen test file while still calling that file unseen.
- Test keywords may be labelled by a separate AI helper that sees only the labelling rules and the
  keywords, never the tool's code or results. The owner approved this on 30 December 2026.
- The owner checks a random sample of those labels. Record how often the owner agrees.
- Freeze new labels before running the tool on them.
- When publishing a score, say how many keywords it used and who labelled them.

## Never

- Run `--live` without asking. Each run costs money.
- Put passwords or API keys in code. Use environment variables.
- Commit client files or client reports.
- Promise anyone Google rankings or visitor numbers.
- Add a dependency without asking. The tool currently needs only Python.
