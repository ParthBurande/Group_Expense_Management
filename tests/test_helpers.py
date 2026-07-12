from utils.helpers import rupees_to_cents, split_amount_across


def test_rupees_to_cents_uses_decimal_rounding():
    assert rupees_to_cents("10.235") == 1024
    assert rupees_to_cents("10.234") == 1023


def test_split_amount_across_distributes_remainder():
    assert split_amount_across(100, ["a", "b", "c"]) == [
        {"user_id": "a", "share_cents": 34},
        {"user_id": "b", "share_cents": 33},
        {"user_id": "c", "share_cents": 33},
    ]
