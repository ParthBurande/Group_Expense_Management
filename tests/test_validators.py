import pytest

from utils.validators import validate_items, validate_splits


def test_validate_splits_requires_total_match():
    validate_splits(100, [{"user_id": "a", "share_cents": 40}, {"user_id": "b", "share_cents": 60}])
    with pytest.raises(ValueError, match="Split total"):
        validate_splits(100, [{"user_id": "a", "share_cents": 99}])


def test_validate_items_checks_item_and_participant_totals():
    validate_items(
        100,
        [{"name": "Meal", "amount_cents": 100, "participants": [{"user_id": "a", "share_cents": 100}]}],
    )
    with pytest.raises(ValueError, match="fully assigned"):
        validate_items(
            100,
            [{"name": "Meal", "amount_cents": 100, "participants": [{"user_id": "a", "share_cents": 50}]}],
        )
