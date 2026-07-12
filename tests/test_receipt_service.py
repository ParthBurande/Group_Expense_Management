import pytest

from services.receipt_service import extract_json_object, parse_gemini_receipt_text, totals_match


def test_extract_json_object_from_markdown_fence():
    assert extract_json_object('```json\n{"total_amount": 10, "items": []}\n```') == '{"total_amount": 10, "items": []}'


def test_parse_gemini_receipt_text_normalizes_to_cents():
    receipt = parse_gemini_receipt_text(
        """
        {
          "merchant_name": "Cafe",
          "date": "2026-07-12",
          "total_amount": 120.50,
          "tax": 5,
          "items": [
            {"id": 1, "name": "Dosa", "quantity": 1, "price": 100.25},
            {"id": 2, "name": "Tea", "quantity": 2, "price": 20.25}
          ]
        }
        """
    )

    assert receipt["merchant"] == "Cafe"
    assert receipt["total_cents"] == 12050
    assert receipt["items"][0]["amount_cents"] == 10025
    assert totals_match(receipt)


def test_extract_json_object_rejects_non_json():
    with pytest.raises(ValueError):
        extract_json_object("no structured response")
