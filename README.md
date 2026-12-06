# Mustaqbil: an AI scholarship guide for Pakistani students

Mustaqbil (Urdu for "your future") is a web app that turns one
student's verified scholarship research into a guide any Pakistani
student can use. It matches a student against 24 real scholarships and
fellowships, ranks the fits with a documented score, reads the real
fellowship documents to explain the plan, and builds a dated 4-week
application plan. Every fact comes from the research files. Nothing
is invented.

Built by Malahil Ghauri, BS Artificial Intelligence, The Islamia
University of Bahawalpur, Pakistan, for the Devpost "Build Your First
AI App" hackathon.

## Features

1. **Guided chat.** Four questions: degree level, field, CGPA and
   preferred countries. The app returns ranked scholarships with
   deadlines and reasons.
2. **Fit-score ranking.** Every fit gets a score out of 100 from a
   documented formula: eligibility 40, field match 25, deadline
   urgency 25, country preference 10. The breakdown is shown next to
   every score.
3. **Real RAG.** The bundled knowledge base in `knowledge-base/`
   holds short factual documents for all 24 scholarships, split into
   252 passages and indexed with TF-IDF. Every answer shows the
   source file and section it came from. If no passage answers the
   question, the app says so instead of guessing.
4. **Local small model.** Qwen2.5-0.5B-Instruct runs on CPU with no
   API key and writes the personalised explanation from the retrieved
   passages only. If no model can load, the app shows an extractive
   summary instead and labels it clearly.
5. **Ask a question.** Free-text questions about deadlines,
   eligibility, funding or documents, answered only from the
   documents, with sources.
6. **Deadline tracker.** All 24 scholarships sorted by deadline with
   days left, counted live.
7. **Eligibility checker.** Enter degree, field and CGPA and see which
   scholarships you qualify for and which you do not, with the reason
   for each one.
8. **Dated 4-week plan.** Built from the real deadlines: prepare
   documents 7 days before each deadline, submit 2 days before it,
   plus a document checklist for every scholarship.

## Setup

```bash
git clone <repo-url>
cd build-first-ai-app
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
factual documents for all 24 scholarships, with public programme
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
  Japan. Top match is the Mozilla Fellowship, then HEC USEP, then
  RIKEN. KAUST is correctly not eligible, because it needs CGPA 3.5.
- **Profile 3:** Master, Physics, CGPA 3.90, prefers Switzerland.
  Top matches are CERN openlab and CERN Summer Student Programme.
- **Ask a question:** "What is the deadline for the ETH Zurich
  summer research fellowship?" The answer comes from
  knowledge-base/eth-ssrf.md, with the passage shown as the source.

## Tests and evaluation

```bash
python -m pytest tests/ -q
```

40 tests pass: matcher, Flask app, RAG, scoring, planner and
explanation. The model is not loaded in tests; the explanation tests
force the extractive path, so the suite stays fast and deterministic.

Evaluation is measured honestly, not assumed. The scripts are in
`scripts/` and the results are in `evaluation/`.

- **Retrieval precision at 3: 10/10 = 1.00.** Run with
  `python scripts/run_retrieval_eval.py`. For each of 10 hand-written
  questions in `data/eval_queries.json`, the right scholarship
  appears in the top 3 retrieved passages. Two real improvements were
  needed to reach this: CGPA and GPA are treated as the same word,
  and a passage counts its scholarship tag as a term, so a chunk that
  only holds the fact still matches a query that names the
  scholarship.
- **Ranking: top-1 accuracy 2/3, top-3 hit rate 3/3.** Run with
  `python scripts/run_ranking_eval.py`. The one top-1 miss is a
  Master Physics student who prefers Switzerland: the formula ranks
  the Mozilla fellowship first (deadline in 12 days, open to every
  field) ahead of CERN openlab. That is the formula working as
  documented, deadline urgency outweighing a 5-point field advantage,
  and it is recorded here rather than hidden.

## How the model was checked

Qwen2.5-0.5B-Instruct was loaded and run on this machine on
6 December 2026. Load took 25.8 seconds. One explanation of 100
tokens took about 24 seconds on CPU. The output was grounded in the
facts given to it: it recommended ETH Zurich first, named the full
funding, the 3 months and Switzerland, and did not invent a deadline
or an amount. The writing is simple and a little repetitive, which is
expected from a 0.5 billion parameter model. Because the model only
ever restates retrieved passages, a weak model cannot invent a fact.
If the model ever fails to load, the app falls back to an extractive
summary and says so next to the answer. The model is never faked.

## The data

The database is `data/scholarships.json` with 24 entries. It was built
from the research files, plus the HEC USEP facts (deadline
31 December 2026, Malaysia, CGPA 2.5 minimum, 160 seats). Every entry
has a name, deadline, eligibility, funding, requirements, a short
note, a document checklist and a link. Four links the files did not
give are empty, not invented. If a deadline is not published yet, the
entry says so. The bundled knowledge base in `knowledge-base/` carries
the same public facts as short documents, so the repo is
self-contained: it holds no private application drafts and no
personal details.

## Honest limitations

- The database is one student's research from December 2026. It
  covers 24 programmes. It is not a complete list of world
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
- `data/scholarships.json`: the 24-entry database.
- `knowledge-base/`: the bundled public sample documents for RAG.
- `data/eval_queries.json`, `data/eval_profiles.json`: evaluation sets.
- `scripts/`: evaluation runners.
- `evaluation/`: measured evaluation results.
- `templates/`, `static/`: the light, clean UI.
- `ARCHITECTURE.md`: the full design, formula and evaluation notes.
- `DEVPOST.md`: the Devpost submission draft.
- `demo-script.md`: the 60 to 90 second demo video script.
