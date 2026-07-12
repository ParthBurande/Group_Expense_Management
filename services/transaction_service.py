from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session

from services.group_service import require_group_member


def list_transactions(session: Session, group_id: str, user_id: str, search: str = "") -> list[dict]:
    require_group_member(session, group_id, user_id)
    return [dict(row._mapping) for row in session.execute(
        text(
            """
            select
              e.id::text as id,
              e.description,
              e.amount_cents,
              e.created_at,
              g.name as group_name,
              u.name as paid_by_name,
              count(distinct es.user_id)::int as participant_count,
              count(distinct ei.id)::int as item_count
            from expenses e
            join groups g on g.id = e.group_id
            join users u on u.id = e.paid_by
            left join expense_splits es on es.expense_id = e.id
            left join expense_items ei on ei.expense_id = e.id
            where e.group_id = :group_id
              and (:search = '' or e.description ilike '%' || :search || '%' or u.name ilike '%' || :search || '%')
            group by e.id, g.name, u.name
            order by e.created_at desc
            """
        ),
        {"group_id": group_id, "search": search.strip()},
    )]


def get_transaction(session: Session, transaction_id: str, user_id: str) -> dict:
    transaction = session.execute(
        text(
            """
            select
              e.id::text as id,
              e.group_id::text as group_id,
              g.name as group_name,
              e.description,
              e.amount_cents,
              e.created_at,
              e.settlement_snapshot,
              u.id::text as paid_by_id,
              u.name as paid_by_name
            from expenses e
            join groups g on g.id = e.group_id
            join users u on u.id = e.paid_by
            where e.id = :id
            """
        ),
        {"id": transaction_id},
    ).first()
    if not transaction:
        raise ValueError("Transaction not found.")
    tx = dict(transaction._mapping)
    require_group_member(session, tx["group_id"], user_id)

    participants = [dict(row._mapping) for row in session.execute(
        text(
            """
            select u.id::text as id, u.name, u.email, es.share_cents
            from expense_splits es
            join users u on u.id = es.user_id
            where es.expense_id = :id
            order by u.name
            """
        ),
        {"id": transaction_id},
    )]
    items = [dict(row._mapping) for row in session.execute(
        text("select id::text as id, name, amount_cents from expense_items where expense_id = :id order by name"),
        {"id": transaction_id},
    )]
    allocations = [dict(row._mapping) for row in session.execute(
        text(
            """
            select eip.expense_item_id::text, u.id::text as user_id, u.name, eip.share_cents
            from expense_item_participants eip
            join users u on u.id = eip.user_id
            join expense_items ei on ei.id = eip.expense_item_id
            where ei.expense_id = :id
            order by u.name
            """
        ),
        {"id": transaction_id},
    )]
    tx["participants"] = participants
    tx["items"] = [{**item, "allocations": [a for a in allocations if a["expense_item_id"] == item["id"]]} for item in items]
    return tx
