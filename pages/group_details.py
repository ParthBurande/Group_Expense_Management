from __future__ import annotations

import pandas as pd
import streamlit as st

from database.connection import session_scope
from services.group_service import balance_summary, list_groups, list_members
from services.transaction_service import list_transactions
from utils.helpers import money
from utils.session_manager import require_user


def _selected_group(user_id: str):
    with session_scope() as session:
        groups = list_groups(session, user_id)
    if not groups:
        st.info("Create a group first.")
        return None
    current = st.session_state.get("current_group_id") or groups[0]["id"]
    ids = [g["id"] for g in groups]
    index = ids.index(current) if current in ids else 0
    names = [g["name"] for g in groups]
    name = st.selectbox("Group", names, index=index)
    group = groups[names.index(name)]
    st.session_state["current_group_id"] = group["id"]
    return group


def render_group_details() -> None:
    user = require_user()
    st.title("Group Details")
    group = _selected_group(user["id"])
    if not group:
        return

    with session_scope() as session:
        members = list_members(session, group["id"], user["id"])
        summary = balance_summary(session, group["id"], user["id"])
        transactions = list_transactions(session, group["id"], user["id"])

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Members")
        st.dataframe(pd.DataFrame(members)[["name", "email"]], hide_index=True, use_container_width=True)
    with c2:
        st.subheader("Balances")
        st.dataframe(
            pd.DataFrame([{"Member": b["name"], "Balance": money(b["balanceCents"])} for b in summary["balances"]]),
            hide_index=True,
            use_container_width=True,
        )

    st.subheader("Expenses")
    if not transactions:
        st.caption("No expenses yet.")
    else:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Description": tx["description"],
                        "Amount": money(tx["amount_cents"]),
                        "Paid by": tx["paid_by_name"],
                        "Participants": tx["participant_count"],
                        "Items": tx["item_count"],
                        "Created": tx["created_at"],
                    }
                    for tx in transactions
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )
