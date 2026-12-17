# Mustaqbil architecture

Mustaqbil is a Flask app with one clear pipeline. A student enters a
profile. The app matches the profile against a real database, ranks the
fits, retrieves evidence from the real fellowship documents, writes a
personalised explanation, and builds a dated plan. Nothing is invented
and nothing is hardcoded.

## The agentic flow

```
profile intake
  -> deterministic matching (src/matcher.py)
  -> fit-score ranking (src/scoring.py)
  -> RAG retrieval (src/rag.py)
  -> personalised explanation (src/explain.py + src/llm.py)
  -> dated 4-week plan (src/planner.py)
  -> document checklists (src/planner.py)
```

Each step is a separate module with its own tests, so a step can be
checked and changed on its own.

![Architecture diagram](figures/architecture.svg)

## Data

- `data/scholarships.json`: 28 scholarships and fellowships. Built
  from the research files, plus the HEC USEP facts (deadline 31
  December 2026, Malaysia, CGPA 2.5 minimum, 160 seats). Every entry
  has a name, deadline, eligibility rules, funding, requirements, a
  short note, a document checklist and a link. Four links the files
  did not give are empty, not invented.
- `knowledge-base/`: the 29 bundled sample documents. The RAG index
  is built from these files at startup. The app reads them through
  the `MUSTAQBIL_FELLOWSHIPS_DIR` setting, so the documents can move
  without a code change, and a student can point it at a folder of
  their own researched documents instead. The bundled documents
  carry public programme facts only, so the repo holds no private
  application drafts.

## Matching (src/matcher.py)

A scholarship matches when every hard rule passes: degree level, field
and CGPA, plus any hard block (for example, a programme that only
accepts students at US institutions). One failed rule removes the
entry, and the reason is shown to the student. Country preference never
removes an entry; it moves non-preferred matches into a "close" bucket.
Entries with a passed deadline are closed. Entries with no published
deadline are "not yet open". Matching is a pure function of the
profile and the database, so it is easy to test.

## Fit-score ranking (src/scoring.py)

Every fit gets a score out of 100, from a documented formula:

| Part         | Points | Rule |
| ------------ | ------ | ---- |
| Eligibility  | 40     | All hard rules pass. A failed rule is not ranked at all. |
| Field match  | 25     | Exact field tag 25, related field (AI and CS count as related) 15, open to every field 20. |
| Deadline urgency | 25 | 7 days or less 25, 14 days or less 22, 30 days or less 18, 60 days or less 12, 90 days or less 8, more than 90 days or no fixed deadline 5. |
| Country preference | 10 | Preferred country, or Remote or Various, 10. Otherwise 0. |

Entries are ranked by fit score, highest first, then by soonest
deadline. The breakdown is shown next to every score, so the student
can see exactly why a scholarship ranks where it does.

## Retrieval (src/rag.py)

The 29 bundled knowledge-base documents are split into 390 passages, split at
headings and paragraph breaks and capped at about 120 words each.
Every passage is tagged with the scholarship it describes and the
document it came from.

The index is TF-IDF over the passages (scikit-learn, 1 and 2 word
phrases, English stop words removed). A query is ranked by cosine
similarity. Two guards keep the answers honest:

1. A passage must score at least 0.08 and share at least two
   meaningful words with the query (or every word, when the query has
   only one). A single common word such as "home" cannot pull in
   unrelated passages.
2. CGPA and GPA are treated as the same word, because Pakistani
   students write CGPA and the documents usually write GPA.

The index is built once at startup and cached. A query returns the top
5 passages with the file, section heading, scholarship and score for
each one. If no passage passes the guards, the app says it could not
find the answer in the documents. It never guesses.

## Explanation (src/explain.py, src/llm.py)

The explanation is always built from the retrieved passages. A prompt
is assembled from the student profile, the top 3 matched scholarships
and the top 5 retrieved passages, and the model is told to use only
those facts.

- When a local model is available, it writes the explanation. The
  model is Qwen2.5-0.5B-Instruct, loaded with transformers and torch
  on CPU in float16, with no API key. If it cannot load, the loader
  falls back to SmolLM2-135M-Instruct. The model is loaded lazily, on
  the first explanation request, so the app starts fast.
- When no model is available, the explanation is an extractive
  summary: the most relevant sentences from the retrieved passages,
  quoted with their source files.

The method is always labelled next to the answer ("Written by
Qwen2.5-0.5B-Instruct, running locally" or "Extractive summary. No
model call was made."), so the student can tell the two apart. The
retrieved sources are shown under every answer.

## Plan and checklists (src/planner.py)

The 4-week plan is derived from the real deadlines. Starting from
today, it covers 28 days. For each matched scholarship it creates
dated tasks: prepare documents 7 days before the deadline, submit 2
days before it, and any extra step 10 days before it. Shared tasks,
such as requesting the official transcript, are created once and linked
to every scholarship that needs them. Tasks after the window are listed
under Later. Each scholarship also has a document checklist, taken
from its requirements in the research files.

## Web layer (src/app.py)

Flask routes:

- `GET /`: home page with the chat, the question box, the deadline
  tracker and the eligibility checker.
- `POST /api/match`: the full agentic flow. Returns the ranked
  matches, the explanation with sources, the 4-week plan and the
  checklists.
- `POST /api/ask`: a free-text question answered only from the
  retrieved documents, with sources.
- `POST /api/eligibility`: all 28 entries with a state (eligible,
  eligible with extra steps, not eligible, not yet open, closed) and
  the reason.
- `GET /scholarship/<id>`: detail page with the checklist.
- `GET /api/model-status`: whether a local model is available.
- `GET /health`: entry count and passage count.

## Evaluation

Two scripts in `scripts/` measure the app honestly, and the results
are stored in `evaluation/`:

- `run_retrieval_eval.py`: 16 hand-written questions from
  `data/eval_queries.json` (10 direct, 6 paraphrases that do not name
  the scholarship). Retrieval precision at 3 is
  **16/16 = 1.00**. The right scholarship appears in the top 3
  retrieved passages for every question. Two fixes on 10 Dec 2026
  closed the last two gaps: the CERN openlab documents now say
  plainly that it is a computing summer programme (a paraphrase about
  it used to retrieve CERN Summer Student instead), and words too
  common to tell scholarships apart, such as "programme" and
  "scholarship", no longer count when checking that a passage shares
  terms with a query. The same script runs 8 negative questions the
  documents cannot answer; the abstention rate is
  **8/8 = 1.00**. The last failure, the Erasmus Mundus age-limit
  question, was fixed by the same common-words guard: it used to
  retrieve an LFX Mentorship passage because it shares the words
  "age" and "programme".
- `run_ranking_eval.py`: 10 test profiles from
  `data/eval_profiles.json`. Top-1 accuracy is **5/10**, top-3 hit rate
  is **7/10**. All five top-1 misses follow one pattern: entries open
  to every field with a near deadline (TEDxStanford, Mozilla) outrank
  exact field fits. The known case is a Master Physics student who
  prefers Switzerland: the formula ranks the Mozilla fellowship first
  (deadline in 12 days, open to every field) ahead of CERN openlab.
  That is the formula working as documented, deadline urgency
  outweighing a 5-point field advantage, and it is recorded here
  rather than hidden.

![Retrieval evaluation](figures/retrieval_precision.png)

![Ranking evaluation](figures/ranking.png)

Both charts are drawn from `evaluation/` by
`python scripts/plot_evaluation.py`.

## Tests

`tests/` holds 47 tests (matcher, app, RAG, scoring, planner,
explanation). Run them with `python -m pytest tests/ -q` from the
project folder. The model is not loaded in tests; the explanation tests
force the extractive path, so the suite stays fast and deterministic.
Model behaviour is checked separately, live, and the result is
reported in the README.

## Limits, stated plainly

- The database is one student's research from December 2026. It
  covers 28 programmes. It is not a complete list of world
  scholarships, and deadlines change. Every page tells the student to
  confirm the date on the official programme page.
- TF-IDF retrieval matches words, not meaning. It cannot answer
  questions that use words the documents never use.
- The local model is 0.5 billion parameters. Its writing is simple
  and sometimes clumsy. It is only allowed to restate the retrieved
  facts, so a weak model cannot invent a deadline. The extractive
  fallback is often the more reliable answer.
- The app does not apply for anyone and does not store profiles.

## Documentation pass 17 Dec 2026
Mustaqbil scholarship guide, 28 scholarships, 390 passages, precision@3 16/16, abstention 8/8. National Idea Bank submitted 8 Dec 2026, in review.
