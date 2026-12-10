"""Run the retrieval evaluation for Mustaqbil.

For each hand-written test query, retrieve the top 3 passages and check
whether the expected scholarship appears among them. Negative queries
are questions the documents cannot answer: for those, success means
the retriever returns nothing, so the app says it does not know
instead of guessing. Writes evaluation/retrieval_results.json and
prints the precision and the abstention rate.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from rag import get_retriever


def main():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    with open(os.path.join(base, "data", "eval_queries.json"), encoding="utf-8") as f:
        data = json.load(f)
    queries = data["queries"]
    negative = data.get("negative_queries", [])
    retriever = get_retriever()
    print("Passages in index: %d" % len(retriever))
    results = []
    hits = 0
    for item in queries:
        found = retriever.retrieve(item["query"], k=3)
        got = [p["scholarship_id"] for p in found]
        hit = any(e in got for e in item["expected"])
        hits += 1 if hit else 0
        results.append({
            "query": item["query"],
            "expected": item["expected"],
            "retrieved": got,
            "scores": [p["score"] for p in found],
            "sources": [p["file"] for p in found],
            "hit": hit,
        })
        print(("HIT  " if hit else "MISS") + " | " + item["query"][:70]
              + " | got " + str(got))
    precision = hits / len(queries) if queries else 0.0
    print("Precision at 3: %d/%d = %.2f" % (hits, len(queries), precision))
    neg_results = []
    abstained = 0
    for item in negative:
        found = retriever.retrieve(item["query"], k=3)
        got = [p["scholarship_id"] for p in found]
        ok = len(found) == 0
        abstained += 1 if ok else 0
        neg_results.append({
            "query": item["query"],
            "expected": "abstain",
            "retrieved": got,
            "scores": [p["score"] for p in found],
            "sources": [p["file"] for p in found],
            "abstained": ok,
        })
        print(("ABSTAIN OK " if ok else "ANSWERED  ")
              + " | " + item["query"][:70] + " | got " + str(got))
    abstention = abstained / len(negative) if negative else 0.0
    print("Abstention rate: %d/%d = %.2f"
          % (abstained, len(negative), abstention))
    out = {"metric": "precision@3", "hits": hits, "total": len(queries),
           "precision": round(precision, 2),
           "negative_total": len(negative),
           "negative_abstained": abstained,
           "abstention_rate": round(abstention, 2),
           "results": results, "negative_results": neg_results}
    os.makedirs(os.path.join(base, "evaluation"), exist_ok=True)
    with open(os.path.join(base, "evaluation", "retrieval_results.json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    return precision


if __name__ == "__main__":
    main()
