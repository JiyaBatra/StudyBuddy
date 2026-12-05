import streamlit as st
from requests.exceptions import RequestException

from utils.styles import CSS

st.set_page_config(
    page_title="Diagnostic Assessment",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(CSS, unsafe_allow_html=True)

from auth.session_manager import init_session
from database.database_operations import (
    get_profile,
    save_assessment,
    save_topic_progress,
    save_learning_plan,
)
from core.assessment_engine import evaluate
from core.learning_plan import build_learning_plan
from utils.olostep_client import generate_diagnostic
from utils.constants import SUBJECTS
from utils.layout import (
    render_app_navbar,
    render_app_sidebar,
    render_footer,
)
from utils.n8n_client import trigger_n8n


# Initialize session
init_session()

if not st.session_state.authenticated:
    st.switch_page("app.py")

# Render navigation
render_app_sidebar("Assessments")
render_app_navbar("Diagnostic Assessment")

profile = get_profile(st.session_state.user_id) or {}

st.subheader("Diagnostic Assessment")


# --------------------------------------------------
# STEP 1: Generate diagnostic questions
# --------------------------------------------------

if "diag_questions" not in st.session_state:

    # Show the previous assessment result
    last = st.session_state.get("assessment_result")

    if last:
        with st.container(border=True):
            st.markdown("#### Last Assessment Result")

            st.metric("Score", f"{last['score']}%")

            r1, r2 = st.columns(2)

            r1.write("**Strong Concepts**")
            r1.write(", ".join(last["strong_concepts"]) or "None yet")

            r2.write("**Needs Practice**")
            r2.write(", ".join(last["weak_concepts"]) or "None, great job")

    with st.container(border=True):

        st.markdown("#### Start a New Diagnostic")

        preferred = profile.get("preferred_subject", SUBJECTS[0])

        default_index = (
            SUBJECTS.index(preferred)
            if preferred in SUBJECTS
            else 0
        )

        c1, c2 = st.columns(2)

        subject = c1.selectbox(
            "Subject",
            SUBJECTS,
            index=default_index
        )

        topic = c2.text_input(
            "Topic",
            value="Foundations"
        )

        if st.button(
            "Generate Five Questions",
            type="primary",
            use_container_width=True
        ):

            try:
                with st.spinner(
                    "Researching the topic and preparing your diagnostic..."
                ):
                    questions = generate_diagnostic(
                        subject,
                        topic,
                        profile.get("learning_level", "Beginner")
                    )

            except (RequestException, RuntimeError, ValueError) as exc:
                st.error(f"Could not generate assessment: {exc}")

            else:
                st.session_state.diag_questions = questions
                st.session_state.diag_subject = subject
                st.session_state.diag_topic = topic
                st.session_state.diag_answers = [""] * len(questions)
                st.session_state.diag_index = 0

                st.rerun()


# --------------------------------------------------
# STEP 2: Display and answer questions
# --------------------------------------------------

else:

    questions = st.session_state.diag_questions

    if "diag_index" not in st.session_state:
        st.session_state.diag_index = 0

    index = st.session_state.diag_index

    st.progress((index + 1) / len(questions))

    st.caption(f"Question {index + 1} of {len(questions)}")

    q = questions[index]

    with st.container(border=True):

        st.markdown(f"**{q['question']}**")

        if q["type"] == "multiple_choice":

            answer = st.radio(
                "Select one answer",
                q["options"],
                index=None,
                key=f"diag_answer_{index}"
            )

            if answer:
                st.session_state.diag_answers[index] = answer

        else:

            answer = st.text_input(
                "Your answer",
                key=f"diag_answer_{index}",
                value=st.session_state.diag_answers[index]
            )

            st.session_state.diag_answers[index] = answer

    # Navigation buttons
    c1, c2, c3 = st.columns(3)

    with c1:
        if index > 0 and st.button(
            "Previous",
            use_container_width=True
        ):
            st.session_state.diag_index -= 1
            st.rerun()

    with c2:
        if index < len(questions) - 1 and st.button(
            "Next",
            use_container_width=True
        ):
            st.session_state.diag_index += 1
            st.rerun()

    with c3:

        if st.button(
            "Submit Assessment",
            type="primary",
            use_container_width=True
        ):

            # Evaluate answers
            result = evaluate(
                questions,
                st.session_state.diag_answers
            )

            record = {
                "subject": st.session_state.diag_subject,
                "topic": st.session_state.diag_topic,
                "questions": questions,
                "submitted_answers": st.session_state.diag_answers,
                "score": result["score"],
                "weak_concepts": result["weak_concepts"],
                "strong_concepts": result["strong_concepts"],
            }

            # Save assessment
            save_assessment({
                **record,
                "user_id": st.session_state.user_id
            })

            # Save topic progress
            save_topic_progress(
                st.session_state.user_id,
                record["subject"],
                record["topic"],
                result["score"],
                1
            )

            # Generate and save learning plan
            plan = build_learning_plan(
                record["subject"],
                result["weak_concepts"],
                result["strong_concepts"]
            )

            save_learning_plan(
                st.session_state.user_id,
                plan
            )

            # Trigger n8n automation
            if trigger_n8n("assessment_completed", {
                "user_id": st.session_state.user_id,
                "name": st.session_state.user["full_name"],
                "email": st.session_state.user["email"],
                "subject": record["subject"],
                "topic": record["topic"],
                "score": result["score"],
                "weak_concepts": result["weak_concepts"],
                "strong_concepts": result["strong_concepts"],
            }):
                st.toast("Your result was sent to the n8n automation.")

            # Save result in session
            st.session_state.assessment_result = result

            del st.session_state.diag_questions

            st.session_state.diag_index = 0

            st.success(
                "Assessment submitted. Your learning plan has been created."
            )


# --------------------------------------------------
# STEP 3: Footer
# --------------------------------------------------

render_footer()
