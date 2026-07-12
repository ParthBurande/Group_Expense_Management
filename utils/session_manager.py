from __future__ import annotations

import streamlit as st


def current_user() -> dict | None:
    return st.session_state.get("user")


def require_user() -> dict:
    user = current_user()
    if not user:
        st.warning("Please sign in first.")
        st.stop()
    return user


def set_user(user: dict | None) -> None:
    st.session_state["user"] = user


def init_state() -> None:
    defaults = {
        "user": None,
        "current_group_id": None,
        "receipt": None,
        "item_assignments": {},
        "edited_items": [],
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)
