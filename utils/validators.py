from __future__ import annotations


def require_text(value: str, field: str, max_length: int = 200) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValueError(f"{field} is required.")
    if len(cleaned) > max_length:
        raise ValueError(f"{field} must be {max_length} characters or fewer.")
    return cleaned


def validate_splits(amount_cents: int, splits: list[dict]) -> None:
    if amount_cents <= 0:
        raise ValueError("Amount must be greater than zero.")
    if not splits:
        raise ValueError("At least one participant is required.")
    if any(int(split["share_cents"]) < 0 for split in splits):
        raise ValueError("Split amounts cannot be negative.")
    if sum(int(split["share_cents"]) for split in splits) != amount_cents:
        raise ValueError("Split total must equal expense amount.")


def validate_items(amount_cents: int, items: list[dict] | None) -> None:
    if not items:
        return
    if sum(int(item["amount_cents"]) for item in items) != amount_cents:
        raise ValueError("Item total must equal expense amount.")
    for item in items:
        participants = item.get("participants", [])
        if not participants:
            raise ValueError("Each item needs at least one participant.")
        if sum(int(p["share_cents"]) for p in participants) != int(item["amount_cents"]):
            raise ValueError("Each item must be fully assigned.")
