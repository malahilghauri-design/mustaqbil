"""Draw the evaluation charts from the measured results in evaluation/.

Reads evaluation/retrieval_results.json and evaluation/ranking_results.json
and writes figures/retrieval_precision.png and figures/ranking.png.
No numbers are typed in by hand: every bar comes from the stored files.

Usage:
  python scripts/plot_evaluation.py
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "src"))
from rag import MIN_SCORE

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def plot_retrieval(path_in, path_out):
    with open(path_in, encoding="utf-8") as f:
        data = json.load(f)
    labels = [r["expected"][0] for r in data["results"]]
    top1 = [r["scores"][0] for r in data["results"]]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(labels, top1, color="#2f6690")
    ax.axhline(MIN_SCORE, color="#1b7f7a", linestyle="--", linewidth=1,
               label=f"minimum score guard ({MIN_SCORE})")
    ax.set_ylabel("Top-1 cosine score")
    ax.set_title("Retrieval: top-1 score per test question "
                 f"(precision@3 {data['hits']}/{data['total']} = "
                 f"{data['precision']:.2f})")
    ax.set_ylim(0, 0.8)
    ax.legend()
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    fig.savefig(path_out, dpi=200)
    plt.close(fig)
    print("saved", path_out)


def _short_label(name):
    """Short chart label from a profile name in eval_profiles.json."""
    parts = [p for p in name.split(", ")
             if p != "Malahil" and not p.startswith("CGPA")]
    return ", ".join(parts[:2])


def plot_ranking(path_in, path_out):
    with open(path_in, encoding="utf-8") as f:
        data = json.load(f)
    labels = [_short_label(r["name"]) for r in data["results"]]
    top1 = [1 if r["top_1_correct"] else 0 for r in data["results"]]
    top3 = [1 if r["top_3_hit"] else 0 for r in data["results"]]
    x = range(len(labels))
    width = 0.35
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar([p - width / 2 for p in x], top1, width,
           label="Top-1 correct", color="#2f6690")
    ax.bar([p + width / 2 for p in x], top3, width,
           label="Top-3 hit", color="#1b7f7a")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=30, ha="right")
    ax.set_ylabel("Hit (1) or miss (0)")
    ax.set_ylim(0, 1.2)
    ax.set_yticks([0, 1])
    ax.set_title("Ranking: top-1 accuracy "
                 f"{data['top_1_correct']}/{data['total']}, top-3 hit rate "
                 f"{data['top_3_hits']}/{data['total']}")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path_out, dpi=200)
    plt.close(fig)
    print("saved", path_out)


if __name__ == "__main__":
    figures = os.path.join(BASE, "figures")
    os.makedirs(figures, exist_ok=True)
    plot_retrieval(os.path.join(BASE, "evaluation", "retrieval_results.json"),
                   os.path.join(figures, "retrieval_precision.png"))
    plot_ranking(os.path.join(BASE, "evaluation", "ranking_results.json"),
                 os.path.join(figures, "ranking.png"))
