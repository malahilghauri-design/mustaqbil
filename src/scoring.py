"""Fit-score ranking for Mustaqbil.

The score is a documented, deterministic formula out of 100 points:

  Eligibility    40 points when every hard rule passes. An entry that
                 fails a hard rule is not ranked at all (score 0).
  Field match    25 points for an exact field tag, 15 for a related
                 field (AI and CS count as related), 20 for programmes
                 open to every field.
  Deadline       25 points by urgency: 7 days or less 25, 14 days or
                 less 22, 30 days or less 18, 60 days or less 12,
                 90 days or less 8, more than 90 days or no fixed
                 deadline 5.
  Country        10 points when the country is in the student's
                 preferred list, or the programme is Remote or Various.

Entries are ranked by fit score, highest first, then by soonest
deadline. The formula is shown to the student next to every score.
"""

from matcher import days_left, field_matches


def field_points(entry, user_field):
    tags = entry.get("field_tags", [])
    if "any" in tags:
        return 20
    if user_field in tags:
        return 25
    if field_matches(tags, user_field):
        return 15
    return 0


def urgency_points(entry, today=None):
    d = days_left(entry, today)
    if d is None:
        return 5
    if d < 0:
        return 0
    if d <= 7:
        return 25
    if d <= 14:
        return 22
    if d <= 30:
        return 18
    if d <= 60:
        return 12
    if d <= 90:
        return 8
    return 5


def country_points(entry, countries):
    if not countries:
        return 10
    if entry.get("country") in ("Remote", "Various"):
        return 10
    if entry.get("country") in countries:
        return 10
    return 0


def fit_score(entry, profile, today=None):
    """Score one entry for a profile. Returns (score, breakdown dict)."""
    breakdown = {
        "eligibility": 40,
        "field": field_points(entry, profile.get("field")),
        "deadline": urgency_points(entry, today),
        "country": country_points(entry, profile.get("countries") or []),
    }
    return sum(breakdown.values()), breakdown


def rank_matches(results, profile, today=None):
    """Attach fit scores to match/close results and rank them.

    results is the dict returned by matcher.match_profile.
    """
    ranked = []
    for bucket in ("matches", "close"):
        for r in results.get(bucket, []):
            score, breakdown = fit_score(r["entry"], profile, today)
            r["fit_score"] = score
            r["fit_breakdown"] = breakdown
            ranked.append(r)
    ranked.sort(key=lambda r: (-r["fit_score"],
                               r["days_left"] if r["days_left"] is not None else 10 ** 6))
    return ranked
