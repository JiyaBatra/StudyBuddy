import uuid

import streamlit as st
from requests.exceptions import RequestException

from utils.styles import CSS

st.set_page_config(page_title="AI Tutor", layout="wide", initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

from auth.session_manager import init_session
from database.database_operations import get_profile, get_assessments, save_conversation
from utils.olostep_client import tutor_answer
from utils.layout import render_app_navbar, render_app_sidebar, render_footer

init_session()
if not st.session_state.authenticated:
    st.switch_page("app.py")
render_app_sidebar("AI Tutor")
render_app_navbar("AI Tutor")

profile = get_profile(st.session_state.user_id) or {}
assessments = get_assessments(st.session_state.user_id)
mistakes = assessments[0].get("weak_concepts", []) if assessments else []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

topic = st.session_state.get("selected_topic", profile.get("preferred_subject", "General learning"))


def render_sources(sources):
    if not sources:
        return
    with st.expander(f"Sources ({len(sources)})"):
        for s in sources:
            if s.get("url"):
                st.markdown(f"- [{s.get('title') or s['url']}]({s['url']})")
            else:
                st.markdown(f"- {s.get('title')}")


def queue_prompt(text):
    st.session_state.pending_prompt = text


left, main = st.columns([1, 3])

# ---------- Left: learning context ----------
with left:
    with st.container(border=True):
        st.subheader("Learning context")
        st.write(f"**Topic:** {topic}")
        st.write(f"**Level:** {profile.get('learning_level', 'Not set')}")
        st.write(f"**Style:** {profile.get('explanation_style', 'Not set')}")
        if assessments:
            st.write(f"**Understanding:** {assessments[0].get('score')}% diagnostic")
        else:
            st.write("**Understanding:** Not yet measured")
        if mistakes:
            st.write("**Previous mistakes:** " + ", ".join(mistakes))
        if st.button("New conversation", use_container_width=True):
            st.session_state.conversation_id = str(uuid.uuid4())
            st.session_state.messages = []
            st.rerun()

# ---------- Right: chat ----------
with main:
    st.subheader(topic)
    chat_box = st.container(height=520, border=True)
    typed = st.chat_input("Ask your tutor anything...")
    prompt = typed or st.session_state.pop("pending_prompt", None)

    with chat_box:
        if not st.session_state.messages and not prompt:
            with st.chat_message("assistant"):
                st.markdown(
                    f"Hi {profile.get('student_name', 'there')}! I'm your tutor for **{topic}**. "
                    "Ask me anything, or pick a starter below."
                )
            starters = [
                f"Explain {topic} in simple words",
                f"Give me a quick example of {topic}",
                f"Quiz me on {topic}",
            ]
            cols = st.columns(len(starters))
            for col, text in zip(cols, starters):
                col.button(text, key=f"starter_{text}", on_click=queue_prompt,
                           args=(text,), use_container_width=True)

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                render_sources(msg.get("sources"))

        if prompt:
            history = list(st.session_state.messages)
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                try:
                    with st.spinner("Searching the web and preparing your explanation..."):
                        reply = tutor_answer(profile, topic, mistakes, prompt, history)
                except (RequestException, RuntimeError) as exc:
                    st.error(f"Your tutor could not respond: {exc}")
                    st.session_state.messages.pop()
                else:
                    st.markdown(reply["answer"])
                    render_sources(reply["sources"])
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": reply["answer"],
                        "sources": reply["sources"],
                    })
                    save_conversation(st.session_state.user_id, st.session_state.conversation_id,
                                      topic, st.session_state.messages)

render_footer()
