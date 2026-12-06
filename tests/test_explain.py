"""Tests for Mustaqbil explanations. The model path is not exercised
here; these tests check the extractive fallback and the no-evidence
rule, which must hold whether or not a model is available."""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import explain
import llm
from matcher import match_profile
from scoring import rank_matches

TODAY = date(2026, 12, 6)
PROFILE = {"degree": "bachelor", "field": "ai", "cgpa": 3.81, "countries": []}


def test_extractive_explanation_cites_sources(monkeypatch):
    monkeypatch.setattr(llm, "generate",
                        lambda prompt, max_new_tokens=140: (_ for _ in ()).throw(RuntimeError("no model")))
    ranked = rank_matches(match_profile(PROFILE, TODAY), PROFILE, TODAY)
    result = explain.build_explanation(PROFILE, ranked)
    assert result["method"] == "extractive"
    assert result["model"] is None
    assert result["text"]
    assert result["sources"], "an explanation must always carry its sources"
    assert "ETH Zurich" in result["text"] or "eth" in result["text"].lower()


def test_ask_unrelated_question_finds_no_evidence():
    result = explain.answer_question("how to bake sourdough bread at home")
    assert result["method"] == "none"
    assert result["sources"] == []
    assert "could not find" in result["text"]


def test_ask_eth_deadline_extractively(monkeypatch):
    monkeypatch.setattr(llm, "generate",
                        lambda prompt, max_new_tokens=140: (_ for _ in ()).throw(RuntimeError("no model")))
    result = explain.answer_question("What is the deadline for the ETH Zurich summer research fellowship?")
    assert result["method"] == "extractive"
    assert result["sources"]
    assert any(s["scholarship_id"] == "eth-ssrf" for s in result["sources"])
