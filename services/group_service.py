from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from services.debt_simplification_service import simplify_debts
from utils.validators import require_text


def is_group_member(session: Session, group_id: str, user_id: str) -> bool:
    row = session.execute(
        text("select 1 from group_members where group_id = :group_id and user_id = :user_id"),
        {"group_id": group_id, "user_id": user_id},
    ).first()
    return row is not None


def require_group_member(session: Session, group_id: str, user_id: str) -> None:
    if not is_group_member(session, group_id, user_id):
        raise PermissionError("You do not belong to this group.")


def list_groups(session: Session, user_id: str) -> list[dict]:
    return [dict(row._mapping) for row in session.execute(
        text(
            """
            select g.id::text as id, g.name, g.created_at
            from groups g
            join group_members gm on gm.group_id = g.id
            where gm.user_id = :user_id
            order by g.created_at desc
            """
        ),
        {"user_id": user_id},
    )]


def create_group(session: Session, name: str, user_id: str) -> dict:
    name = require_text(name, "Group name", 120)
    group = session.execute(
        text(
            """
            insert into groups (name, created_by)
            values (:name, :user_id)
            returning id::text as id, name, created_at
            """
        ),
        {"name": name, "user_id": user_id},
    ).one()._mapping
    session.execute(
        text("insert into group_members (group_id, user_id) values (:group_id, :user_id)"),
        {"group_id": group["id"], "user_id": user_id},
    )
    return dict(group)


def list_members(session: Session, group_id: str, user_id: str) -> list[dict]:
    require_group_member(session, group_id, user_id)
    return [dict(row._mapping) for row in session.execute(
        text(
            """
            select u.id::text as id, u.email, u.name, u.avatar_url
            from group_members gm
            join users u on u.id = gm.user_id
            where gm.group_id = :group_id
            order by u.name
            """
        ),
        {"group_id": group_id},
    )]


def add_member_by_email(session: Session, group_id: str, current_user_id: str, email: str) -> dict:
    require_group_member(session, group_id, current_user_id)
    email = require_text(email, "Email", 320).lower()
    user = session.execute(
        text("select id::text as id, email, name, avatar_url from users where lower(email) = :email"),
        {"email": email},
    ).first()
    if not user:
        raise ValueError("That user must log in once before being added.")
    member = dict(user._mapping)
    try:
        session.execute(
            text(
                """
                insert into group_members (group_id, user_id)
                values (:group_id, :user_id)
                on conflict do nothing
                """
            ),
            {"group_id": group_id, "user_id": member["id"]},
        )
    except IntegrityError as exc:
        raise ValueError("Could not add member.") from exc
    return member


def calculate_balances(session: Session, group_id: str, user_id: str) -> list[dict]:
    require_group_member(session, group_id, user_id)
    return [dict(row._mapping) for row in session.execute(
        text(
            """
            with paid as (
              select paid_by as user_id, sum(amount_cents) as amount
              from expenses
              where group_id = :group_id
              group by paid_by
            ),
            owed as (
              select es.user_id, sum(es.share_cents) as amount
              from expense_splits es
              join expenses e on e.id = es.expense_id
              where e.group_id = :group_id
              group by es.user_id
            )
            select
              u.id::text as "userId",
              u.name,
              (coalesce(paid.amount, 0)::int - coalesce(owed.amount, 0)::int) as "balanceCents"
            from group_members gm
            join users u on u.id = gm.user_id
            left join paid on paid.user_id = u.id
            left join owed on owed.user_id = u.id
            where gm.group_id = :group_id
            order by u.name
            """
        ),
        {"group_id": group_id},
    )]


def balance_summary(session: Session, group_id: str, user_id: str) -> dict:
    balances = calculate_balances(session, group_id, user_id)
    return {"balances": balances, "settlements": simplify_debts(balances)}
