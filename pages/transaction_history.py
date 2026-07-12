from __future__ import annotations

import streamlit as st

from database.connection import session_scope
from services.expense_service import delete_expense
from services.group_service import list_groups
from services.transaction_service import get_transaction, list_transactions
from utils.helpers import money
from utils.session_manager import require_user


def render_transaction_history() -> None:
    user = require_user()
    st.title("Transaction History")
    with session_scope() as session:
        groups = list_groups(session, user["id"])
    if not groups:
        st.info("Create a group first.")
        return

    names = [group["name"] for group in groups]
    current = st.session_state.get("current_group_id") or groups[0]["id"]
    ids = [g["id"] for g in groups]
    index = ids.index(current) if current in ids else 0
    selected = st.selectbox("Group", names, index=index)
    group = groups[names.index(selected)]
    st.session_state["current_group_id"] = group["id"]
    search = st.text_input("Search bills or payer")

    with session_scope() as session:
        transactions = list_transactions(session, group["id"], user["id"], search)
    if not transactions:
        st.caption("No saved transactions yet.")
        return

    options = {f"{tx['description']} - {money(tx['amount_cents'])}": tx["id"] for tx in transactions}
    selected_tx = st.selectbox("Transaction", list(options))
    with session_scope() as session:
        tx = get_transaction(session, options[selected_tx], user["id"])

    st.subheader(tx["description"])
    st.caption(f"{money(tx['amount_cents'])} paid by {tx['paid_by_name']} on {tx['created_at']}")

    st.write("Participants")
    for participant in tx["participants"]:
        st.write(f"{participant['name']}: **{money(participant['share_cents'])}**")

    if tx["items"]:
        st.write("Item Allocations")
        for item in tx["items"]:
            with st.expander(f"{item['name']} - {money(item['amount_cents'])}"):
                for allocation in item["allocations"]:
                    st.write(f"{allocation['name']}: {money(allocation['share_cents'])}")

    st.write("Settlement Snapshot")
    snapshot = tx.get("settlement_snapshot") or []
    if not snapshot:
        st.caption("No settlements were needed after this transaction.")
    for settlement in snapshot:
        st.write(f"{settlement['fromName']} pays {settlement['toName']}: **{money(settlement['amountCents'])}**")

    if st.button("Delete transaction", type="secondary"):
        try:
            with session_scope() as session:
                delete_expense(session, tx["id"], user["id"])
            st.success("Transaction deleted.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
