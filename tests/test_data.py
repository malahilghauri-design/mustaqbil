"""Tests for the Mustaqbil scholarship database itself.

Every entry must carry the fields the app shows, a source note saying
where the fact was verified, and a valid official link. Until 10 Dec
2026 two entries (DAAD RISE and Stipendium Hungaricum) had no link in
the research files; both links were verified from the official pages
on 10 Dec 2026, so there are no exceptions left: every entry must
have a valid official link.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from matcher import DEGREE_LABELS, load_entries
from rag import build_passages

REQUIRED_FIELDS = ("id", "name", "organizer", "country", "type",
                   "deadline_display", "status", "funding",
                   "degree_levels", "field_tags", "eligibility",
                   "requirements", "note", "source", "link")

# No entry is allowed to lack an official link: the two former gaps
# (DAAD RISE and Stipendium Hungaricum) were closed on 10 Dec 2026
# with links verified from the official pages.
NO_LINK_ALLOWED = set()

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
URL_RE = re.compile(r"^https?://\S+$")


def test_every_entry_has_required_fields_including_source():
    for e in load_entries():
        for key in REQUIRED_FIELDS:
            assert key in e, e["id"]
            # "link" may be empty only for the two documented gaps;
            # every other field must be filled in.
            if key == "link" and e["id"] in NO_LINK_ALLOWED:
                continue
            assert e[key] not in (None, ""), (e["id"], key)


def test_every_entry_has_a_valid_official_link_or_a_documented_gap():
    for e in load_entries():
        if e["id"] in NO_LINK_ALLOWED:
            assert e["link"] == "", e["id"]
        else:
            assert URL_RE.match(e["link"]), (e["id"], e["link"])


def test_deadlines_are_real_dates_or_honestly_undated():
    for e in load_entries():
        if e["deadline"] is None:
            text = e["deadline_display"].lower()
            assert ("not" in text or "rolling" in text
                    or "no fixed" in text), e["id"]
        else:
            assert DATE_RE.match(e["deadline"]), (e["id"], e["deadline"])


def test_degree_levels_are_known_labels():
    for e in load_entries():
        assert e["degree_levels"], e["id"]
        for level in e["degree_levels"]:
            assert level in DEGREE_LABELS, (e["id"], level)


def test_new_entries_are_present_with_verified_deadlines():
    by_id = {e["id"]: e for e in load_entries()}
    assert by_id["sister2sister"]["deadline"] == "2026-12-15"
    assert "UNVERIFIED" in by_id["sister2sister"]["deadline_display"]
    assert by_id["mpia"]["deadline"] == "2027-01-14"
    assert by_id["lfx-mentorship"]["deadline"] == "2027-02-16"
    assert "UNVERIFIED" in by_id["lfx-mentorship"]["deadline_display"]
    assert by_id["susi"]["deadline"] is None
    assert "not confirmed" in by_id["susi"]["deadline_display"].lower()


def test_every_entry_has_a_knowledge_base_document():
    covered = {p["scholarship_id"] for p in build_passages()}
    for e in load_entries():
        assert e["id"] in covered, e["id"]


def test_ids_are_unique():
    ids = [e["id"] for e in load_entries()]
    assert len(ids) == len(set(ids))
