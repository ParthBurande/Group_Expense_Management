from __future__ import annotations

import pandas as pd
import streamlit as st

from database.connection import session_scope
from services.expense_service import create_expense
from services.group_service import list_groups, list_members
from services.receipt_service import extract_receipt_from_upload, totals_match
from utils.helpers import money, split_amount_across
from utils.session_manager import require_user


def _select_group(user_id: str):
    with session_scope() as session:
        groups = list_groups(session, user_id)
    if not groups:
        st.info("Create a group before scanning receipts.")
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


def _sync_editor_items(receipt: dict) -> None:
    if not st.session_state.get("edited_items"):
        st.session_state["edited_items"] = [
            {"name": item["name"], "quantity": item["quantity"], "amount_cents": item["amount_cents"]}
            for item in receipt.get("items", [])
        ]


def render_receipt_scanner() -> None:
    user = require_user()
    st.title("Receipt Scanner")

    uploaded = st.file_uploader("Upload receipt image", type=["jpg", "jpeg", "png", "webp"])
    if uploaded:
        st.image(uploaded, caption="Receipt preview", use_container_width=True)
        if st.button("Extract receipt with Gemini", type="primary"):
            try:
                receipt = extract_receipt_from_upload(uploaded)
                st.session_state["receipt"] = receipt
                st.session_state["edited_items"] = [
                    {"name": item["name"], "quantity": item["quantity"], "amount_cents": item["amount_cents"]}
                    for item in receipt["items"]
                ]
                st.session_state["item_assignments"] = {}
                st.success("Receipt extracted. Review it before saving.")
            except Exception as exc:
                st.error(str(exc))

    receipt = st.session_state.get("receipt")
    if not receipt:
        return

    _sync_editor_items(receipt)
    st.subheader("Review Receipt")
    c1, c2, c3 = st.columns(3)
    merchant = c1.text_input("Merchant", value=receipt.get("merchant") or "")
    purchased_at = c2.text_input("Receipt date", value=receipt.get("purchased_at") or "")
    total_cents = c3.number_input("Total cents", min_value=0, step=1, value=int(receipt.get("total_cents", 0)))

    edited = st.data_editor(
        pd.DataFrame(st.session_state["edited_items"]),
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "name": "Item",
            "quantity": st.column_config.NumberColumn("Quantity", min_value=0.01),
            "amount_cents": st.column_config.NumberColumn("Amount cents", min_value=0, step=1),
        },
        key="receipt_editor",
    )
    st.session_state["edited_items"] = edited.to_dict("records")
    receipt.update({"merchant": merchant or None, "purchased_at": purchased_at or None, "total_cents": int(total_cents)})
    receipt["items"] = [
        {"name": str(row.get("name") or "").strip(), "quantity": float(row.get("quantity") or 1), "amount_cents": int(row.get("amount_cents") or 0)}
        for row in st.session_state["edited_items"]
        if str(row.get("name") or "").strip()
    ]

    item_sum = sum(item["amount_cents"] for item in receipt["items"])
    st.caption(f"Item sum: {money(item_sum)} | Receipt total: {money(receipt['total_cents'])}")
    if not totals_match(receipt):
        st.warning("The item sum does not match the receipt total. Fix items or total before saving.")

    group, members = _select_group(user["id"])
    if not group or not members:
        return
    labels = {f"{m['name']} ({m['email']})": m["id"] for m in members}
    payer_label = st.selectbox("Paid by", list(labels), key="receipt_payer")

    st.subheader("Assign Items")
    assignments = st.session_state.setdefault("item_assignments", {})
    for index, item in enumerate(receipt["items"]):
        default_ids = assignments.get(index, [])
        default_labels = [label for label, uid in labels.items() if uid in default_ids]
        chosen = st.multiselect(
            f"{item['name']} - {money(item['amount_cents'])}",
            list(labels),
            default=default_labels,
            key=f"assign_{index}",
        )
        assignments[index] = [labels[label] for label in chosen]

    if st.button("Save receipt expense", type="primary", disabled=not totals_match(receipt)):
        try:
            items = []
            split_map: dict[str, int] = {}
            for index, item in enumerate(receipt["items"]):
                participants = assignments.get(index) or []
                if not participants:
                    raise ValueError("Assign every receipt item to at least one participant.")
                item_splits = split_amount_across(item["amount_cents"], participants)
                for split in item_splits:
                    split_map[split["user_id"]] = split_map.get(split["user_id"], 0) + split["share_cents"]
                items.append({"name": item["name"], "amount_cents": item["amount_cents"], "participants": item_splits})

            with session_scope() as session:
                create_expense(
                    session,
                    current_user_id=user["id"],
                    group_id=group["id"],
                    description=f"Receipt from {receipt['merchant']}" if receipt.get("merchant") else "Receipt expense",
                    amount_cents=receipt["total_cents"],
                    paid_by=labels[payer_label],
                    splits=[{"user_id": uid, "share_cents": cents} for uid, cents in split_map.items()],
                    items=items,
                )
            st.session_state["receipt"] = None
            st.session_state["edited_items"] = []
            st.session_state["item_assignments"] = {}
            st.success("Receipt expense saved.")
        except Exception as exc:
            st.error(str(exc))
