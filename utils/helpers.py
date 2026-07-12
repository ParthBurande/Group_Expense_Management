from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP


def rupees_to_cents(value: str | float | int | Decimal) -> int:
    amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(amount * 100)


def cents_to_rupees(cents: int) -> Decimal:
    return (Decimal(cents) / Decimal(100)).quantize(Decimal("0.01"))


def money(cents: int) -> str:
    return f"INR {cents_to_rupees(cents):,.2f}"


def split_amount_across(amount_cents: int, user_ids: list[str]) -> list[dict]:
    if not user_ids:
        raise ValueError("At least one participant is required.")
    base = amount_cents // len(user_ids)
    remainder = amount_cents - base * len(user_ids)
    splits = []
    for user_id in user_ids:
        extra = 1 if remainder > 0 else 0
        remainder -= extra
        splits.append({"user_id": user_id, "share_cents": base + extra})
    return splits
