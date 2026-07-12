from __future__ import annotations

from sqlalchemy.orm import Session

from services.group_service import balance_summary


def pending_settlements(session: Session, group_id: str, user_id: str) -> list[dict]:
    return balance_summary(session, group_id, user_id)["settlements"]


def record_settlement_as_expense(
    session: Session,
    *,
    current_user_id: str,
    group_id: str,
    from_user_id: str,
    to_user_id: str,
    amount_cents: int,
):
    from services.expense_service import create_expense

    return create_expense(
        session,
        current_user_id=current_user_id,
        group_id=group_id,
        description="Settlement payment",
        amount_cents=amount_cents,
        paid_by=from_user_id,
        splits=[{"user_id": to_user_id, "share_cents": amount_cents}],
    )
