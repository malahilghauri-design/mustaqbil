"""Tests for the Mustaqbil Flask app."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import app as app_module
import llm
import pytest


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    """Force the extractive path in tests, so the suite never waits on
    a local model load. Model behaviour is checked separately, live."""
    monkeypatch.setattr(llm, "generate",
                        lambda prompt, max_new_tokens=140: (_ for _ in ()).throw(RuntimeError("no model in tests")))

client = app_module.app.test_client()

MALAHIL = {"degree": "bachelor", "field": "ai", "cgpa": 3.81, "countries": []}


def test_home_page_loads():
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Mustaqbil" in resp.data
    assert b"Deadline tracker" in resp.data
    assert b"Eligibility checker" in resp.data


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["entries"] == 24


def test_match_api_returns_malahil_matches():
    resp = client.post("/api/match", json=MALAHIL)
    assert resp.status_code == 200
    data = resp.get_json()
    names = [m["name"] for m in data["ranked"]]
    assert any("ETH Zurich" in n for n in names)
    assert any("KRAFTON" in n for n in names)
    assert data["ranked"][0]["days_left"] is not None
    assert data["ranked"][0]["fit_score"] > 0
    assert "fit_breakdown" in data["ranked"][0]
    assert data["ranked"][0]["name"].startswith("ETH Zurich")
    assert "explanation" in data and data["explanation"]["text"]
    assert data["explanation"]["sources"], "explanation must cite sources"
    assert "plan" in data and len(data["plan"]["weeks"]) == 4
    assert "checklists" in data and data["checklists"]


def test_ask_api_returns_sourced_answer():
    resp = client.post("/api/ask", json={"question": "What is the deadline for the ETH Zurich summer research fellowship?"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["text"]
    assert data["sources"], "answer must cite retrieved sources"
    assert any(s["scholarship_id"] == "eth-ssrf" for s in data["sources"])


def test_ask_api_rejects_empty_question():
    resp = client.post("/api/ask", json={"question": "   "})
    assert resp.status_code == 400


def test_match_api_rejects_bad_profile():
    resp = client.post("/api/match", json={"degree": "wizard", "field": "ai"})
    assert resp.status_code == 400


def test_eligibility_api_returns_all_rows():
    resp = client.post("/api/eligibility",
                       json={"degree": "bachelor", "field": "ai", "cgpa": 3.81})
    assert resp.status_code == 200
    rows = resp.get_json()["rows"]
    assert len(rows) == 24
    by_id = {r["id"]: r for r in rows}
    assert by_id["eth-ssrf"]["state"] == "eligible"
    assert by_id["msrp"]["state"] == "not eligible"
    assert "US institution" in by_id["msrp"]["detail"]


def test_detail_page_loads():
    resp = client.get("/scholarship/eth-ssrf")
    assert resp.status_code == 200
    assert b"ETH Zurich" in resp.data
    assert b"16 December 2026" in resp.data


def test_detail_page_404_for_unknown_id():
    resp = client.get("/scholarship/no-such-scholarship")
    assert resp.status_code == 404
