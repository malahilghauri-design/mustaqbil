"""Daily freshness check for the Mustaqbil scholarship database.

Reads data/scholarships.json and reports what needs attention:

- OVERDUE: an entry with status "open" whose deadline has passed.
- DUE SOON: an entry with status "open" whose deadline is within
  --days days (default 14).
- UNVERIFIED: an entry whose deadline_display says the date is
  unverified or not confirmed, so someone must check the official
  page before the app shows the date as certain.
- MISSING LINK: an entry with no official link recorded.
- NOT YET OPEN / ROLLING: listed for awareness only.

Usage:
    python scripts/check_updates.py [--date YYYY-MM-DD] [--days 14]

--date lets you check as of a past or future date. Exit code is 1
when anything is overdue, due soon, or unverified, so a daily run
can fail loudly; exit code 0 means nothing needs attention.

This script never edits the database and never fetches the web. A
human still has to open each official page and confirm the new date.
"""

import argparse
import json
import os
import re
import sys
from datetime import date

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "data", "scholarships.json")

URL_RE = re.compile(r"^https?://\S+$")
UNVERIFIED_RE = re.compile(r"unverified|not confirmed|not yet open", re.I)


def load_entries():
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)["entries"]


def parse_deadline(entry):
    if not entry.get("deadline"):
        return None
    y, m, d = (int(x) for x in entry["deadline"].split("-"))
    return date(y, m, d)


def check(entries, today, days):
    out = {"overdue": [], "due_soon": [], "unverified": [],
           "missing_link": [], "not_yet_open": [], "rolling": []}
    for e in entries:
        if not e.get("link") or not URL_RE.match(e["link"]):
            out["missing_link"].append(e)
        if UNVERIFIED_RE.search(e.get("deadline_display", "")):
            out["unverified"].append(e)
        if e.get("status") == "not_yet_open":
            out["not_yet_open"].append(e)
            continue
        if e.get("status") == "rolling" or not e.get("deadline"):
            out["rolling"].append(e)
            continue
        if e.get("status") != "open":
            continue
        due = parse_deadline(e)
        left = (due - today).days
        if left < 0:
            out["overdue"].append((e, left))
        elif left <= days:
            out["due_soon"].append((e, left))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=None,
                        help="Check as of this date (YYYY-MM-DD). Default: today.")
    parser.add_argument("--days", type=int, default=14,
                        help="Days ahead that count as 'due soon'. Default: 14.")
    args = parser.parse_args(argv)
    today = date.fromisoformat(args.date) if args.date else date.today()

    entries = load_entries()
    result = check(entries, today, args.days)
    needs_attention = bool(result["overdue"] or result["due_soon"]
                           or result["unverified"])

    print("Mustaqbil database check, as of %s (%d entries)"
          % (today.isoformat(), len(entries)))

    if result["overdue"]:
        print("\nOVERDUE - deadline passed, still marked open:")
        for e, left in result["overdue"]:
            print("  - %s: %s (%d days ago) [%s]"
                  % (e["name"], e["deadline_display"], -left, e["link"] or "no link"))
    if result["due_soon"]:
        print("\nDUE SOON - deadline within %d days:" % args.days)
        for e, left in result["due_soon"]:
            print("  - %s: %s (%d days left) [%s]"
                  % (e["name"], e["deadline_display"], left, e["link"] or "no link"))
    if result["unverified"]:
        print("\nUNVERIFIED - deadline not confirmed on the official page:")
        for e in result["unverified"]:
            print("  - %s: %s [%s]"
                  % (e["name"], e["deadline_display"], e["link"] or "no link"))
    if result["missing_link"]:
        print("\nMISSING LINK - no official link recorded:")
        for e in result["missing_link"]:
            print("  - %s" % e["name"])
    if result["not_yet_open"]:
        print("\nNOT YET OPEN (%d): %s"
              % (len(result["not_yet_open"]),
                 ", ".join(e["name"] for e in result["not_yet_open"])))
    if result["rolling"]:
        print("\nROLLING / NO FIXED DATE (%d): %s"
              % (len(result["rolling"]),
                 ", ".join(e["name"] for e in result["rolling"])))

    if needs_attention:
        print("\nNeeds attention: %d overdue, %d due soon, %d unverified."
              % (len(result["overdue"]), len(result["due_soon"]),
                 len(result["unverified"])))
        return 1
    print("\nNothing overdue, due soon or unverified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
