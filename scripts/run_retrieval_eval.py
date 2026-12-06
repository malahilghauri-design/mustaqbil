"""Run the retrieval evaluation for Mustaqbil.

For each of the 10 hand-written test queries, retrieve the top 3
passages and check whether the expected scholarship appears among them.
Writes evaluation/retrieval_results.json and prints the precision.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from rag import get_retriever


def main():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    with open(os.path.join(base, "data", "eval_queries.json"), encoding="utf-8") as f:
        queries = json.load(f)["queries"]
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
    out = {"metric": "precision@3", "hits": hits, "total": len(queries),
           "precision": round(precision, 2), "results": results}
    os.makedirs(os.path.join(base, "evaluation"), exist_ok=True)
    with open(os.path.join(base, "evaluation", "retrieval_results.json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    return precision


if __name__ == "__main__":
    main()
