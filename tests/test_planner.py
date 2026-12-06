"""Tests for the Mustaqbil 4-week plan and checklists."""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from matcher import load_entries, match_profile
from planner import build_plan, checklist
from scoring import rank_matches

TODAY = date(2026, 12, 6)
PROFILE = {"degree": "bachelor", "field": "ai", "cgpa": 3.81, "countries": []}
BY_ID = {e["id"]: e for e in load_entries()}


def _ranked():
    return rank_matches(match_profile(PROFILE, TODAY), PROFILE, TODAY)


def test_plan_has_four_weeks():
    plan = build_plan(_ranked(), TODAY)
    assert len(plan["weeks"]) == 4
    assert plan["today"] == "2026-12-06"
    assert plan["end"] == "2027-01-03"


def test_plan_includes_eth_submit_task():
    plan = build_plan(_ranked(), TODAY)
    all_tasks = [t for w in plan["weeks"] for t in w["tasks"]] + plan["later"]
    eth_submit = [t for t in all_tasks
                  if "Submit" in t["task"] and "ETH Zurich" in t["task"]]
    assert eth_submit
    assert eth_submit[0]["date"] == "2026-12-14", "submit 2 days before the 16 Dec deadline"


def test_plan_shares_transcript_task_once():
    plan = build_plan(_ranked(), TODAY)
    all_tasks = [t for w in plan["weeks"] for t in w["tasks"]] + plan["later"]
    transcript = [t for t in all_tasks if "transcript" in t["task"].lower()]
    assert len(transcript) == 1, "one transcript request must cover all scholarships that need it"


def test_checklist_has_real_documents():
    checks = checklist(BY_ID["eth-ssrf"])
    items = [i["item"] for i in checks["items"]]
    assert "Official English transcript from IUB" in items
    assert "CV in Europass format" in items
    assert checks["deadline"] == "16 December 2026, 17:00 PKT"
