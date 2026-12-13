# Reproducibility: Mustaqbil

- Python 3.12.3 on the measurement machine, 12 December 2026.
- Dependencies are pinned in `requirements.txt` and
  `requirements-dev.txt`. The comparison run used scikit-learn
  1.10.0 and matplotlib 3.11.2 from a local environment.
- Retrieval comparison: `python scripts/run_comparison.py`.
  It reads `data/eval_queries.json` (16 answerable, 8 negative) and
  the bundled `knowledge-base/` documents (390 passages), then writes
  `evaluation/comparison.json` and `figures/comparison.png`.
- Retrieval evaluation: `python scripts/run_retrieval_eval.py`.
- Ranking evaluation: `python scripts/run_ranking_eval.py`.
- Tests: `python -m pytest tests/ -q`, 47 passed on 12 December 2026.
- No random seed is needed for retrieval. Ranking uses authored
  profiles in `data/eval_profiles.json`.
- Scholarship facts are a December 2026 snapshot. Deadlines change,
  so every fact must be confirmed on the official programme page.
