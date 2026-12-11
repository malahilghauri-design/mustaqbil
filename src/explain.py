"""Personalised explanations for Mustaqbil.

The explanation is always built from retrieved passages. When a local
model is available, it writes the explanation from those passages. When
no model is available, the explanation is an extractive summary: the
most relevant sentences from the retrieved passages, quoted with their
sources. The method is always labelled next to the answer, so the
student can tell a model-written answer from an extractive one.
"""

import re

from rag import get_retriever

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def _top_sentences(passages, limit=4):
    seen = set()
    sentences = []
    for p in passages:
        for s in _SENTENCE_END.split(p["text"]):
            s = s.strip()
            # 25 characters, not 40: a deadline line such as
            # "Deadline: 16 December 2026, 17:00 PKT" is 38 characters
            # and is exactly the fact a student asked for.
            if len(s) < 25 or s in seen:
                continue
            seen.add(s)
            sentences.append((s, p))
            if len(sentences) >= limit:
                return sentences
    return sentences


def extractive_explanation(passages):
    """Compose an explanation from the retrieved passages only.

    Sentences from the best matching scholarship come first, so an
    answer about one programme does not start with a sentence about
    a different one. Every sentence still carries its source file.
    """
    if passages:
        top_sid = passages[0].get("scholarship_id")
        passages = ([p for p in passages
                     if p.get("scholarship_id") == top_sid]
                    + [p for p in passages
                       if p.get("scholarship_id") != top_sid])
    picked = _top_sentences(passages, limit=4)
    if not picked:
        return None
    lines = []
    for sentence, p in picked:
        lines.append(sentence + " (Source: %s)" % p["file"])
    return " ".join(lines)


def build_explanation(profile, ranked_matches, retriever=None):
    """Build the personalised explanation for a profile.

    Returns {"text": str, "method": str, "model": str or None,
    "sources": [passage, ...]}. The method is either "model" or
    "extractive". Sources are the retrieved passages behind the answer.
    """
    retriever = retriever or get_retriever()
    top_names = ", ".join(r["entry"]["name"] for r in ranked_matches[:3])
    degree = profile.get("degree", "")
    field = profile.get("field", "")
    cgpa = profile.get("cgpa")
    query = ("scholarship deadline eligibility %s %s CGPA %s %s"
             % (degree, field, cgpa, top_names))
    passages = retriever.retrieve(query, k=5)
    if not passages:
        return {"text": "I could not find anything about this in the "
                        "scholarship documents. Try a different question.",
                "method": "none", "model": None, "sources": []}

    context = "\n".join("- %s (from %s)" % (p["text"], p["file"])
                        for p in passages)
    prompt = (
        "You are Mustaqbil, a scholarship guide for Pakistani students. "
        "Use only the facts below to write a short personalised plan in "
        "plain English, 4 sentences at most. The student is a %s student "
        "in %s with CGPA %s. Their best matching scholarships are: %s. "
        "Say which one to apply for first and why, and name one document "
        "to prepare this week. Do not invent any deadline, amount or rule. "
        "Facts:\n%s" % (degree, field, cgpa, top_names, context))

    try:
        from llm import generate
        text, model = generate(prompt)
        if text:
            return {"text": text, "method": "model", "model": model,
                    "sources": passages}
    except Exception:  # noqa: BLE001 - fall back to extractive
        pass

    text = extractive_explanation(passages)
    intro = ("Based on your profile (%s in %s, CGPA %s), your soonest "
             "deadlines are %s. Here is what the scholarship documents say:"
             % (degree, field, cgpa, top_names))
    return {"text": intro + " " + (text or ""),
            "method": "extractive", "model": None, "sources": passages}


def answer_question(question, retriever=None):
    """Answer a free-text question from the retrieved documents only."""
    retriever = retriever or get_retriever()
    passages = retriever.retrieve(question, k=5)
    if not passages:
        return {"text": "I could not find this in the scholarship "
                        "documents. Ask about a deadline, eligibility "
                        "rule, funding amount or document from the "
                        "scholarships in the database.",
                "method": "none", "model": None, "sources": []}
    context = "\n".join("- %s (from %s)" % (p["text"], p["file"])
                        for p in passages)
    prompt = (
        "You are Mustaqbil, a scholarship guide for Pakistani students. "
        "Answer the question using only the facts below. Keep the answer "
        "to 3 sentences at most. If the facts do not answer the question, "
        "say so. Do not invent any deadline, amount or rule.\n"
        "Question: %s\nFacts:\n%s" % (question, context))
    try:
        from llm import generate
        text, model = generate(prompt)
        if text:
            return {"text": text, "method": "model", "model": model,
                    "sources": passages}
    except Exception:  # noqa: BLE001 - fall back to extractive
        pass
    return {"text": extractive_explanation(passages) or "",
            "method": "extractive", "model": None, "sources": passages}
