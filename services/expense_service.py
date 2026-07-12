from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session

from services.debt_simplification_service import simplify_debts
from services.group_service import calculate_balances, require_group_member
from utils.validators import require_text, validate_items, validate_splits


def _member_ids(session: Session, group_id: str) -> set[str]:
    rows = session.execute(
        text("select user_id::text from group_members where group_id = :group_id"),
        {"group_id": group_id},
    )
    return {row[0] for row in rows}


def create_expense(
    session: Session,
    *,
    current_user_id: str,
    group_id: str,
    description: str,
    amount_cents: int,
    paid_by: str,
    splits: list[dict],
    items: list[dict] | None = None,
) -> dict:
    require_group_member(session, group_id, current_user_id)
    description = require_text(description, "Description")
    amount_cents = int(amount_cents)
    validate_splits(amount_cents, splits)
    validate_items(amount_cents, items)

    members = _member_ids(session, group_id)
    if paid_by not in members:
        raise ValueError("Payer must be a member of the group.")
    for split in splits:
        if split["user_id"] not in members:
            raise ValueError("Every split participant must belong to the group.")
    for item in items or []:
        for participant in item["participants"]:
            if participant["user_id"] not in members:
                raise ValueError("Every item participant must belong to the group.")

    expense = session.execute(
        text(
            """
            insert into expenses (group_id, description, amount_cents, paid_by)
            values (:group_id, :description, :amount_cents, :paid_by)
            returning id::text as id, description, amount_cents
            """
        ),
        {
            "group_id": group_id,
            "description": description,
            "amount_cents": amount_cents,
            "paid_by": paid_by,
        },
    ).one()._mapping

    for split in splits:
        session.execute(
            text(
                """
                insert into expense_splits (expense_id, user_id, share_cents)
                values (:expense_id, :user_id, :share_cents)
                """
            ),
            {"expense_id": expense["id"], "user_id": split["user_id"], "share_cents": int(split["share_cents"])},
        )

    for item in items or []:
        item_row = session.execute(
            text(
                """
                insert into expense_items (expense_id, name, amount_cents)
                values (:expense_id, :name, :amount_cents)
                returning id::text as id
                """
            ),
            {"expense_id": expense["id"], "name": require_text(item["name"], "Item name"), "amount_cents": int(item["amount_cents"])},
        ).one()._mapping
        for participant in item["participants"]:
            session.execute(
                text(
                    """
                    insert into expense_item_participants (expense_item_id, user_id, share_cents)
                    values (:item_id, :user_id, :share_cents)
                    """
                ),
                {
                    "item_id": item_row["id"],
                    "user_id": participant["user_id"],
                    "share_cents": int(participant["share_cents"]),
                },
            )

    balances = calculate_balances(session, group_id, current_user_id)
    session.execute(
        text("update expenses set settlement_snapshot = cast(:snapshot as jsonb) where id = :expense_id"),
        {"snapshot": __import__("json").dumps(simplify_debts(balances)), "expense_id": expense["id"]},
    )
    return dict(expense)


def delete_expense(session: Session, transaction_id: str, current_user_id: str) -> None:
    row = session.execute(
        text("select id::text as id, group_id::text as group_id from expenses where id = :id"),
        {"id": transaction_id},
    ).first()
    if not row:
        raise ValueError("Transaction not found.")
    require_group_member(session, row._mapping["group_id"], current_user_id)
    session.execute(text("delete from expenses where id = :id"), {"id": transaction_id})
