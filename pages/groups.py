from __future__ import annotations

import streamlit as st

from database.connection import session_scope
from services.group_service import add_member_by_email, create_group, list_groups, list_members
from utils.session_manager import require_user


def render_groups() -> None:
    user = require_user()
    st.title("Groups")

    with st.form("create_group"):
        name = st.text_input("New group name")
        submitted = st.form_submit_button("Create group", type="primary")
    if submitted:
        try:
            with session_scope() as session:
                group = create_group(session, name, user["id"])
            st.session_state["current_group_id"] = group["id"]
            st.success("Group created.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    with session_scope() as session:
        groups = list_groups(session, user["id"])

    if not groups:
        st.info("No groups yet.")
        return

    labels = {group["name"]: group["id"] for group in groups}
    current = st.selectbox("Open group", list(labels))
    group_id = labels[current]
    st.session_state["current_group_id"] = group_id

    st.subheader("Members")
    with st.form("add_member"):
        email = st.text_input("Member email")
        add = st.form_submit_button("Add member")
    if add:
        try:
            with session_scope() as session:
                add_member_by_email(session, group_id, user["id"], email)
            st.success("Member added.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    with session_scope() as session:
        members = list_members(session, group_id, user["id"])
    for member in members:
        st.write(f"**{member['name']}**")
        st.caption(member["email"])
