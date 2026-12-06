"""Four-week application plan and document checklists for Mustaqbil.

The plan is derived from the real deadlines in the database, never from
a fixed calendar. Starting from today, it covers four weeks. For every
matched scholarship whose deadline falls inside the window, it creates
dated tasks: prepare documents a week before the deadline, submit two
days before it. Shared tasks, such as requesting the official
transcript, are created once and linked to every scholarship that
needs them. Tasks that fall after the window are listed under Later.
"""

from datetime import date, timedelta

from matcher import days_left

WINDOW_DAYS = 28

# Documents that several scholarships need at once. One request covers
# all of them, so the plan creates the task only once.
SHARED_TASKS = [
    {
        "task": "Request the official English transcript from IUB",
        "for_ids": ["eth-ssrf", "krafton", "cern-openlab", "cern-summer",
                    "riken", "kaust", "wells-mountain"],
        "note": "One transcript request covers every scholarship that needs it.",
    },
    {
        "task": "Ask a professor for a recommendation or reference letter",
        "for_ids": ["cern-openlab", "cern-summer", "riken", "kaust",
                    "wells-mountain"],
        "note": "Ask early. Professors need time, and RIKEN needs the letter uploaded by the recommender.",
    },
]


def _task_date(deadline, days_before, today):
    y, m, d = (int(x) for x in deadline.split("-"))
    due = date(y, m, d) - timedelta(days=days_before)
    return max(due, today)


def build_plan(ranked_matches, today=None):
    """Build the dated plan. ranked_matches are scored match results."""
    today = today or date.today()
    end = today + timedelta(days=WINDOW_DAYS)
    tasks = []

    matched_ids = [r["entry"]["id"] for r in ranked_matches]
    matched = {r["entry"]["id"]: r["entry"] for r in ranked_matches}

    for shared in SHARED_TASKS:
        needed = [sid for sid in shared["for_ids"] if sid in matched_ids]
        if not needed:
            continue
        soonest = min(matched[sid]["deadline"] for sid in needed
                      if matched[sid].get("deadline"))
        if soonest:
            tasks.append({
                "date": _task_date(soonest, 10, today).isoformat(),
                "task": shared["task"],
                "scholarship": ", ".join(matched[sid]["name"].split(" 202")[0]
                                         for sid in needed),
                "note": shared["note"],
            })

    for r in ranked_matches:
        entry = r["entry"]
        deadline = entry.get("deadline")
        if not deadline:
            continue
        y, m, d = (int(x) for x in deadline.split("-"))
        due = date(y, m, d)
        name = entry["name"]
        for step in entry.get("extra_steps", []):
            tasks.append({
                "date": _task_date(deadline, 10, today).isoformat(),
                "task": step,
                "scholarship": name,
                "note": "",
            })
        tasks.append({
            "date": _task_date(deadline, 7, today).isoformat(),
            "task": "Prepare documents for %s" % name,
            "scholarship": name,
            "note": entry.get("requirements", ""),
        })
        tasks.append({
            "date": _task_date(deadline, 2, today).isoformat(),
            "task": "Submit the %s application" % name,
            "scholarship": name,
            "note": "Submit a few days early. Do not apply in the last minutes.",
        })

    tasks.sort(key=lambda t: t["date"])
    weeks = []
    for w in range(4):
        start = today + timedelta(days=7 * w)
        stop = start + timedelta(days=6)
        week_tasks = [t for t in tasks if start.isoformat() <= t["date"] <= stop.isoformat()]
        weeks.append({
            "week": w + 1,
            "start": start.isoformat(),
            "end": stop.isoformat(),
            "tasks": week_tasks,
        })
    later = [t for t in tasks if t["date"] > end.isoformat()]
    return {"today": today.isoformat(), "end": end.isoformat(),
            "weeks": weeks, "later": later}


def checklist(entry):
    """Document checklist for one scholarship, from its requirements."""
    docs = entry.get("documents") or []
    items = [{"item": d, "done": False} for d in docs]
    return {"scholarship": entry["name"], "deadline": entry["deadline_display"],
            "items": items}
