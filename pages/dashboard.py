from __future__ import annotations

import pandas as pd
import streamlit as st

from database.connection import session_scope
from services.group_service import balance_summary, list_groups
from services.transaction_service import list_transactions
from utils.helpers import money
from utils.session_manager import require_user


def render_dashboard() -> None:
    user = require_user()
    st.title("Dashboard")
    with session_scope() as session:
        groups = list_groups(session, user["id"])

    if not groups:
        st.info("Create a group to start tracking expenses.")
        return

    group_names = {group["name"]: group["id"] for group in groups}
    selected_name = st.selectbox("Group", list(group_names), index=0)
    group_id = group_names[selected_name]
    st.session_state["current_group_id"] = group_id

    with session_scope() as session:
        summary = balance_summary(session, group_id, user["id"])
        transactions = list_transactions(session, group_id, user["id"])[:5]

    user_balance = next((b for b in summary["balances"] if b["userId"] == user["id"]), None)
    balance_cents = int(user_balance["balanceCents"]) if user_balance else 0
    owed_to_you = max(balance_cents, 0)
    you_owe = max(-balance_cents, 0)

    col1, col2, col3 = st.columns(3)
    col1.metric("Groups", len(groups))
    col2.metric("You owe", money(you_owe))
    col3.metric("Owed to you", money(owed_to_you))

    left, right = st.columns(2)
    with left:
        st.subheader("Balances")
        st.dataframe(
            pd.DataFrame(
                [{"Member": b["name"], "Balance": money(int(b["balanceCents"]))} for b in summary["balances"]]
            ),
            hide_index=True,
            use_container_width=True,
        )
    with right:
        st.subheader("Recent Transactions")
        if not transactions:
            st.caption("No transactions yet.")
        for tx in transactions:
            st.write(f"**{tx['description']}**")
            st.caption(f"{money(tx['amount_cents'])} paid by {tx['paid_by_name']}")

    st.subheader("Suggested Settlements")
    if not summary["settlements"]:
        st.caption("No payments needed yet.")
    for settlement in summary["settlements"]:
        st.write(f"{settlement['fromName']} pays {settlement['toName']}: **{money(settlement['amountCents'])}**")
