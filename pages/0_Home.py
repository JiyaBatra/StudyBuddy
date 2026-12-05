import streamlit as st

from utils.styles import CSS

st.set_page_config(page_title="StudyBuddy | Learn smarter", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

from auth.session_manager import init_session
from utils.layout import PARTNERS_PAGE, render_footer, render_page_shell

init_session()
render_page_shell("Home", "Home")

MUTED = "color:#A5AAB3;"


def card(title, text, min_height=150):
    return (
        f"<div class='lw-card' style='min-height:{min_height}px'>"
        f"<b>{title}</b><br><span style='{MUTED}'>{text}</span></div>"
    )


# ---------- Hero ----------
st.markdown(
    "<div class='lw-hero'>"
    "<h1>Learn smarter, one concept at a time.</h1>"
    "<p style='color:#C9CDD4;font-size:1.1rem;max-width:660px;margin-top:14px'>"
    "StudyBuddy finds the gaps in what you know, builds a focused study plan, and teaches "
    "with a tutor that explains things your way, backed by live web sources."
    "</p></div>",
    unsafe_allow_html=True,
)

cta1, cta2, _ = st.columns([1, 1, 2])
if st.session_state.get("authenticated"):
    if cta1.button("Open dashboard", type="primary", use_container_width=True):
        st.switch_page("pages/1_Dashboard.py")
else:
    if cta1.button("Get started", type="primary", use_container_width=True):
        st.switch_page("app.py")
if PARTNERS_PAGE and cta2.button("Meet our partners", use_container_width=True):
    st.switch_page(PARTNERS_PAGE)

# ---------- The idea ----------
st.markdown("### The idea")
st.write(
    "Students often know *what* they need to study, but not *where to start*. "
    "StudyBuddy turns your goals, preferences and assessment results into a practical next step, "
    "then helps you learn, practise and see your progress."
)

# ---------- How it works ----------
st.markdown("### How it works")
steps = [
    ("1. Tell us your goal", "Pick a subject, your level and how you like things explained."),
    ("2. Find your gaps", "A short diagnostic shows what you know and what to revisit."),
    ("3. Follow your plan", "Weak concepts become revision steps, strong ones become practice."),
    ("4. Learn and track", "Ask the tutor, take quizzes and watch your progress grow."),
]
for col, (title, text) in zip(st.columns(4), steps):
    col.markdown(card(title, text, 130), unsafe_allow_html=True)

# ---------- Features ----------
st.markdown("### What you get")
features = [
    ("Diagnostic assessment", "Five questions on any topic, generated for your level, show your strengths and gaps."),
    ("Personal learning plan", "A study plan with time estimates, built from your assessment results."),
    ("AI tutor with sources", "Explanations that match your style, grounded in live web sources you can open."),
    ("Adaptive quizzes", "Practise at the right difficulty and see which concepts to review."),
    ("Web research", "Ask the web a question or summarise any page, tuned to your level."),
    ("Progress and history", "Results, topic mastery and learning history in one place."),
]
for row in (features[:3], features[3:]):
    for col, (title, text) in zip(st.columns(3), row):
        col.markdown(card(title, text), unsafe_allow_html=True)

# ---------- Built with ----------
st.markdown("### Built with")
st.markdown(
    "<div class='lw-card'>"
    "<b>Streamlit</b> and <b>MongoDB</b> for the app and your learning data, "
    "<b>Olostep</b> for live web answers and generated questions, and "
    "<b>n8n</b> for workflow automation."
    "</div>",
    unsafe_allow_html=True,
)
if PARTNERS_PAGE and st.button("See how we use our partners"):
    st.switch_page(PARTNERS_PAGE)

render_footer()
