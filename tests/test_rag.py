"""Tests for the Mustaqbil RAG pipeline."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from rag import Retriever, build_passages


def test_passages_built_from_real_files():
    passages = build_passages()
    assert len(passages) >= 100, "expected at least 100 passages from the knowledge-base files"
    files = {p["file"] for p in passages}
    assert "eth-ssrf.md" in files
    assert "scholarships-overview.md" in files


def test_passages_carry_scholarship_tags():
    passages = build_passages()
    tagged = [p for p in passages if p["scholarship_id"]]
    assert len(tagged) >= 50
    eth = [p for p in passages if p["scholarship_id"] == "eth-ssrf"]
    assert eth, "ETH passages must exist"
    assert all("eth-ssrf.md" in p["file"] or "scholarships-overview.md" in p["file"] for p in eth)


def test_retrieve_eth_deadline():
    retriever = Retriever()
    found = retriever.retrieve("ETH Zurich summer research fellowship deadline", k=3)
    assert found
    assert any(p["scholarship_id"] == "eth-ssrf" for p in found)


def test_retrieve_kaust_english_score():
    retriever = Retriever()
    found = retriever.retrieve("KAUST English test score IELTS Duolingo", k=3)
    assert found
    assert any(p["scholarship_id"] == "kaust" for p in found)


def test_retrieve_returns_nothing_for_unrelated_query():
    retriever = Retriever()
    found = retriever.retrieve("how to bake sourdough bread at home", k=3)
    assert found == [], "unrelated queries must return no evidence, not a guess"


def test_retrieve_scores_descend():
    retriever = Retriever()
    found = retriever.retrieve("CERN summer student programme reference letter", k=5)
    scores = [p["score"] for p in found]
    assert scores == sorted(scores, reverse=True)
