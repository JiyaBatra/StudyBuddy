import streamlit as st
from requests.exceptions import RequestException

from utils.styles import CSS
st.set_page_config(page_title="Web Research", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

from auth.session_manager import init_session
from database.database_operations import get_profile
from utils.layout import render_app_navbar, render_app_sidebar, render_footer
from utils.olostep_client import ask_web, scrape_markdown

init_session()
if not st.session_state.get("authenticated"):
    st.switch_page("app.py")

render_app_sidebar("Web Research")
render_app_navbar("Web Research")
profile = get_profile(st.session_state.user_id) or {}

st.markdown("### Web Research")
st.caption("Get explanations backed by live web sources, tuned to your level.")

tab_ask, tab_page = st.tabs(["Ask the web", "Summarise a page"])

with tab_ask:
    with st.container(border=True):
        question = st.text_input("What do you want to learn?",
                                 placeholder="e.g. How does backpropagation work?")
        c1, c2 = st.columns(2)
        level = c1.text_input("Level", value=profile.get("learning_level", "Beginner"))
        style = c2.text_input("Style", value=profile.get("explanation_style", "Simple"))
        go = st.button("Search", type="primary", use_container_width=True)

    if go and question.strip():
        task = (f"Explain '{question.strip()}' for a {level} student in a "
                f"{style} style. Be accurate and cite sources.")
        try:
            with st.spinner("Searching the web..."):
                result = ask_web(task)
            with st.container(border=True):
                st.markdown(result["answer"] if isinstance(result["answer"], str)
                            else str(result["answer"]))
            if result["sources"]:
                with st.expander(f"Sources ({len(result['sources'])})"):
                    for s in result["sources"]:
                        st.markdown(f"- {s}")
        except (RequestException, RuntimeError) as exc:
            st.error(f"Olostep request failed: {exc}")

with tab_page:
    with st.container(border=True):
        url = st.text_input("Page URL", placeholder="https://...")
        if st.button("Fetch content", type="primary", key="scrape_btn"):
            try:
                with st.spinner("Reading page..."):
                    md = scrape_markdown(url.strip())
                st.markdown(md[:6000] or "No content found.")
            except (RequestException, RuntimeError) as exc:
                st.error(f"Olostep request failed: {exc}")

render_footer()
