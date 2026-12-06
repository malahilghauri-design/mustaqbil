"""Mustaqbil: an AI scholarship guide chatbot for Pakistani students.

Advanced version. The flow is agentic and multi-step:

  profile intake -> deterministic matching -> fit-score ranking ->
  RAG retrieval over the fellowship documents -> personalised
  explanation (local small model when available, extractive fallback
  when not) -> dated 4-week application plan -> document checklists.

Every answer comes from the scholarship database in
data/scholarships.json and the bundled documents in knowledge-base/.
No model call, no API key, no invented data.
"""

import os
import sys

from flask import Flask, abort, jsonify, render_template, request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from explain import answer_question, build_explanation
from matcher import (DEGREE_LABELS, FIELD_LABELS, eligibility_table,
                     load_entries, match_profile, tracker_rows)
from planner import build_plan, checklist
from rag import get_retriever
from scoring import rank_matches

app = Flask(__name__,
            template_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "..", "templates"),
            static_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       "..", "static"))


def _profile_from(data):
    degree = (data.get("degree") or "").strip().lower()
    field = (data.get("field") or "").strip().lower()
    countries = data.get("countries") or []
    if isinstance(countries, str):
        countries = [c.strip() for c in countries.split(",") if c.strip()]
    try:
        cgpa = float(data.get("cgpa")) if data.get("cgpa") not in (None, "") else None
    except (TypeError, ValueError):
        cgpa = None
    if cgpa is not None and not (0.0 <= cgpa <= 4.0):
        cgpa = None
    return {"degree": degree, "field": field, "cgpa": cgpa,
            "countries": countries}


def _public(result):
    entry = result["entry"]
    return {
        "id": entry["id"],
        "name": entry["name"],
        "country": entry["country"],
        "type": entry["type"],
        "deadline_display": entry["deadline_display"],
        "days_left": result.get("days_left"),
        "funding": entry["funding"],
        "status": entry["status"],
        "fit_score": result.get("fit_score"),
        "fit_breakdown": result.get("fit_breakdown"),
        "reasons": result.get("reasons", []),
        "problems": result.get("problems", []),
        "extra_steps": entry.get("extra_steps", []),
        "note": entry.get("note", ""),
    }


def _source_public(p):
    return {"file": p["file"], "heading": p.get("heading", ""),
            "scholarship_id": p.get("scholarship_id"),
            "text": p["text"][:400], "score": p.get("score")}


@app.route("/")
def home():
    entries = load_entries()
    countries = sorted({e["country"] for e in entries
                        if e["country"] not in ("Remote", "Various")})
    return render_template(
        "index.html",
        tracker=tracker_rows(),
        degrees=DEGREE_LABELS,
        fields={k: v for k, v in FIELD_LABELS.items() if k != "any"},
        countries=countries,
        total=len(entries),
    )


@app.route("/api/match", methods=["POST"])
def api_match():
    data = request.get_json(force=True, silent=True) or {}
    profile = _profile_from(data)
    if profile["degree"] not in DEGREE_LABELS or profile["field"] not in FIELD_LABELS:
        return jsonify({"error": "Please choose a degree level and a field."}), 400
    result = match_profile(profile)
    ranked = rank_matches(result, profile)
    explanation = build_explanation(profile, ranked)
    plan = build_plan(ranked)
    return jsonify({
        "profile": profile,
        "ranked": [_public(r) for r in ranked],
        "not_eligible": [_public(r) for r in result["not_eligible"]],
        "not_yet_open": [_public(r) for r in result["not_yet_open"]],
        "explanation": {
            "text": explanation["text"],
            "method": explanation["method"],
            "model": explanation["model"],
            "sources": [_source_public(p) for p in explanation["sources"]],
        },
        "plan": plan,
        "checklists": [checklist(r["entry"]) for r in ranked[:5]],
    })


@app.route("/api/ask", methods=["POST"])
def api_ask():
    data = request.get_json(force=True, silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Please type a question."}), 400
    answer = answer_question(question)
    return jsonify({
        "question": question,
        "text": answer["text"],
        "method": answer["method"],
        "model": answer["model"],
        "sources": [_source_public(p) for p in answer["sources"]],
    })


@app.route("/api/model-status")
def api_model_status():
    from llm import status
    return jsonify(status())


@app.route("/api/eligibility", methods=["POST"])
def api_eligibility():
    data = request.get_json(force=True, silent=True) or {}
    profile = _profile_from(data)
    if profile["degree"] not in DEGREE_LABELS or profile["field"] not in FIELD_LABELS:
        return jsonify({"error": "Please choose a degree level and a field."}), 400
    rows = eligibility_table(profile)
    return jsonify({"rows": [{
        "id": r["entry"]["id"],
        "name": r["entry"]["name"],
        "country": r["entry"]["country"],
        "deadline_display": r["entry"]["deadline_display"],
        "days_left": r["days_left"],
        "state": r["state"],
        "detail": r["detail"],
    } for r in rows]})


@app.route("/scholarship/<entry_id>")
def detail(entry_id):
    entries = {e["id"]: e for e in load_entries()}
    entry = entries.get(entry_id)
    if entry is None:
        abort(404)
    return render_template("detail.html", entry=entry,
                           checks=checklist(entry))


@app.route("/health")
def health():
    return jsonify({"status": "ok", "entries": len(load_entries()),
                    "passages": len(get_retriever())})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
