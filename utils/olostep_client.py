
import json
import re
import os

import requests
import streamlit as st

BASE_URL = "https://api.olostep.com/v1"


# ---------------------------------------------------------------------------
# API CONFIGURATION
# ---------------------------------------------------------------------------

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
    response = requests.post(
        f"{BASE_URL}{path}",
        json=payload,
        headers={
            "Authorization": f"Bearer {_api_key()}",
            "Content-Type": "application/json",
        },
        timeout=timeout,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Invalid response received from Olostep.")

    return data


def _get_result(data: dict) -> dict:
    result = data.get("result", data)
    return result if isinstance(result, dict) else {}


# ---------------------------------------------------------------------------
# RESPONSE EXTRACTION
# ---------------------------------------------------------------------------

def _extract_answer(result: dict) -> str:
    """Normalize Olostep answer responses into readable text."""

    raw = result.get("answer") or result.get("json_content") or ""

    if isinstance(raw, str):
        stripped = raw.strip()

        if stripped.startswith("{") or stripped.startswith("["):
            try:
                raw = json.loads(stripped)
            except ValueError:
                return raw

        else:
            return raw

    if isinstance(raw, dict):
        if isinstance(raw.get("answer"), str):
            return raw["answer"]

        return "\n\n".join(str(value) for value in raw.values())

    if isinstance(raw, list):
        return json.dumps(raw, ensure_ascii=False)

    return str(raw)


def _extract_json(result: dict):
    """Extract JSON from Olostep responses, including Markdown code fences."""

    if not isinstance(result, dict):
        raise ValueError("Invalid Olostep result.")

    raw = result.get("json_content") or result.get("answer") or ""

    if isinstance(raw, (dict, list)):
        return raw

    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Empty JSON response from Olostep.")

    cleaned = raw.strip()

    # Remove Markdown code fences.
    cleaned = re.sub(
        r"^\s*```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(r"\s*```\s*$", "", cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt to extract JSON embedded inside additional text.
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end == -1 or end <= start:
            raise ValueError("Could not extract valid JSON from Olostep.")

        try:
            return json.loads(cleaned[start:end + 1])
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid JSON returned by Olostep.") from exc


# ---------------------------------------------------------------------------
# SOURCE CLEANING
# ---------------------------------------------------------------------------

def _clean_sources(sources) -> list:
    cleaned = []

    for source in sources or []:
        if isinstance(source, str):
            cleaned.append({
                "title": source,
                "url": source
            })

        elif isinstance(source, dict):
            url = source.get("url") or source.get("link") or ""

            cleaned.append({
                "title": source.get("title") or url,
                "url": url
            })

    return cleaned


# ---------------------------------------------------------------------------
# WEB ANSWER
# ---------------------------------------------------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def ask_web(task: str) -> dict:
    """Generate a web-grounded answer with sources."""

    data = _post("/answers", {"task": task})
    result = _get_result(data)

    return {
        "answer": _extract_answer(result),
        "sources": _clean_sources(result.get("sources")),
        "raw": data,
    }


# ---------------------------------------------------------------------------
# WEB SCRAPING
# ---------------------------------------------------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def scrape_markdown(url: str) -> str:
    """Scrape a webpage and return Markdown content."""

    data = _post(
        "/scrapes",
        {
            "url_to_scrape": url,
            "formats": ["markdown"],
        }
    )

    result = _get_result(data)

    return result.get("markdown_content", "")


# ---------------------------------------------------------------------------
# AI TUTOR
# ---------------------------------------------------------------------------

def tutor_answer(
    profile: dict,
    topic: str,
    mistakes: list,
    question: str,
    history: list
) -> dict:
    """Generate contextual tutor responses using Olostep."""

    profile = profile or {}
    history = history or []
    mistakes = mistakes or []

    recent = []

    for message in history[-6:]:
        who = "Student" if message["role"] == "user" else "Tutor"

        recent.append(
            f"{who}: {message['content'][:600]}"
        )

    conversation = "\n".join(recent) or "(This is the first message.)"

    weak_concepts = (
        ", ".join(mistakes)
        if mistakes
        else "None recorded"
    )

    task = (
        "You are StudyBuddy's AI tutor. "
        "Use reliable web sources so the answer is accurate.\n\n"
        f"Topic: {topic}\n"
        f"Student level: {profile.get('learning_level', 'Beginner')}\n"
        f"Explanation style: {profile.get('explanation_style', 'Simple')}\n"
        f"Previously difficult concepts: {weak_concepts}\n\n"
        f"Conversation history:\n{conversation}\n\n"
        f"Student's new question: {question}\n\n"
        "Reply in clear Markdown. Start with a direct answer, "
        "follow with a step-by-step explanation and a small example. "
        "Match the student's learning level. "
        "End with one quick question to check understanding."
    )

    data = _post(
        "/answers",
        {
            "task": task,
            "json_format": {
                "answer": "The complete tutor reply in Markdown"
            },
        }
    )

    result = _get_result(data)

    return {
        "answer": (
            _extract_answer(result)
            or "I couldn't find an answer. Try rephrasing your question."
        ),
        "sources": _clean_sources(result.get("sources")),
    }


# ---------------------------------------------------------------------------
# QUESTION VALIDATION HELPERS
# ---------------------------------------------------------------------------

def _normalize_answer(options: list, answer: str):
    """Match an answer against an option without case sensitivity."""

    answer = str(answer or "").strip()

    for option in options:
        if option.casefold() == answer.casefold():
            return option

    return None


def _clean_adaptive_questions(items, topic: str) -> list:
    """Validate and normalize adaptive multiple-choice questions."""

    cleaned = []

    if not isinstance(items, list):
        return cleaned

    for item in items:

        if not isinstance(item, dict):
            continue

        question = str(item.get("question") or "").strip()

        raw_options = item.get("options")

        answer = str(
            item.get("answer")
            or item.get("correct_answer")
            or ""
        ).strip()

        concept = str(
            item.get("concept") or topic
        ).strip()

        if not question or not isinstance(raw_options, list):
            continue

        if len(raw_options) != 4:
            continue

        options = [
            str(option).strip()
            for option in raw_options
        ]

        if any(not option for option in options):
            continue

        # Exactly four distinct options.
        if len({option.casefold() for option in options}) != 4:
            continue

        correct_answer = _normalize_answer(options, answer)

        if not correct_answer:
            continue

        cleaned.append({
            "question": question,
            "options": options,
            "answer": correct_answer,
            "concept": concept or topic,
        })

    return cleaned


# ---------------------------------------------------------------------------
# ADAPTIVE QUIZ GENERATOR
# ---------------------------------------------------------------------------

def generate_adaptive_quiz(
    subject: str,
    topic: str,
    difficulty: str = "Easy",
    count: int = 5
) -> list:
    """
    Generate validated adaptive multiple-choice questions using Olostep.

    Each question contains:
    - question
    - options
    - answer
    - concept
    """

    if count < 1:
        raise ValueError("Question count must be at least 1.")

    if not subject.strip() or not topic.strip():
        raise ValueError("Subject and topic are required.")

    task = (
        f"Create exactly {count} {difficulty.lower()}-difficulty "
        f"multiple-choice questions for '{subject}' "
        f"about '{topic}'.\n\n"

        "STRICT REQUIREMENTS:\n"
        "1. Generate exactly the requested number of questions.\n"
        "2. Each question must have exactly four distinct options.\n"
        "3. Each question must have exactly one correct answer.\n"
        "4. The answer must exactly match one of the four options.\n"
        "5. Include a short concept label for every question.\n"
        "6. Questions must be factually accurate and unambiguous.\n"
        "7. Avoid duplicate questions.\n"
        "8. Return only structured JSON."
    )

    schema = {
        "questions": [{
            "question": "Question text",
            "options": [
                "Option A",
                "Option B",
                "Option C",
                "Option D"
            ],
            "answer": "Exact correct option",
            "concept": "Concept being tested"
        }]
    }

    best = []

    for attempt in range(2):

        data = _post(
            "/answers",
            {
                "task": task,
                "json_format": schema,
            }
        )

        result = _get_result(data)

        try:
            parsed = _extract_json(result)

        except (ValueError, TypeError):
            continue

        items = (
            parsed.get("questions", [])
            if isinstance(parsed, dict)
            else parsed
        )

        cleaned = _clean_adaptive_questions(items, topic)

        if len(cleaned) > len(best):
            best = cleaned

        if len(best) >= count:
            return best[:count]

    raise ValueError(
        f"Olostep could not generate {count} valid adaptive quiz "
        "questions after two attempts. Please try again."
    )


# ---------------------------------------------------------------------------
# DIAGNOSTIC QUESTION VALIDATION
# ---------------------------------------------------------------------------

def _clean_questions(items, topic: str) -> list:
    """Validate diagnostic assessment questions."""

    clean = []

    if not isinstance(items, list):
        return clean

    for question_data in items:

        if not isinstance(question_data, dict):
            continue

        question = str(
            question_data.get("question") or ""
        ).strip()

        answer = str(
            question_data.get("correct_answer")
            or question_data.get("answer")
            or ""
        ).strip()

        concept = str(
            question_data.get("concept") or topic
        ).strip()

        if not question or not answer:
            continue

        question_type = question_data.get(
            "type",
            "multiple_choice"
        )

        if question_type == "multiple_choice":

            raw_options = question_data.get("options")

            if not isinstance(raw_options, list):
                continue

            options = [
                str(option).strip()
                for option in raw_options
                if str(option).strip()
            ]

            if len(options) != 4:
                continue

            if len({option.casefold() for option in options}) != 4:
                continue

            matching_answer = _normalize_answer(options, answer)

            if not matching_answer:
                continue

            clean.append({
                "question": question,
                "type": "multiple_choice",
                "options": options,
                "correct_answer": matching_answer,
                "answer": matching_answer,
                "concept": concept or topic,
            })

        elif question_type == "short_answer":

            clean.append({
                "question": question,
                "type": "short_answer",
                "correct_answer": answer,
                "answer": answer,
                "concept": concept or topic,
            })

    return clean


# ---------------------------------------------------------------------------
# DIAGNOSTIC ASSESSMENT GENERATOR
# ---------------------------------------------------------------------------

def generate_diagnostic(
    subject: str,
    topic: str,
    level: str = "Beginner"
) -> list:
    """
    Generate a diagnostic assessment.

    Expected structure:
    - Questions 1-4: Multiple choice
    - Question 5: Short answer
    """

    if not subject.strip() or not topic.strip():
        raise ValueError("Subject and topic are required.")

    task = (
        f"Create exactly 5 diagnostic assessment questions "
        f"on '{topic}' in '{subject}' for a {level} student.\n\n"

        "STRICT REQUIREMENTS:\n"
        "1. Questions 1 to 4 must be multiple-choice questions.\n"
        "2. Every multiple-choice question must have exactly four "
        "distinct options.\n"
        "3. The correct_answer must exactly match one option.\n"
        "4. Question 5 must be a short-answer question.\n"
        "5. The short-answer correct answer must be one or two words.\n"
        "6. Every question must include a concept label of 2-4 words.\n"
        "7. Cover different concepts.\n"
        "8. Ensure factual accuracy and avoid ambiguity.\n"
        "9. Return only structured JSON."
    )

    schema = {
        "questions": [
            {
                "question": "Question text",
                "type": "multiple_choice",
                "options": [
                    "Option A",
                    "Option B",
                    "Option C",
                    "Option D"
                ],
                "correct_answer": "Exact correct option",
                "concept": "Concept being tested"
            },
            {
                "question": "Short-answer question",
                "type": "short_answer",
                "correct_answer": "One or two words",
                "concept": "Concept being tested"
            }
        ]
    }

    best = []

    for attempt in range(2):

        data = _post(
            "/answers",
            {
                "task": task,
                "json_format": schema,
            }
        )

        result = _get_result(data)

        try:
            parsed = _extract_json(result)

        except (ValueError, TypeError):
            continue

        items = (
            parsed.get("questions", [])
            if isinstance(parsed, dict)
            else parsed
        )

        questions = _clean_questions(items, topic)

        # Diagnostic assessment must contain 4 MCQs + 1 short answer.
        valid_structure = (
            len(questions) == 5
            and all(
                q["type"] == "multiple_choice"
                for q in questions[:4]
            )
            and questions[4]["type"] == "short_answer"
            and len(questions[4]["correct_answer"].split()) <= 2
        )

        if valid_structure:
            return questions

        if len(questions) > len(best):
            best = questions

    raise ValueError(
        "Olostep could not generate a valid diagnostic assessment "
        "with four MCQs and one short-answer question. Please try again."
    )
