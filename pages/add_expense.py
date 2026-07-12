from __future__ import annotations

import streamlit as st

from database.connection import session_scope
from services.expense_service import create_expense
from services.group_service import list_groups, list_members
from utils.helpers import rupees_to_cents, split_amount_across
from utils.session_manager import require_user


def _group_and_members(user_id: str):
    with session_scope() as session:
        groups = list_groups(session, user_id)
    if not groups:
        st.info("Create a group before adding expenses.")
        return None, []
    names = [g["name"] for g in groups]
    current = st.session_state.get("current_group_id") or groups[0]["id"]
    ids = [g["id"] for g in groups]
    index = ids.index(current) if current in ids else 0
    selected = st.selectbox("Group", names, index=index)
    group = groups[names.index(selected)]
    st.session_state["current_group_id"] = group["id"]
    with session_scope() as session:
        members = list_members(session, group["id"], user_id)
    return group, members


def render_add_expense() -> None:
    user = require_user()
    st.title("Add Expense")
    group, members = _group_and_members(user["id"])
    if not group:
        return
    if not members:
        st.warning("This group has no members.")
        return

    member_labels = {f"{m['name']} ({m['email']})": m["id"] for m in members}
    with st.form("manual_expense"):
        description = st.text_input("Description")
        amount = st.text_input("Total amount", placeholder="1200.50")
        payer_label = st.selectbox("Paid by", list(member_labels))
        participant_labels = st.multiselect("Participants", list(member_labels), default=list(member_labels))
        submitted = st.form_submit_button("Save expense", type="primary")

    if not submitted:
        return
    try:
        amount_cents = rupees_to_cents(amount)
        participant_ids = [member_labels[label] for label in participant_labels]
        splits = split_amount_across(amount_cents, participant_ids)
        with session_scope() as session:
            create_expense(
                session,
                current_user_id=user["id"],
                group_id=group["id"],
                description=description,
                amount_cents=amount_cents,
                paid_by=member_labels[payer_label],
                splits=splits,
            )
        st.success("Expense saved.")
    except Exception as exc:
        st.error(str(exc))
