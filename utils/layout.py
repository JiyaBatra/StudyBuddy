import html
from pathlib import Path

import streamlit as st


def _find_page(*names):
    """First page file that really exists in pages/, so a renamed file can't break links."""
    pages = Path(__file__).resolve().parent.parent / "pages"
    for name in names:
        if (pages / name).exists():
            return f"pages/{name}"
    return None


PARTNERS_PAGE = _find_page("10_Partners.py", "10_Partner.py")
PARTNERS_URL = (
    "/" + PARTNERS_PAGE.rsplit("/", 1)[-1].removesuffix(".py").split("_", 1)[-1]
    if PARTNERS_PAGE else "/"
)

APP_PAGES = [
    ("Dashboard", "pages/1_Dashboard.py"),
    ("AI Tutor", "pages/2_AI_Tutor.py"),
    ("Web Research", "pages/2_Web_Research.py"),
    ("Assessments", "pages/3_Assessment.py"),
    ("Learning Plan", "pages/4_Learning_Plan.py"),
    ("Adaptive Quiz", "pages/5_Adaptive_Quiz.py"),
    ("Results", "pages/6_Results.py"),
    ("Progress", "pages/7_Progress.py"),
    ("Learning History", "pages/8_Learning_History.py"),
    ("Profile & Settings", "pages/9_Profile.py"),
]

# Pages anyone can open, signed in or not
PUBLIC_PAGES = [("Home", "pages/0_Home.py")]
if PARTNERS_PAGE:
    PUBLIC_PAGES.append(("Partners", PARTNERS_PAGE))

PUBLIC_CSS = """
<style>
.lw-navbar-links { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.lw-navbar-plain {
  color: var(--ink) !important;
  font-weight: 600;
  opacity: 0.85;
  text-decoration: none !important;
}
.lw-navbar-plain:hover { opacity: 1; }
</style>
"""

SIDEBAR_COMPACT_CSS = """
<style>
/* Keep the app exactly one screen tall so the sidebar scrolls instead of being cut off */
[data-testid="stAppViewContainer"] { height: 100vh !important; height: 100dvh !important; }
[data-testid="stSidebarUserContent"] { padding-top: 0.5rem !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.4rem; }
[data-testid="stSidebar"] .stButton > button {
  min-height: 36px;
  padding-top: 4px;
  padding-bottom: 4px;
}
[data-testid="stSidebar"] .lw-sidebar-label { margin-top: 4px; }
</style>
"""

HIDE_SIDEBAR_CSS = """
<style>
[data-testid="stSidebar"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapseButton"] { display: none !important; }
</style>
"""


def render_public_navbar(signin_href="#login"):
    partners_link = (
        f"<a class='lw-navbar-plain' href='{PARTNERS_URL}'>Partners</a>" if PARTNERS_PAGE else ""
    )
    st.markdown(
        PUBLIC_CSS
        + "<div class='lw-navbar lw-public-navbar'>"
        "<a class='lw-navbar-brand' href='/'>StudyBuddy</a>"
        "<div class='lw-navbar-links'>"
        "<a class='lw-navbar-plain' href='/Home'>Home</a>"
        f"{partners_link}"
        f"<a class='lw-navbar-link' href='{html.escape(signin_href, quote=True)}'>Sign In</a>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def render_page_shell(active_page, title):
    """Chrome for pages that work signed in or signed out (Home, Partners)."""
    if st.session_state.get("authenticated"):
        render_app_sidebar(active_page)
        render_app_navbar(title)
    else:
        st.markdown(HIDE_SIDEBAR_CSS, unsafe_allow_html=True)
        render_public_navbar("/")


def render_background_video():
    st.markdown(
        "<div class='lw-video-layer' aria-hidden='true'>"
        "<video autoplay muted loop playsinline preload='metadata'>"
        "<source src='/app/static/bg-vdo.mp4' type='video/mp4'>"
        "</video><div class='lw-video-shade'></div></div>",
        unsafe_allow_html=True,
    )


def render_app_navbar(page_title):
    with st.container(key="lw-app-navbar"):
        brand, title, action = st.columns([1.2, 1.8, 0.8])
        with brand:
            st.markdown("<div class='lw-navbar-brand'>StudyBuddy</div>", unsafe_allow_html=True)
        with title:
            st.markdown(
                f"<div class='lw-navbar-title'>{html.escape(page_title)}</div>",
                unsafe_allow_html=True,
            )
        with action:
            if st.button("Log out", key="learnwise_top_logout"):
                _logout_and_redirect()


def _logout_and_redirect():
    from auth.session_manager import logout

    logout()
    st.switch_page("app.py")


def render_app_sidebar(active_page=None):
    st.sidebar.markdown(SIDEBAR_COMPACT_CSS, unsafe_allow_html=True)
    st.sidebar.markdown("<div class='lw-wordmark'>StudyBuddy</div>", unsafe_allow_html=True)
    st.sidebar.markdown("<div class='lw-sidebar-label'>LEARNING</div>", unsafe_allow_html=True)
    for label, page in APP_PAGES:
        if st.sidebar.button(
            label,
            type="primary" if label == active_page else "secondary",
            use_container_width=True,
            key=f"sidebar_{page.rsplit('/', 1)[-1].replace('.py', '')}",
        ):
            st.switch_page(page)
    st.sidebar.markdown("<div class='lw-sidebar-label'>ABOUT</div>", unsafe_allow_html=True)
    for label, page in PUBLIC_PAGES:
        if st.sidebar.button(
            label,
            type="primary" if label == active_page else "secondary",
            use_container_width=True,
            key=f"sidebar_{page.rsplit('/', 1)[-1].replace('.py', '')}",
        ):
            st.switch_page(page)
    st.sidebar.divider()
    if st.sidebar.button("Log out", use_container_width=True, key="learnwise_sidebar_logout"):
        _logout_and_redirect()


def render_footer():
    links = "".join(
        f"<a href='/{page.rsplit('/', 1)[-1].removesuffix('.py').split('_', 1)[-1]}'>"
        f"{html.escape(label)}</a>"
        for label, page in APP_PAGES + PUBLIC_PAGES
    )
    st.markdown(
        "<div class='lw-footer'>"
        "<div class='lw-footer-main'>"
        "<div class='lw-footer-about'>"
        "<a class='lw-footer-brand' href='/'>StudyBuddy</a>"
        "<p>Small steps. Stronger understanding.</p>"
        "</div>"
        f"<nav class='lw-footer-links' aria-label='Explore pages'>{links}</nav>"
        "</div>"
        "<div class='lw-footer-bottom'>"
        "<span>StudyBuddy</span><span>Made for curious minds.</span>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )
