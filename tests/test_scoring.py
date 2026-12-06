"""Tests for the Mustaqbil fit-score ranking."""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from matcher import load_entries, match_profile
from scoring import fit_score, rank_matches

TODAY = date(2026, 12, 6)
BY_ID = {e["id"]: e for e in load_entries()}


def test_fit_score_formula_malahil_eth():
    # ETH: eligibility 40 + exact AI field 25 + 10 days urgency 22 + country 10 = 97
    score, breakdown = fit_score(BY_ID["eth-ssrf"],
                                 {"field": "ai", "countries": []}, TODAY)
    assert breakdown == {"eligibility": 40, "field": 25, "deadline": 22, "country": 10}
    assert score == 97


def test_fit_score_rolling_gets_low_urgency():
    score, breakdown = fit_score(BY_ID["kaust"],
                                 {"field": "ai", "countries": []}, TODAY)
    assert breakdown["deadline"] == 5
    # KAUST is open to every field, so field points are 20, not 25.
    assert breakdown["field"] == 20
    assert score == 40 + 20 + 5 + 10


def test_ranking_puts_eth_first_for_malahil():
    ranked = rank_matches(
        match_profile({"degree": "bachelor", "field": "ai", "cgpa": 3.81,
                       "countries": []}, TODAY),
        {"degree": "bachelor", "field": "ai", "cgpa": 3.81, "countries": []},
        TODAY)
    assert ranked[0]["entry"]["id"] == "eth-ssrf"
    scores = [r["fit_score"] for r in ranked]
    assert scores == sorted(scores, reverse=True)


def test_ranking_puts_mozilla_first_for_cs_japan():
    ranked = rank_matches(
        match_profile({"degree": "bachelor", "field": "cs", "cgpa": 3.2,
                       "countries": ["Japan"]}, TODAY),
        {"degree": "bachelor", "field": "cs", "cgpa": 3.2,
         "countries": ["Japan"]}, TODAY)
    assert ranked[0]["entry"]["id"] == "mozilla"
