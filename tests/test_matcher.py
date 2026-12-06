"""Tests for Mustaqbil matching and eligibility logic."""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from matcher import check_entry, days_left, eligibility_table, load_entries, match_profile

TODAY = date(2026, 12, 6)
MALAHIL = {"degree": "bachelor", "field": "ai", "cgpa": 3.81, "countries": []}


def test_database_loads_with_24_entries():
    entries = load_entries()
    assert len(entries) == 24


def test_every_entry_has_required_fields():
    for e in load_entries():
        for key in ("id", "name", "country", "type", "deadline_display",
                    "status", "funding", "degree_levels", "field_tags",
                    "eligibility", "requirements", "note"):
            assert key in e, e["id"]
            assert e[key] not in (None, ""), (e["id"], key)


def test_no_entry_invents_a_deadline():
    # Every dated entry must carry a real date; undated ones must say so.
    for e in load_entries():
        if e["deadline"] is None:
            assert "not" in e["deadline_display"].lower() or "rolling" in e["deadline_display"].lower(), e["id"]


def test_eth_deadline_is_16_dec_2026():
    eth = [e for e in load_entries() if e["id"] == "eth-ssrf"][0]
    assert eth["deadline"] == "2026-12-16"
    assert days_left(eth, TODAY) == 10


def test_malahil_matches_eth_cern_and_krafton():
    result = match_profile(MALAHIL, TODAY)
    names = [r["entry"]["id"] for r in result["matches"]]
    assert "eth-ssrf" in names
    assert "cern-openlab" in names
    assert "cern-summer" in names
    assert "krafton" in names
    assert "hec-usep" in names


def test_malahil_matches_are_sorted_by_deadline():
    result = match_profile(MALAHIL, TODAY)
    days = [r["days_left"] for r in result["matches"] if r["days_left"] is not None]
    assert days == sorted(days)
    assert result["matches"][0]["entry"]["id"] == "tedx"


def test_kaust_needs_cgpa_3_5():
    low = {"degree": "bachelor", "field": "ai", "cgpa": 3.2, "countries": []}
    kaust = [e for e in load_entries() if e["id"] == "kaust"][0]
    assert check_entry(kaust, low)["verdict"] == "no"
    assert check_entry(kaust, MALAHIL)["verdict"] in ("match", "close")


def test_caltech_needs_cgpa_2_5():
    low = {"degree": "bachelor", "field": "cs", "cgpa": 2.0, "countries": []}
    caltech = [e for e in load_entries() if e["id"] == "caltech-surf"][0]
    assert check_entry(caltech, low)["verdict"] == "no"


def test_msrp_blocked_for_pakistani_students():
    msrp = [e for e in load_entries() if e["id"] == "msrp"][0]
    assert check_entry(msrp, MALAHIL)["verdict"] == "no"
    assert any("US institution" in p for p in check_entry(msrp, MALAHIL)["problems"])


def test_master_student_does_not_match_bachelor_only():
    master = {"degree": "master", "field": "ai", "cgpa": 3.9, "countries": []}
    hec = [e for e in load_entries() if e["id"] == "hec-usep"][0]
    assert check_entry(hec, master)["verdict"] == "no"


def test_medicine_student_does_not_match_eth():
    med = {"degree": "bachelor", "field": "medicine", "cgpa": 3.9, "countries": []}
    eth = [e for e in load_entries() if e["id"] == "eth-ssrf"][0]
    assert check_entry(eth, med)["verdict"] == "no"
    iscoms = [e for e in load_entries() if e["id"] == "iscoms"][0]
    assert check_entry(iscoms, med)["verdict"] in ("match", "close")


def test_country_preference_moves_matches_to_close():
    picky = {"degree": "bachelor", "field": "ai", "cgpa": 3.81,
             "countries": ["Japan"]}
    result = match_profile(picky, TODAY)
    close_ids = [r["entry"]["id"] for r in result["close"]]
    assert "eth-ssrf" in close_ids
    assert "riken" in [r["entry"]["id"] for r in result["matches"]]


def test_eligibility_table_covers_every_entry():
    rows = eligibility_table(MALAHIL)
    assert len(rows) == 24
    states = {r["entry"]["id"]: r["state"] for r in rows}
    assert states["eth-ssrf"] == "eligible"
    assert states["msrp"] == "not eligible"
    assert states["epfl"] == "closed"
    assert states["gsoc"] == "not yet open"
    assert states["caltech-surf"] == "eligible with extra steps"
    assert states["kaust"] == "eligible with extra steps"


def test_match_reasons_name_a_rule():
    result = match_profile(MALAHIL, TODAY)
    eth = [r for r in result["matches"] if r["entry"]["id"] == "eth-ssrf"][0]
    assert any("CGPA" in reason or "degree" in reason or "field" in reason
               for reason in eth["reasons"])
