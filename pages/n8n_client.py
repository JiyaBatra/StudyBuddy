import datetime
import json
import os

import requests
import streamlit as st
from pymongo.errors import DuplicateKeyError

from database.connection import get_database

# Hard cap on webhook calls for the whole app. Set N8N_MAX_CALLS in .env to change it.
MAX_CALLS = int(os.getenv("N8N_MAX_CALLS", "80"))


def _webhook_url():
    url = os.getenv("N8N_WEBHOOK_URL")
    if not url:
        try:
            url = st.secrets["N8N_WEBHOOK_URL"]
        except Exception:
            url = None
    return url


def trigger_n8n(event: str, payload: dict) -> bool:
    """Send one event to n8n. Returns True only if a call was made.

    - Never raises, so n8n problems cannot break the app.
    - Sends at most one call per user, per event, per day.
    - Stops completely once MAX_CALLS calls have been made.
    """
    url = _webhook_url()
    if not url:
        return False
    try:
        db = get_database()
        if (db["n8n_usage"].find_one({"_id": "total"}) or {}).get("count", 0) >= MAX_CALLS:
            return False

        user_id = str(payload.get("user_id", "anon"))
        today = datetime.date.today().isoformat()
        sent_id = f"{event}:{user_id}:{today}"
        try:
            db["n8n_sent"].insert_one({"_id": sent_id})
        except DuplicateKeyError:
            return False

        try:
            # default=str makes ObjectId and similar types JSON-safe
            resp = requests.post(
                url,
                data=json.dumps({"event": event, **payload}, default=str),
                headers={"Content-Type": "application/json"},
                timeout=10,
            )
            resp.raise_for_status()
        except Exception:
            # Free the daily slot so a failed call doesn't block the user
            db["n8n_sent"].delete_one({"_id": sent_id})
            return False
        db["n8n_usage"].update_one({"_id": "total"}, {"$inc": {"count": 1}}, upsert=True)
        return True
    except Exception:
        return False
