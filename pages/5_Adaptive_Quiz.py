
import streamlit as st
from requests.exceptions import RequestException

from utils.styles import CSS

st.set_page_config(
    page_title="Adaptive Quiz",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(CSS, unsafe_allow_html=True)

from auth.session_manager import init_session
from database.database_operations import (
    get_profile,
    save_quiz,
    save_topic_progress,
)
from core.adaptive_learning import next_difficulty
from utils.olostep_client import generate_adaptive_quiz
from utils.layout import (
    render_app_navbar,
    render_app_sidebar,
    render_footer,
)

init_session()

if not st.session_state.authenticated:
    st.switch_page("app.py")

render_app_sidebar("Adaptive Quiz")
render_app_navbar("Adaptive Quiz")

profile = get_profile(st.session_state.user_id) or {}

topic = st.session_state.get(
    "selected_topic",
    profile.get("preferred_subject", "Foundations")
)

subject = profile.get("preferred_subject", "General")

st.subheader("Adaptive Quiz")


if "quiz_result" not in st.session_state:

    if "quiz_questions" not in st.session_state:

        difficulty = next_difficulty([])

        try:
            with st.spinner(
                "Olostep is preparing your adaptive quiz..."
            ):
                questions = generate_adaptive_quiz(
                    subject=subject,
                    topic=topic,
                    difficulty=difficulty,
                    count=5
                )

        except (RequestException, RuntimeError, ValueError) as exc:

            st.error(f"Could not generate quiz questions: {exc}")

            if st.button("Retry", type="primary"):
                st.rerun()

            render_footer()
            st.stop()

        st.session_state.quiz_questions = questions
        st.session_state.quiz_answers = [None] * len(questions)
        st.session_state.quiz_correct_history = []
        st.session_state.quiz_difficulty = difficulty
        st.session_state.quiz_index = 0

    questions = st.session_state.quiz_questions
    index = st.session_state.get("quiz_index", 0)

    st.progress((index + 1) / len(questions))

    st.caption(
        f"Difficulty: {st.session_state.quiz_difficulty}"
    )

    question = questions[index]

    answer = st.radio(
        question["question"],
        question["options"],
        index=None,
        key=f"quiz_{index}"
    )

    if answer:
        st.session_state.quiz_answers[index] = answer

    if st.button("Submit answer", type="primary"):

        if not answer:
            st.error("Select an answer.")

        else:

            correct = answer == question["answer"]

            st.session_state.quiz_correct_history.append(correct)

            if correct:
                st.success("Correct.")
            else:
                st.error(
                    f"Incorrect. The correct answer is "
                    f"{question['answer']}."
                )

            if index + 1 < len(questions):

                st.session_state.quiz_index = index + 1
                st.rerun()

            else:

                correct_count = sum(
                    st.session_state.quiz_correct_history
                )

                incorrect_count = len(questions) - correct_count

                accuracy = round(
                    correct_count / len(questions) * 100,
                    1
                )

                weak_concepts = [
                    item["concept"]
                    for item, submitted in zip(
                        questions,
                        st.session_state.quiz_answers
                    )
                    if submitted != item["answer"]
                ]

                save_quiz({
                    "user_id": st.session_state.user_id,
                    "topic": topic,
                    "questions": questions,
                    "answers": st.session_state.quiz_answers,
                    "correct_count": correct_count,
                    "incorrect_count": incorrect_count,
                    "accuracy": accuracy,
                    "difficulty": st.session_state.quiz_difficulty
                })

                save_topic_progress(
                    st.session_state.user_id,
                    subject,
                    topic,
                    accuracy,
                    1
                )

                st.session_state.quiz_result = {
                    "accuracy": accuracy,
                    "correct": correct_count,
                    "incorrect": incorrect_count,
                    "weak": weak_concepts
                }

                st.rerun()

else:

    result = st.session_state.quiz_result

    with st.container(border=True):

        st.metric(
            "Final score",
            f"{result['accuracy']}%"
        )

        st.write(
            f"Correct: {result['correct']} | "
            f"Incorrect: {result['incorrect']}"
        )

        weak = sorted(set(result["weak"]))

        st.write(
            "Concepts requiring revision: "
            + (", ".join(weak) if weak else "None recorded")
        )

    if st.button("Retest", type="primary"):

        for key in [
            "quiz_result",
            "quiz_questions",
            "quiz_answers",
            "quiz_correct_history",
            "quiz_difficulty",
            "quiz_index"
        ]:
            st.session_state.pop(key, None)

        st.rerun()


render_footer()
