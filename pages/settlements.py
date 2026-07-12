from __future__ import annotations

import streamlit as st

from database.connection import session_scope
from services.group_service import list_groups
from services.settlement_service import pending_settlements, record_settlement_as_expense
from utils.helpers import money
from utils.session_manager import require_user


def render_settlements() -> None:
    user = require_user()
    st.title("Settlements")
    with session_scope() as session:
        groups = list_groups(session, user["id"])
    if not groups:
        st.info("Create a group first.")
        return
    names = [group["name"] for group in groups]
    selected = st.selectbox("Group", names)
    group = groups[names.index(selected)]
    st.session_state["current_group_id"] = group["id"]

    with session_scope() as session:
        settlements = pending_settlements(session, group["id"], user["id"])
    if not settlements:
        st.success("No pending settlements.")
        return

    for idx, settlement in enumerate(settlements):
        col1, col2 = st.columns([3, 1])
        col1.write(f"**{settlement['fromName']}** pays **{settlement['toName']}**")
        col1.caption(money(settlement["amountCents"]))
        if col2.button("Record paid", key=f"settle_{idx}"):
            try:
                with session_scope() as session:
                    record_settlement_as_expense(
                        session,
                        current_user_id=user["id"],
                        group_id=group["id"],
                        from_user_id=settlement["fromUserId"],
                        to_user_id=settlement["toUserId"],
                        amount_cents=settlement["amountCents"],
                    )
                st.success("Settlement recorded.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
