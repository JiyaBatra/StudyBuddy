import json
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
