# Claims Ledger: Mustaqbil

Measured 12 December 2026 unless a row names another source file.
Status words: supported means the evidence file contains the number.

| Claim | Evidence | Status |
| --- | --- | --- |
| 28 scholarships in the database | `data/scholarships.json`, README feature list | supported |
| 390 passages in the retrieval index | `evaluation/comparison.json`, field passages | supported |
| B0 keyword overlap precision at 3 is 16/16, abstention 0/8 | `evaluation/comparison.json` | supported |
| B1 TF-IDF unigrams precision at 3 is 16/16, abstention 0/8 | `evaluation/comparison.json` | supported |
| P1 shipped retriever precision at 3 is 16/16, abstention 8/8, combined 24/24 | `evaluation/comparison.json`, `evaluation/retrieval_results.json` | supported |
| Ranking top 1 is 5/10 and top 3 hit rate is 7/10 on authored profiles | `evaluation/ranking_results.json` | supported, weak result reported |
| Test suite passes 47 tests | local run 12 December 2026, `python -m pytest tests/ -q` | supported |
| Real student usage or application outcomes | no usage data collected | not claimed |
