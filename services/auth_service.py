from __future__ import annotations

import json
import os
import secrets
import time
from pathlib import Path
from urllib.parse import urlencode

import requests
import streamlit as st
from authlib.integrations.requests_client import OAuth2Session
from sqlalchemy import text
from sqlalchemy.orm import Session


GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"
STATE_TTL_SECONDS = 10 * 60
STATE_FILE = Path(__file__).resolve().parents[1] / ".oauth_states.json"


def _read_pending_states() -> dict[str, float]:
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    now = time.time()
    return {state: float(created_at) for state, created_at in data.items() if now - float(created_at) <= STATE_TTL_SECONDS}


def _write_pending_states(states: dict[str, float]) -> None:
    STATE_FILE.write_text(json.dumps(states), encoding="utf-8")


def _remember_oauth_state(state: str) -> None:
    states = _read_pending_states()
    states[state] = time.time()
    _write_pending_states(states)


def _consume_oauth_state(state: str | None) -> bool:
    if not state:
        return False
    if state == st.session_state.get("oauth_state"):
        st.session_state.pop("oauth_state", None)
        return True

    states = _read_pending_states()
    if state not in states:
        _write_pending_states(states)
        return False
    states.pop(state, None)
    _write_pending_states(states)
    return True


def oauth_configured() -> bool:
    return bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET") and os.getenv("GOOGLE_REDIRECT_URI"))


def google_login_url() -> str:
    state = secrets.token_urlsafe(24)
    st.session_state["oauth_state"] = state
    _remember_oauth_state(state)
    params = {
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "redirect_uri": os.environ["GOOGLE_REDIRECT_URI"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline",
        "prompt": "select_account",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def consume_google_callback(session: Session) -> dict | None:
    params = st.query_params
    code = params.get("code")
    state = params.get("state")
    if not code:
        return None
    if not _consume_oauth_state(state):
        raise PermissionError("OAuth state did not match. Please try signing in again.")

    oauth = OAuth2Session(
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        redirect_uri=os.environ["GOOGLE_REDIRECT_URI"],
    )
    token = oauth.fetch_token(GOOGLE_TOKEN_URL, code=code)
    response = requests.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {token['access_token']}"}, timeout=15)
    response.raise_for_status()
    profile = response.json()
    user = upsert_google_user(session, profile)
    st.query_params.clear()
    return user


def upsert_google_user(session: Session, profile: dict) -> dict:
    google_id = profile.get("sub")
    email = profile.get("email")
    name = profile.get("name") or email
    avatar_url = profile.get("picture")
    if not google_id or not email:
        raise ValueError("Google did not return the required user profile.")
    row = session.execute(
        text(
            """
            insert into users (google_id, email, name, avatar_url)
            values (:google_id, :email, :name, :avatar_url)
            on conflict (google_id)
            do update set email = excluded.email, name = excluded.name, avatar_url = excluded.avatar_url
            returning id::text as id, email, name, avatar_url
            """
        ),
        {"google_id": google_id, "email": email, "name": name, "avatar_url": avatar_url},
    ).one()
    return dict(row._mapping)


def dev_login(session: Session, email: str, name: str = "Local User") -> dict:
    """Optional local login for demos when ALLOW_DEV_LOGIN=true."""
    if os.getenv("ALLOW_DEV_LOGIN", "").lower() != "true":
        raise PermissionError("Developer login is disabled.")
    profile = {"sub": f"dev:{email.lower()}", "email": email.lower(), "name": name, "picture": None}
    return upsert_google_user(session, profile)
