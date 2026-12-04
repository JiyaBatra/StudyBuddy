import json
import re
import os

import requests
import streamlit as st

BASE_URL = "https://api.olostep.com/v1"


def _api_key() -> str:
    key = os.getenv("OLOSTEP_API_KEY")
    if not key:
        try:
            key = st.secrets["OLOSTEP_API_KEY"]
        except Exception:
            key = None
    if not key:
        raise RuntimeError("OLOSTEP_API_KEY is not set.")
    return key


def _post(path: str, payload: dict, timeout: int = 120) -> dict:
    resp = requests.post(
        f"{BASE_URL}{path}",
        json=payload,
        headers={"Authorization": f"Bearer {_api_key()}",
                 "Content-Type": "application/json"},
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()


def _extract_answer(result: dict) -> str:
    """Olostep may return plain text, a JSON string, or a dict. Normalise to text."""
    raw = result.get("answer") or result.get("json_content") or ""
    if isinstance(raw, str):
        stripped = raw.strip()
        if stripped.startswith("{"):
            try:
                raw = json.loads(stripped)
            except ValueError:
                return raw
        else:
            return raw
    if isinstance(raw, dict):
        if isinstance(raw.get("answer"), str):
            return raw["answer"]
        return "\n\n".join(str(v) for v in raw.values())
    return str(raw)


def _clean_sources(sources) -> list:
    cleaned = []
    for s in sources or []:
        if isinstance(s, str):
            cleaned.append({"title": s, "url": s})
        elif isinstance(s, dict):
            url = s.get("url") or s.get("link") or ""
            cleaned.append({"title": s.get("title") or url, "url": url})
    return cleaned


@st.cache_data(ttl=3600, show_spinner=False)
def ask_web(task: str) -> dict:
    """Web-grounded answer with sources."""
    data = _post("/answers", {"task": task})
    result = data.get("result", data)
    return {"answer": _extract_answer(result),
            "sources": _clean_sources(result.get("sources")),
            "raw": data}


@st.cache_data(ttl=3600, show_spinner=False)
def scrape_markdown(url: str) -> str:
    """Scrape a page into clean markdown."""
    data = _post("/scrapes", {"url_to_scrape": url, "formats": ["markdown"]})
    return data.get("result", {}).get("markdown_content", "")


def tutor_answer(profile: dict, topic: str, mistakes: list, question: str,
                 history: list) -> dict:
    """Chat-style tutor reply powered by Olostep Answers.

    Olostep's answers endpoint is single-shot (no chat memory), so the last few
    messages are folded into the task text. Not cached, since every turn differs.
    """
    profile = profile or {}
    recent = []
    for m in history[-6:]:
        who = "Student" if m["role"] == "user" else "Tutor"
        recent.append(f"{who}: {m['content'][:600]}")
    convo = "\n".join(recent) or "(this is the first message)"
    weak = ", ".join(mistakes) if mistakes else "none recorded"

    task = (
        "You are StudyBuddy's AI tutor. Use reliable web sources so the answer is accurate.\n"
        f"Topic: {topic}\n"
        f"Student level: {profile.get('learning_level', 'Beginner')}\n"
        f"Preferred explanation style: {profile.get('explanation_style', 'Simple')}\n"
        f"Concepts the student struggled with before: {weak}\n\n"
        f"Conversation so far:\n{convo}\n\n"
        f"Student's new question: {question}\n\n"
        "Reply in clear markdown: a short direct answer first, then a step-by-step "
        "explanation with a small example. Keep it friendly and match the student's level. "
        "End with one quick question to check understanding."
    )
    data = _post("/answers", {
        "task": task,
        "json_format": {"answer": "the full tutor reply in markdown"},
    })
    result = data.get("result", data)
    return {"answer": _extract_answer(result) or "I couldn't find an answer. Try rephrasing your question.",
            "sources": _clean_sources(result.get("sources"))}


# ---------------------------------------------------------------------------
# Diagnostic assessment
# ---------------------------------------------------------------------------
def _extract_json(result: dict):
    """Pull structured JSON out of an Olostep answer (handles code fences)."""
    raw = result.get("json_content") or result.get("answer") or ""
    if isinstance(raw, (dict, list)):
        return raw
    text = re.sub(r"^```(?:json)?|```$", "", str(raw).strip(), flags=re.M).strip()
    return json.loads(text)


def _clean_questions(items, topic: str) -> list:
    """Keep only well-formed questions, in the shape the assessment page expects."""
    clean = []
    for q in items or []:
        if not isinstance(q, dict):
            continue
        question = str(q.get("question", "")).strip()
        answer = str(q.get("correct_answer") or q.get("answer") or "").strip()
        concept = str(q.get("concept") or "").strip() or topic
        if not question or not answer:
            continue
        if q.get("type") == "multiple_choice":
            options = [str(o).strip() for o in q.get("options", []) if str(o).strip()]
            if len(options) < 2:
                continue
            if answer not in options:
                match = next((o for o in options if o.lower() == answer.lower()), None)
                if not match:
                    continue
                answer = match
            clean.append({"question": question, "type": "multiple_choice", "options": options,
                          "correct_answer": answer, "answer": answer, "concept": concept})
        else:
            clean.append({"question": question, "type": "short_answer",
                          "correct_answer": answer, "answer": answer, "concept": concept})
    return clean


def generate_diagnostic(subject: str, topic: str, level: str = "Beginner") -> list:
    """Generate a 5-question diagnostic with Olostep (4 multiple choice + 1 short answer)."""
    task = (
        f"Create a diagnostic assessment of exactly 5 questions on '{topic}' in the subject "
        f"'{subject}' for a {level} student. Questions 1 to 4 must be multiple choice with "
        "exactly 4 options each. Question 5 must be a short-answer question whose correct "
        "answer is one or two words. The correct_answer of a multiple choice question must be "
        "copied exactly from its options. Each question needs a 'concept' (2 to 4 words) "
        "naming the skill it tests. Cover different concepts and make sure every answer is accurate."
    )
    schema = {"questions": [{
        "question": "question text",
        "type": "multiple_choice or short_answer",
        "options": ["option A", "option B", "option C", "option D"],
        "correct_answer": "the correct option text, or the short answer",
        "concept": "concept being tested",
    }]}

    best = []
    for _ in range(2):
        data = _post("/answers", {"task": task, "json_format": schema})
        result = data.get("result", data)
        try:
            parsed = _extract_json(result)
        except ValueError:
            continue
        items = parsed.get("questions") if isinstance(parsed, dict) else parsed
        questions = _clean_questions(items, topic)[:5]
        if len(questions) > len(best):
            best = questions
        if len(best) == 5:
            break
    if len(best) < 3:
        raise ValueError("Olostep did not return a usable set of questions. Please try again.")
    return best
