from pathlib import Path

import streamlit as st

from utils.styles import CSS

st.set_page_config(page_title="Partners | StudyBuddy", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

from auth.session_manager import init_session
from utils.layout import render_footer, render_page_shell

init_session()
render_page_shell("Partners", "Partners")

LOGO_DIR = Path(__file__).resolve().parent.parent / "assets" / "partners"


def logo(slug):
    """Path of <slug>.png in assets/partners/ or assets/, or None if it isn't there."""
    for folder in (LOGO_DIR, LOGO_DIR.parent):
        path = folder / f"{slug}.png"
        if path.exists():
            return str(path)
    return None


st.markdown(
    "<style>[data-testid='stImage'] img { border-radius: 12px; }</style>",
    unsafe_allow_html=True,
)

# Add a partner here and it appears on the page automatically.
PARTNERS = [
    {
        "name": "Olostep",
        "logo": "olostep",
        "role": "Live web data and answers",
        "status": "Integrated",
        "url": "https://www.olostep.com",
        "summary": (
            "Olostep gives StudyBuddy live web knowledge, so explanations and questions "
            "come from current sources instead of a fixed script."
        ),
        "used_in": [
            ("AI Tutor", "Replies are written for the student's level and style, with the sources listed."),
            ("Diagnostic Assessment", "Five questions on any topic are generated and checked before they are shown."),
            ("Web Research", "Ask the web a question, or turn any page into a clean summary."),
        ],
    },
    {
        "name": "n8n",
        "logo": "n8n",
        "role": "Workflow automation",
        "status": "Integrated",
        "url": "https://n8n.io",
        "summary": (
            "n8n turns a finished assessment into follow-up actions without extra code in the app."
        ),
        "used_in": [
            ("Assessment submitted",
             "StudyBuddy sends the result (score and concepts to revisit) to an n8n workflow "
             "that can notify the student. Calls are limited to one per student per day and capped overall."),
        ],
    },
]

HACKATHON_PARTNERS = [
    ("Crustdata", "crustdata"), ("Bitsbee Ops", "bitsbee-ops"),
    ("Hooks by Bitsbee", "hooks"), ("Bitsbee Tree", "bitsbee-tree"),
    ("Olostep", "olostep"), ("Cyberwave", "cyberwave"),
    ("Keploy", "keploy"), (".xyz", "xyz"),
    ("n8n", "n8n"), ("Homingo Learn", "homingo-learn"),
]

st.markdown("## Our partners")
st.write("The tools that power StudyBuddy, and exactly where each one is used.")

for partner in PARTNERS:
    with st.container(border=True):
        left, right = st.columns([4, 1])
        with left:
            partner_logo = logo(partner["logo"]) if partner.get("logo") else None
            if partner_logo:
                st.image(partner_logo, width=170)
            else:
                st.markdown(f"### {partner['name']}")
            st.caption(partner["role"])
        with right:
            st.markdown(
                f"<div style='text-align:right'><span class='lw-navbar-link' "
                f"style='display:inline-block;font-size:13px;padding:6px 12px'>"
                f"{partner['status']}</span></div>",
                unsafe_allow_html=True,
            )
        st.write(partner["summary"])
        st.markdown("**Where it is used**")
        for place, detail in partner["used_in"]:
            st.markdown(f"- **{place}:** {detail}")
        st.link_button(f"Visit {partner['name']}", partner["url"])

st.markdown("### How the pieces fit together")
flow = [
    ("1. You learn", "Take an assessment, chat with the tutor or research a topic in StudyBuddy."),
    ("2. Olostep researches", "Live web data turns into questions, answers and sources."),
    ("3. StudyBuddy saves", "Results and progress are stored in MongoDB for your plan and history."),
    ("4. n8n follows up", "A finished assessment triggers an automation that can notify you."),
]
for col, (title, text) in zip(st.columns(4), flow):
    col.markdown(
        f"<div class='lw-card' style='min-height:130px'><b>{title}</b><br>"
        f"<span style='color:#A5AAB3'>{text}</span></div>",
        unsafe_allow_html=True,
    )

st.markdown("### Thank you")
st.markdown(
    "<div class='lw-card'>Thank you, <b>Homingo Hackday</b>, for providing free credits "
    "for <b>Olostep</b> and <b>n8n</b>. They made this project possible.</div>",
    unsafe_allow_html=True,
)

st.markdown("### Our hackathon partners")
for row_start in range(0, len(HACKATHON_PARTNERS), 5):
    row = HACKATHON_PARTNERS[row_start:row_start + 5]
    for col, (name, slug) in zip(st.columns(5), row):
        path = logo(slug)
        if path:
            col.image(path, width=110 if slug == "xyz" else 190)
        else:
            col.markdown(
                "<span style='display:inline-block;padding:6px 14px;border:1px solid #34383F;"
                f"border-radius:999px;background:rgba(16,18,21,0.78)'>{name}</span>",
                unsafe_allow_html=True,
            )

render_footer()
