"""Compare retrieval methods on the same Mustaqbil evaluation set.

Conditions, all on 16 answerable queries plus 8 negative queries over
the bundled knowledge base:
  B0 keyword overlap count, no score threshold beyond one shared term
  B1 TF-IDF unigrams, top 3, no abstention guardrails
  P1 shipped retriever: TF-IDF unigrams and bigrams, score threshold
     0.08, and at least two discriminating shared terms

Writes evaluation/comparison.json and figures/comparison.png.
Run: python scripts/run_comparison.py
"""
import json
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from rag import build_passages, get_retriever  # noqa: E402

TOKEN = re.compile(r"[a-z0-9]+")


def terms(text):
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
    return {t for t in TOKEN.findall(text.lower())
            if t not in ENGLISH_STOP_WORDS}


def keyword_top3(passages, query):
    q = terms(query)
    scored = []
    for p in passages:
        overlap = len(q & terms(p["heading"] + " " + p["text"]))
        if overlap > 0:
            scored.append((overlap, p["scholarship_id"]))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [sid for _, sid in scored[:3]]


def tfidf_top3(passages, queries):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    texts = [p["heading"] + " " + p["text"] for p in passages]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 1))
    matrix = vec.fit_transform(texts)
    out = []
    for query in queries:
        scores = cosine_similarity(vec.transform([query]), matrix)[0]
        order = sorted(range(len(scores)), key=lambda i: scores[i],
                       reverse=True)[:3]
        out.append([passages[i]["scholarship_id"] for i in order
                    if scores[i] > 0])
    return out


def score(name, answerable, negative, get_top3):
    hits = sum(1 for item, got in zip(answerable, get_top3(
        [i["query"] for i in answerable]))
        if any(e in got for e in item["expected"]))
    abstained = sum(1 for got in get_top3(
        [i["query"] for i in negative]) if len(got) == 0)
    total = len(answerable) + len(negative)
    return {
        "condition": name,
        "hits": hits, "answerable": len(answerable),
        "precision_at_3": round(hits / len(answerable), 4),
        "abstained": abstained, "negative": len(negative),
        "abstention_rate": round(abstained / len(negative), 4),
        "combined_correct": hits + abstained, "combined_total": total,
        "combined_accuracy": round((hits + abstained) / total, 4),
    }


def main():
    with open(os.path.join(ROOT, "data", "eval_queries.json"),
              encoding="utf-8") as f:
        data = json.load(f)
    answerable = data["queries"]
    negative = data.get("negative_queries", [])
    passages = build_passages()
    retriever = get_retriever()
    rows = [
        score("B0 keyword overlap", answerable, negative,
              lambda qs: [keyword_top3(passages, q) for q in qs]),
        score("B1 TF-IDF unigrams, no guardrails", answerable, negative,
              lambda qs: tfidf_top3(passages, qs)),
        score("P1 shipped TF-IDF with guardrails", answerable, negative,
              lambda qs: [[p["scholarship_id"] for p in
                           retriever.retrieve(q, k=3)] for q in qs]),
    ]
    result = {"passages": len(passages),
              "answerable_queries": len(answerable),
              "negative_queries": len(negative), "conditions": rows}
    out = os.path.join(ROOT, "evaluation", "comparison.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    labels = [r["condition"].split(" ", 1)[0] for r in rows]
    x = range(len(rows))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar([i - 0.2 for i in x], [r["precision_at_3"] for r in rows],
           width=0.4, label="Precision at 3 (16 queries)")
    ax.bar([i + 0.2 for i in x], [r["abstention_rate"] for r in rows],
           width=0.4, label="Abstention rate (8 queries)")
    ax.set_xticks(list(x)); ax.set_xticklabels(labels)
    ax.set_ylim(0, 1.05); ax.set_ylabel("Rate")
    ax.set_title("Mustaqbil retrieval comparison, 24 queries, "
                 f"{len(passages)} passages")
    ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures", "comparison.png"), dpi=150)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
