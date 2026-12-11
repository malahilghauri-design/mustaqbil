# Mustaqbil: an AI scholarship guide for Pakistani students

## The problem

Every year, thousands of Pakistani students miss fully funded
scholarships, not because they are not good enough, but because they
never hear about them in time. The information is scattered across
dozens of programme pages, each with its own deadline, its own
eligibility rules and its own documents. A student in Bahawalpur with
a CGPA of 3.81 has no simple way to ask: which of these can I actually
apply for, what do I need, and what should I do first? I know this
because I am that student. I spent weeks researching scholarships for
myself, and I built Mustaqbil so the next student does not have to
start from zero.

## The solution

Mustaqbil is a web app that turns my own verified scholarship research
into a guide any Pakistani student can use. The student answers four
questions: degree level, field, CGPA and preferred countries. Then the
app runs a six step flow:

1. **Matching.** Every scholarship is checked against its published
   rules. One failed rule removes it, and the reason is shown.
2. **Ranking.** Each fit gets a score out of 100 from a documented
   formula: eligibility 40, field match 25, deadline urgency 25,
   country preference 10. The breakdown is shown next to every score.
3. **Retrieval.** The app searches my real fellowship documents for
   passages about the best matches and shows the source file for each
   passage.
4. **Explanation.** A small local language model writes a personalised
   plan from the retrieved passages. If the model cannot run, the app
   shows an extractive summary instead and labels it clearly.
5. **Plan.** A dated 4-week application plan is built from the real
   deadlines, with tasks like "request your official transcript" and
   "submit 2 days before the deadline".
6. **Checklists.** Every scholarship has a document checklist taken
   from its real requirements.

The app also has a deadline tracker for all 28 scholarships, an
eligibility checker that explains why each scholarship fits or not,
and a question box where a student can ask about any deadline,
eligibility rule, funding amount or document. Every answer shows its
sources, and when no passage answers the question, the app says so
instead of guessing.

## Who it helps

Pakistani undergraduate and graduate students who want to study or
research abroad on a full scholarship. The database covers 28
scholarships and fellowships, including ETH Zurich Summer Research
Fellowship, CERN Summer Student Programme, KRAFTON AI Fellowship,
KAUST VSRP, RIKEN CBS, Wells Mountain, HEC USEP and the Mozilla
Fellowship. Every entry was verified from the programme pages in
December 2026.

## How the AI works

The knowledge base is a JSON database of 28 scholarships, built only
from my own fellowship research files, plus the HEC USEP facts. No
scholarship, deadline or eligibility rule was invented. Every entry
now carries a verified official link: the last two gaps (DAAD RISE
and Stipendium Hungaricum) were closed on 10 Dec 2026 with links
checked on the official DAAD and Stipendium Hungaricum pages.

Retrieval is a real RAG pipeline. The 29 knowledge-base documents are
split into 390 passages. A TF-IDF index ranks them by cosine similarity for
each query. Two guards keep answers honest: a passage must score at
least 0.08 and share at least two meaningful words with the query, and
CGPA and GPA are treated as the same word. Measured on 16 hand-written
test questions, the right scholarship appears in the top 3 retrieved
passages for all 16, a precision of 1.00. On 8 negative questions the
documents cannot answer, the app correctly says it does not know for all 8.
Ranking was measured on 10 test profiles: top-1 accuracy 5/10, top-3
hit rate 7/10. The top-1 misses follow one pattern: entries open to
every field with a near deadline, such as TEDxStanford and Mozilla,
outrank exact field fits, which is the formula working as documented
and is recorded in the README rather than hidden.

Reasoning is done by Qwen2.5-0.5B-Instruct, a small open model that
runs locally on CPU with no API key. It only ever restates the
retrieved passages, so a weak model cannot invent a deadline. If no
model can load, the app falls back to an extractive summary and says
so next to the answer.

## What I learned

I learned that a useful AI app is mostly careful data work. The model
is the smallest part. The real work was building a database where every
fact can be traced to a source, writing a scoring formula I could
explain in one table, and measuring the retrieval honestly instead of
assuming it worked. I also learned that a small local model is enough
when the retrieval is good, because the model only has to restate facts
that are already in front of it.

## AI tools used

- Qwen2.5-0.5B-Instruct (local, open weights) for personalised
  explanations, via Hugging Face transformers and PyTorch on CPU.
- TF-IDF retrieval with scikit-learn.
- Flask for the web app, pytest for the tests.
- The scholarship facts themselves come from my own research, not
  from an AI. No answer is generated without retrieved evidence.

## Try it

Clone the repo, create a virtual environment, install the requirements
and run `python src/app.py`. Full setup steps are in the README. The
app needs no API key and no account.
