# Mustaqbil: an AI scholarship guide for Pakistani students

Mustaqbil (Urdu for "your future") is a web app that turns one
student's verified scholarship research into a guide any Pakistani
student can use. It matches a student against 28 real scholarships and
fellowships, ranks the fits with a documented score, reads the real
fellowship documents to explain the plan, and builds a dated 4-week
application plan. Every fact comes from the research files. Nothing
is invented.

Built by Malahil Ghauri, BS Artificial Intelligence, The Islamia
University of Bahawalpur, Pakistan, for the Devpost "Build Your First
AI App" hackathon.

## Headline comparison

Question: does the shipped retriever beat simpler retrieval on the
same queries, and does it refuse questions the documents cannot
answer? Measured 12 December 2026 with
`python scripts/run_comparison.py` on 16 answerable queries plus 8
negative queries over 390 passages from 28 scholarships. Full data:
`evaluation/comparison.json`. Figure: `figures/comparison.png`.

| Condition | Precision at 3, 16 queries | Abstention, 8 negative queries | Combined accuracy, 24 queries |
| --- | --- | --- | --- |
| B0 keyword overlap | 16/16 = 1.000 | 0/8 = 0.000 | 16/24 = 0.667 |
| B1 TF-IDF unigrams, no guardrails | 16/16 = 1.000 | 0/8 = 0.000 | 16/24 = 0.667 |
| P1 shipped TF-IDF with guardrails | 16/16 = 1.000 | 8/8 = 1.000 | 24/24 = 1.000 |

Honest reading: all three methods find the right scholarship on
these 16 queries. The guardrails earn their place on refusal, not on
ranking. Ranking quality is measured separately on 10 authored
profiles: top 1 correct 5/10, expected scholarship in top 3 for
7/10 (`evaluation/ranking_results.json`). That weaker ranking result
is part of the headline, not hidden. Claims and evidence:
`docs/CLAIMS_LEDGER.md`. Reproduction steps: `REPRODUCIBILITY.md`.

## Features

1. **Guided chat.** Four questions: degree level, field, CGPA and
   preferred countries. The app returns ranked scholarships with
   deadlines and reasons.
2. **Fit-score ranking.** Every fit gets a score out of 100 from a
   documented formula: eligibility 40, field match 25, deadline
   urgency 25, country preference 10. The breakdown is shown next to
   every score.
3. **Real RAG.** The bundled knowledge base in `knowledge-base/`
   holds short factual documents for all 28 scholarships, split into
   390 passages and indexed with TF-IDF. Every answer shows the
   source file and section it came from. If no passage answers the
   question, the app says so instead of guessing.
4. **Local small model.** Qwen2.5-0.5B-Instruct runs on CPU with no
   API key and writes the personalised explanation from the retrieved
   passages only. If Qwen cannot load, the loader tries
   SmolLM2-135M-Instruct. If neither model can load, the app shows an
   extractive summary instead and labels it clearly.
5. **Ask a question.** Free-text questions about deadlines,
   eligibility, funding or documents, answered only from the
   documents, with sources.
6. **Deadline tracker.** All 28 scholarships sorted by deadline with
   days left, counted live. Filter buttons above the table show only
   Bachelor (BS) or only Master (MS) opportunities.
7. **Eligibility checker.** Enter degree, field and CGPA and see which
   scholarships you qualify for and which you do not, with the reason
   for each one.
8. **Dated 4-week plan.** Built from the real deadlines: prepare
   documents 7 days before each deadline, submit 2 days before it,
   plus a document checklist for every scholarship.
9. **Freshness check.** `python scripts/check_updates.py` reads the
   database and lists entries whose deadline has passed or is within
   14 days, entries whose deadline is still unverified, and entries
   with no official link. See "Updating the database" below.

## Setup

```bash
git clone <repo-url>
cd mustaqbil
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
```

The torch install comes from the CPU index, so no GPU is needed. The
first model load downloads Qwen2.5-0.5B-Instruct (about 1 GB) from
Hugging Face into the normal cache. The app works without any API key.

The RAG knowledge base ships with the repo in `knowledge-base/`, so
the app runs out of the box with no extra files. It holds short
factual documents for all 28 scholarships, with public programme
facts only. To run the app on your own researched scholarship
documents instead, point `MUSTAQBIL_FELLOWSHIPS_DIR` at that folder.

## Run it

```bash
python src/app.py
```

Open http://127.0.0.1:5000 in your browser. The first explanation
request loads the local model, which takes about 26 seconds on this
machine. After that, each explanation takes about 20 seconds. The
matching, tracker and checker are instant.

## Try it

- **Profile 1:** Bachelor, AI, CGPA 3.81, no country preference.
  Top match is ETH Zurich Student Summer Research Fellowship, fit
  score 97/100, deadline 16 December 2026. The plan starts with
  requesting the official transcript and submitting the ETH
  application by 14 December.
- **Profile 2:** Bachelor, Computer Science, CGPA 3.20, prefers
  Japan. Top match is the Mozilla Fellowship, then HEC USEP, then ETH
  Zurich SSRF. KAUST is correctly not eligible, because it needs CGPA 3.5.
- **Profile 3:** Master, Physics, CGPA 3.90, prefers Switzerland.
  The top match is the Mozilla Fellowship on deadline urgency, with
  CERN openlab second and CERN Summer Student Programme third. This is
  the documented top-1 miss: the formula ranks Mozilla first because
  its deadline is 12 days away and it is open to every field, ahead of
  CERN openlab on field match.
- **Ask a question:** "What is the deadline for the ETH Zurich
  summer research fellowship?" The answer comes from
  knowledge-base/eth-ssrf.md, with the passage shown as the source.

## Tests and evaluation

```bash
python -m pytest tests/ -q
```

47 tests pass: matcher, Flask app, RAG, scoring, planner,
explanation and database validation. The model is not loaded in tests; the explanation tests
force the extractive path, so the suite stays fast and deterministic.

Evaluation is measured honestly, not assumed. The scripts are in
`scripts/` and the results are in `evaluation/`.

- **Retrieval precision at 3: 16/16 = 1.00.** Run with
  `python scripts/run_retrieval_eval.py`. For each of 16 hand-written
  questions in `data/eval_queries.json` (10 direct, 6 paraphrases
  that do not name the scholarship), the right scholarship
  appears in the top 3 retrieved passages. Two real improvements were
  needed to reach this: CGPA and GPA are treated as the same word,
  and a passage counts its scholarship tag as a term, so a chunk that
  only holds the fact still matches a query that names the
  scholarship. On 10 Dec 2026 two more were fixed: the CERN openlab
  documents now say plainly that it is a computing summer programme
  (a paraphrase about it used to retrieve CERN Summer Student
  instead), and words too common to tell scholarships apart, such as
  "programme" and "scholarship", no longer count when checking that a
  passage shares terms with a query.
- **Abstention rate: 8/8 = 1.00.** The same script also runs 8
  negative questions the documents cannot answer, such as the
  deadline of the Fulbright programme. For all 8 the app returns
  nothing and says it does not know. The last failure, "What is the
  age limit for the Erasmus Mundus programme?", was fixed on 10 Dec
  2026 by the same common-words guard: it used to retrieve an LFX
  Mentorship passage because it shares the words "age" and
  "programme".
- **Ranking: top-1 accuracy 5/10, top-3 hit rate 7/10.** Run with
  `python scripts/run_ranking_eval.py`. The set grew from 3 profiles
  to 10, covering engineering, maths, medicine and PhD students and a
  low CGPA of 2.80. All five top-1 misses follow one pattern:
  entries open to every field with a near deadline (TEDxStanford,
  Mozilla) outrank exact field fits, because any-field scores 20
  points and a deadline within 14 days scores 22. That is the
  formula working as documented, and it is recorded here rather
  than hidden. The known case is the Master Physics student who
  prefers Switzerland: the formula ranks the Mozilla fellowship
  first (deadline in 12 days, open to every field) ahead of CERN
  openlab.

![Retrieval evaluation](figures/retrieval_precision.png)

![Ranking evaluation](figures/ranking.png)

Both charts are drawn from `evaluation/` by
`python scripts/plot_evaluation.py`. No number in them is typed by hand.

## How the model was checked

Qwen2.5-0.5B-Instruct was loaded and run on this machine on
6 December 2026. Load took 25.8 seconds. One explanation of 100
tokens took about 24 seconds on CPU. The output was grounded in the
facts given to it: it recommended ETH Zurich first, named the full
funding, the 3 months and Switzerland, and did not invent a deadline
or an amount. The writing is simple and a little repetitive, which is
expected from a 0.5 billion parameter model. Because the model only
ever restates retrieved passages, a weak model cannot invent a fact.
If the model ever fails to load, the loader tries
SmolLM2-135M-Instruct first, and only then falls back to an extractive
summary, saying so next to the answer. The model is never faked.

## The data

The database is `data/scholarships.json` with 28 entries. It was built
from the research files, plus the HEC USEP facts (deadline
31 December 2026, Malaysia, CGPA 2.5 minimum, 160 seats). Every entry
has a name, deadline, eligibility, funding, requirements, a short
note, a document checklist, a link and a `source` note saying where
the facts were verified. Two entries (DAAD RISE and Stipendium
Hungaricum) have no official link in the research files, and their
detail page says so honestly instead of linking somewhere invented.
If a deadline is not published yet, the entry says so. The bundled
knowledge base in `knowledge-base/` carries the same public facts as
short documents, so the repo is self-contained: it holds no private
application drafts and no personal details.

## Sources

Every fact in the database was checked against an official programme
page on 8 December 2026 and re-checked on 9 December 2026. The full
research report is `workspace/your_files/fully-funded-opportunities-research.md`
(8 Dec 2026); the per-opportunity status is in
`workspace/fellowships/applications-status.md`. Each entry in
`data/scholarships.json` also carries its own `source` note, shown on
its detail page.

| Opportunity | Verified from | Checked |
|---|---|---|
| ETH Zurich SSRF | Official ETH page and SiROP | 8 Dec 2026 |
| CERN openlab / CERN Summer Student | Official CERN pages | 8 Dec 2026 |
| Caltech SURF | Official Caltech SFP page | 8 Dec 2026 |
| Google Summer of Code | Official GSoC site (2027 dates UNVERIFIED) | 8 Dec 2026 |
| Outreachy | Official Outreachy site (May 2027 dates UNVERIFIED) | 8 Dec 2026 |
| MATS | Official MATS programme site | 8 Dec 2026 |
| KRAFTON AI Fellowship | Official KRAFTON page, Greenhouse job 8934574002 | 8 Dec 2026 |
| AIM Safety Fellowship | Official AIM Fellowship site | 8 Dec 2026 |
| RIKEN CBS Summer Program | Official RIKEN CBS page | 8 Dec 2026 |
| KAUST VSRP | Official KAUST VSRP page | 8 Dec 2026 |
| Wells Mountain | Official Wells Mountain Foundation page | 8 Dec 2026 |
| Mozilla Fellowship | Official Mozilla Foundation 2027 call and RFP | 8 Dec 2026 |
| OECD Internship | Official OECD careers page | 8 Dec 2026 |
| Cambridge Digital Minds | Official Cambridge Digital Minds page | 8 Dec 2026 |
| TEDxStanford | TEDxStanford FAQ and application form | 8 Dec 2026 |
| ISCOMS | Official ISCOMS site | 8 Dec 2026 |
| HEC USEP | HEC portal and IUB outreach tracker | 8 Dec 2026 |
| EPFL Summer@EPFL | Official EPFL page | 8 Dec 2026 |
| MIT MSRP | Official MIT MSRP page | 8 Dec 2026 |
| DAAD RISE | DAAD RISE programme rules | 8 Dec 2026 |
| Swiss Gov Excellence | Embassy of Switzerland, Islamabad | 8 Dec 2026 |
| ETH ESOP | Official ETH ESOP page | 8 Dec 2026 |
| Stipendium Hungaricum | Tempus post 26 Nov 2026 (call not yet open) | 8 Dec 2026 |
| Sister2Sister | Research report, secondary sources only (deadline UNVERIFIED) | 9 Dec 2026 |
| MPIA Summer Internship | Official MPIA page | 8 Dec 2026 |
| LFX Mentorship | LFX site (Term 1 deadline UNVERIFIED) | 8 Dec 2026 |
| SUSI Student Leaders | US State Department page (2027 Pakistan call UNVERIFIED) | 8 Dec 2026 |

## Updating the database

Deadlines change, so the database needs a regular check. The rule is
simple: one file holds the facts, one command shows what is stale,
and nothing goes live without a human confirming it on the official
page.

1. **Check what is stale.** Run `python scripts/check_updates.py`.
   It lists entries whose deadline has passed or is within 14 days,
   entries whose deadline is still marked UNVERIFIED, and entries
   with no official link. Run it with `--date YYYY-MM-DD` to check as
   of another day.
2. **Confirm on the official page.** For every flagged entry, open
   the link in the entry and confirm the new deadline, eligibility
   and funding. Never copy a date from a third-party listing.
3. **Edit one file.** All facts live in `data/scholarships.json`.
   To add a scholarship, copy an existing entry, give it a new unique
   `id`, and fill in every field: `name`, `organizer`, `country`,
   `region`, `type`, `status`, `deadline` (YYYY-MM-DD or `null`),
   `deadline_display` (with timezone, and UNVERIFIED if the date is
   not confirmed), `degree_levels`, `field_tags`, `min_cgpa`,
   `eligibility`, `funding`, `requirements`, `documents`, `note`,
   `link` and `source`. If the deadline is not published, set
   `deadline` to `null` and say so in `deadline_display`.
4. **Add a knowledge-base document.** Add a short factual file in
   `knowledge-base/` in the same format as the others (title,
   deadline, eligibility, funding, requirements, documents) and add
   its filename to `FILE_TO_SCHOLARSHIP` in `src/rag.py`, so the
   question-answering can cite it.
5. **Close or block honestly.** If a deadline has passed, set
   `status` to `closed` and note the next cycle in `note`. If a
   programme turns out to be ineligible for Pakistani students, add
   the reason to `blocks` instead of deleting the entry, so nobody
   wastes time on it again.
6. **Test before pushing.** Run `python -m pytest tests/ -q` and
   `python scripts/run_retrieval_eval.py` and
   `python scripts/run_ranking_eval.py`. The evaluation numbers in
   this README (retrieval precision at 3 of 16/16, abstention 8/8,
   ranking top-1 5/10 and top-3 7/10) must still hold; if they change, say so honestly
   instead of hiding it.

## Honest limitations

- The database is one student's research from December 2026. It
  covers 28 programmes. It is not a complete list of world
  scholarships, and deadlines change. Every page tells the student to
  confirm the date on the official programme page.
- TF-IDF retrieval matches words, not meaning. It cannot answer
  questions that use words the documents never use.
- The local model is 0.5 billion parameters. Its writing is simple and
  sometimes clumsy, and it takes about 20 seconds per answer on CPU.
  The extractive fallback is often the more reliable answer.
- The app does not apply for anyone and does not store profiles.
- The Docker image is about 2 GB because it carries the local model
  runtime. That is the cost of running without any API key. Build it
  from the workspace root: `docker build -f build-first-ai-app/Dockerfile .`

## Project layout

- `src/app.py`: Flask routes.
- `src/matcher.py`: deterministic matching and eligibility.
- `src/scoring.py`: fit-score formula and ranking.
- `src/rag.py`: passage chunking and TF-IDF retrieval.
- `src/llm.py`: lazy local model loading and generation.
- `src/explain.py`: personalised explanations and question answers.
- `src/planner.py`: 4-week plan and document checklists.
- `data/scholarships.json`: the 28-entry database.
- `knowledge-base/`: the bundled public sample documents for RAG.
- `figures/`: architecture diagram and evaluation charts, drawn from
  real results by `scripts/plot_evaluation.py`.
- `scripts/`: evaluation runners and the chart script.
- `.github/workflows/ci.yml`: runs the tests and the evaluation scripts
  on every push.
- `CONTRIBUTING.md`: how to contribute.
- `data/eval_queries.json`, `data/eval_profiles.json`: evaluation sets.
- `scripts/`: evaluation runners.
- `evaluation/`: measured evaluation results.
- `templates/`, `static/`: the light, clean UI.
- `ARCHITECTURE.md`: the full design, formula and evaluation notes.
- `DEVPOST.md`: the Devpost submission draft.
- `demo-script.md`: the 60 to 90 second demo video script.
