"""Run the ranking evaluation for Mustaqbil.

For each of the 3 test profiles, run the full match and rank flow and
check whether the expected top scholarship is ranked first, and whether
it appears in the top 3. Writes evaluation/ranking_results.json.
"""

import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from matcher import match_profile
from scoring import rank_matches

TODAY = date(2026, 12, 6)


def main():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    with open(os.path.join(base, "data", "eval_profiles.json"), encoding="utf-8") as f:
        profiles = json.load(f)["profiles"]
    results = []
    top1 = 0
    top3 = 0
    for item in profiles:
        ranked = rank_matches(match_profile(item["profile"], TODAY),
                              item["profile"], TODAY)
        order = [r["entry"]["id"] for r in ranked]
        got_top1 = order[0] if order else None
        hit1 = got_top1 == item["expected_top_1"]
        hit3 = item["expected_top_1"] in order[:3]
        top1 += 1 if hit1 else 0
        top3 += 1 if hit3 else 0
        results.append({
            "name": item["name"],
            "expected_top_1": item["expected_top_1"],
            "expected_top_3": item["expected_top_3"],
            "ranked_top_5": order[:5],
            "fit_scores": [r["fit_score"] for r in ranked[:5]],
            "top_1_correct": hit1,
            "top_3_hit": hit3,
        })
        print(("TOP1 OK " if hit1 else "TOP1 MISS") + " | " + item["name"][:50]
              + " | ranked: " + str(order[:3]))
    print("Top-1 accuracy: %d/%d" % (top1, len(profiles)))
    print("Top-3 hit rate: %d/%d" % (top3, len(profiles)))
    out = {"top_1_correct": top1, "top_3_hits": top3, "total": len(profiles),
           "top_1_accuracy": round(top1 / len(profiles), 2) if profiles else 0,
           "top_3_hit_rate": round(top3 / len(profiles), 2) if profiles else 0,
           "results": results}
    os.makedirs(os.path.join(base, "evaluation"), exist_ok=True)
    with open(os.path.join(base, "evaluation", "ranking_results.json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    return out


if __name__ == "__main__":
    main()
