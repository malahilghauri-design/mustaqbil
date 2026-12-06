"""Matching and eligibility logic for Mustaqbil.

Everything here is a deterministic rule over the scholarship database.
No model call, no hardcoded answers: the same profile always gives the
same result, and every reason shown to the student names the rule that
produced it.

Field tags: "cs" (computer science), "ai" (artificial intelligence),
"engineering", "maths", "physics", "medicine" (medicine and life
sciences), "any" (open to every field). AI and CS are treated as
overlapping, because the programmes themselves say AI is a closely
related field to CS.
"""

import json
import os
from datetime import date

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "data", "scholarships.json")

DEGREE_LABELS = {
    "bachelor": "Bachelor",
    "master": "Master",
    "phd": "PhD",
    "other": "Not enrolled / other",
}

FIELD_LABELS = {
    "ai": "Artificial Intelligence",
    "cs": "Computer Science",
    "engineering": "Engineering",
    "maths": "Mathematics",
    "physics": "Physics",
    "medicine": "Medicine / Life Sciences",
    "any": "Any field",
}

RELATED_FIELDS = {
    "ai": {"ai", "cs"},
    "cs": {"cs", "ai"},
}


def load_entries():
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)["entries"]


def field_matches(entry_tags, user_field):
    """True when the programme accepts the student's field."""
    if "any" in entry_tags:
        return True
    accepted = set(entry_tags)
    if user_field in RELATED_FIELDS:
        return bool(accepted & RELATED_FIELDS[user_field])
    return user_field in accepted


def days_left(entry, today=None):
    """Days from today until the deadline. None when no fixed deadline."""
    if not entry.get("deadline"):
        return None
    today = today or date.today()
    y, m, d = (int(x) for x in entry["deadline"].split("-"))
    return (date(y, m, d) - today).days


def check_entry(entry, profile):
    """Check one scholarship against a profile.

    profile: {"degree": str, "field": str, "cgpa": float or None,
              "countries": [str]}
    Returns a dict with a verdict and the reasons behind it.
    Verdicts: "match", "close" (eligible but the country is not preferred),
    "no" (fails a hard rule), "closed" (deadline passed or programme closed).
    """
    reasons = []
    problems = []
    degree = profile.get("degree")
    field = profile.get("field")
    cgpa = profile.get("cgpa")
    countries = profile.get("countries") or []

    if entry.get("status") == "closed":
        return {"entry": entry, "verdict": "closed",
                "reasons": ["Applications closed. " + entry.get("note", "")],
                "problems": ["Closed"]}

    if degree not in entry.get("degree_levels", []):
        need = ", ".join(DEGREE_LABELS.get(d, d) for d in entry["degree_levels"])
        problems.append("Needs %s level study, you are at %s level"
                        % (need, DEGREE_LABELS.get(degree, degree)))
    else:
        reasons.append("Your %s degree fits: this programme accepts %s students"
                       % (DEGREE_LABELS.get(degree, degree),
                          DEGREE_LABELS.get(degree, degree)))

    if not field_matches(entry.get("field_tags", []), field):
        problems.append("This programme is for %s, not %s"
                        % (", ".join(FIELD_LABELS.get(t, t)
                                     for t in entry["field_tags"]),
                           FIELD_LABELS.get(field, field)))
    else:
        if "any" in entry.get("field_tags", []):
            reasons.append("Open to every field, including %s"
                           % FIELD_LABELS.get(field, field))
        else:
            reasons.append("Your field (%s) is eligible"
                           % FIELD_LABELS.get(field, field))

    minimum = entry.get("min_cgpa")
    if minimum is not None and cgpa is not None and cgpa < minimum:
        problems.append("Needs CGPA %.1f or higher, yours is %.2f"
                        % (minimum, cgpa))
    elif minimum is not None:
        reasons.append("Your CGPA %.2f meets the minimum of %.1f"
                       % (cgpa, minimum))
    else:
        reasons.append("No CGPA cutoff for this programme")

    for block in entry.get("blocks", []):
        problems.append(block["reason"])

    if problems:
        return {"entry": entry, "verdict": "no",
                "reasons": reasons, "problems": problems}

    country = entry.get("country")
    if countries and country not in ("Remote", "Various") and country not in countries:
        reasons.append("Country note: this programme is in %s, which was not "
                       "in your preferred countries" % country)
        return {"entry": entry, "verdict": "close",
                "reasons": reasons, "problems": problems}

    if countries and country not in ("Remote", "Various"):
        reasons.append("%s is one of your preferred countries" % country)
    return {"entry": entry, "verdict": "match",
            "reasons": reasons, "problems": problems}


def match_profile(profile, today=None):
    """Rank all entries for a profile.

    Returns {"matches": [...], "close": [...], "not_eligible": [...],
    "closed": [...], "not_yet_open": [...]}. Open matches come first,
    sorted by deadline, soonest first. Entries with no fixed deadline
    sort after dated ones.
    """
    entries = load_entries()
    out = {"matches": [], "close": [], "not_eligible": [],
           "closed": [], "not_yet_open": []}
    for entry in entries:
        result = check_entry(entry, profile)
        result["days_left"] = days_left(entry, today)
        status = entry.get("status")
        if result["verdict"] == "closed":
            out["closed"].append(result)
        elif status == "not_yet_open":
            if result["verdict"] == "no":
                out["not_eligible"].append(result)
            else:
                out["not_yet_open"].append(result)
        elif result["verdict"] == "match":
            out["matches"].append(result)
        elif result["verdict"] == "close":
            out["close"].append(result)
        else:
            out["not_eligible"].append(result)

    def sort_key(r):
        d = r["days_left"]
        return (d is None, d if d is not None else 0)

    for key in ("matches", "close", "not_yet_open"):
        out[key].sort(key=sort_key)
    return out


def eligibility_table(profile):
    """One row per scholarship: eligible or not, with the reason.

    Rows carry a state: "eligible", "eligible with extra steps",
    "not eligible", "closed", "not yet open".
    """
    entries = load_entries()
    rows = []
    for entry in entries:
        result = check_entry(entry, profile)
        state = "not eligible"
        detail = "; ".join(result["problems"]) if result["problems"] else ""
        if result["verdict"] == "closed":
            state = "closed"
            detail = entry.get("deadline_display", "")
        elif result["verdict"] == "no":
            state = "not eligible"
        elif entry.get("status") == "not_yet_open":
            state = "not yet open"
            detail = entry.get("deadline_display", "")
        elif entry.get("extra_steps"):
            state = "eligible with extra steps"
            detail = "Needs: " + "; ".join(entry["extra_steps"])
        else:
            state = "eligible"
            detail = "You meet the stated rules"
        rows.append({"entry": entry, "state": state, "detail": detail,
                     "days_left": days_left(entry)})
    return rows


def tracker_rows(today=None):
    """All entries sorted by deadline, soonest first, undated last."""
    entries = load_entries()
    rows = []
    for entry in entries:
        rows.append({"entry": entry, "days_left": days_left(entry, today)})
    rows.sort(key=lambda r: (r["days_left"] is None,
                             r["days_left"] if r["days_left"] is not None else 0))
    return rows
