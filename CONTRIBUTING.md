# Contributing

This is a student project built on one student's own scholarship
research. Small, careful changes are welcome.

## What to check before a change

- Run the tests: `python -m pytest tests/ -q`. The model is not loaded
  in tests, so the suite stays fast and deterministic.
- Re-run the evaluation and confirm the stored results still match:
  `python scripts/run_retrieval_eval.py` and
  `python scripts/run_ranking_eval.py`. If a number changes, say why in
  the commit message. Never type a result number by hand.
- When the database or the test suite grows, update the counts in
  README, ARCHITECTURE and DEVPOST in the same commit, so the docs
  never disagree with the code about the size of the project.
- Redraw the charts after any evaluation change:
  `python scripts/plot_evaluation.py`.
- Every scholarship fact must trace to a source: the programme page or
  the research files. Never invent a deadline, an amount or a rule. If
  a link is missing, leave it empty.
- Keep the writing plain and student-made. No em or en dashes, no
  double-slash labels, no invented numbers.
- Do not commit private application drafts or personal details. The
  bundled `knowledge-base/` holds public programme facts only.

## How to run the app

See the README. The app needs no API key. The first explanation
request loads the local model, which takes about 26 seconds.
