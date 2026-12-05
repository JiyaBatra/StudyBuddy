
def generate_adaptive_quiz(
    subject: str,
    topic: str,
    difficulty: str = "Easy",
    count: int = 5
) -> list:
    """Generate validated multiple-choice quiz questions using Olostep."""

    task = (
        f"Create exactly {count} {difficulty.lower()}-difficulty "
        f"multiple-choice questions for '{subject}' about '{topic}'. "
        "Each question must have exactly four distinct options and "
        "exactly one correct answer. The answer must match one option "
        "exactly. Include a short concept label for each question. "
        "Make questions factually accurate and unambiguous."
    )

    schema = {
        "questions": [{
            "question": "Question text",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "answer": "Exact correct option",
            "concept": "Concept being tested"
        }]
    }

    best = []

    for _ in range(2):
        data = _post(
            "/answers",
            {
                "task": task,
                "json_format": schema
            }
        )

        result = data.get("result", data)

        try:
            parsed = _extract_json(result)
        except (ValueError, TypeError):
            continue

        items = (
            parsed.get("questions", [])
            if isinstance(parsed, dict)
            else parsed
        )

        cleaned = []

        if not isinstance(items, list):
            continue

        for item in items:
            if not isinstance(item, dict):
                continue

            question = str(item.get("question") or "").strip()
            options = item.get("options")
            answer = str(
                item.get("answer") or item.get("correct_answer") or ""
            ).strip()
            concept = str(item.get("concept") or topic).strip()

            if not question or not isinstance(options, list):
                continue

            if len(options) != 4:
                continue

            options = [str(option).strip() for option in options]

            if any(not option for option in options):
                continue

            if len({option.casefold() for option in options}) != 4:
                continue

            matching_answer = next(
                (
                    option for option in options
                    if option.casefold() == answer.casefold()
                ),
                None
            )

            if not matching_answer:
                continue

            cleaned.append({
                "question": question,
                "options": options,
                "answer": matching_answer,
                "concept": concept or topic
            })

        if len(cleaned) > len(best):
            best = cleaned

        if len(best) >= count:
            return best[:count]

    raise ValueError(
        "Olostep could not generate five valid quiz questions. "
        "Please try again."
    )
