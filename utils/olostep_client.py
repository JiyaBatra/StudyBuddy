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


def _post(path: str, payload: dict, timeout: int = 90) -> dict:
    resp = requests.post(
        f"{BASE_URL}{path}",
        json=payload,
        headers={"Authorization": f"Bearer {_api_key()}",
                 "Content-Type": "application/json"},
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=3600, show_spinner=False)
def ask_web(task: str) -> dict:
    """Web-grounded answer with sources."""
    data = _post("/answers", {"task": task})
    result = data.get("result", data)
    answer = result.get("answer") or result.get("json_content") or ""
    return {"answer": answer, "sources": result.get("sources", []), "raw": data}


@st.cache_data(ttl=3600, show_spinner=False)
def scrape_markdown(url: str) -> str:
    """Scrape a page into clean markdown."""
    data = _post("/scrapes", {"url_to_scrape": url, "formats": ["markdown"]})
    return data.get("result", {}).get("markdown_content", "")
