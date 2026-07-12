from __future__ import annotations

import base64
import json
import os
import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


SUPPORTED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _cents(value: Any) -> int:
    return int((Decimal(str(value or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) * 100)


def build_gemini_prompt(previous_json: dict | None = None) -> str:
    retry = ""
    if previous_json:
        retry = f"\nPrevious JSON had a total mismatch. Recheck and fix it:\n{json.dumps(previous_json, indent=2)}"
    return f"""
You are a receipt OCR and receipt validator.
Read the receipt image directly and convert it into structured JSON.
Return ONLY valid JSON. Do not wrap JSON in markdown.

JSON shape:
{{
  "merchant_name": "",
  "date": "",
  "total_amount": 0,
  "tax": 0,
  "discount": 0,
  "additional_charges": 0,
  "items": [
    {{"id": 1, "name": "", "quantity": 1, "price": 0}}
  ]
}}

Rules:
- Extract every real purchased restaurant/menu item.
- Include CGST, SGST, service charge, packing charge, discounts, and other total-affecting rows as items.
- Remove GSTIN, TIN, SAC, HSN, FSSAI, invoice metadata, phone numbers, addresses, footer text, and thank-you messages.
- Correct obvious OCR spelling mistakes.
- Prices must be decimal INR values, not paise.
- If uncertain, discard the line instead of creating a fake item.
- total_amount should be the final bill total if visible; otherwise use the item sum.
- Recheck that total_amount equals the item sum after tax, discounts, and charges are represented.
{retry}
""".strip()


def extract_json_object(text: str) -> str:
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Gemini did not return a JSON object.")
    return cleaned[start : end + 1]


def normalize_receipt(parsed: dict) -> dict:
    items = []
    for index, item in enumerate(parsed.get("items") or [], start=1):
        name = str(item.get("name") or f"Item {index}").strip()
        quantity = Decimal(str(item.get("quantity") or 1))
        amount_cents = _cents(item.get("price", item.get("amount", 0)))
        if name and amount_cents >= 0:
            items.append({"name": name, "quantity": float(quantity), "amount_cents": amount_cents})

    total_cents = _cents(parsed.get("total_amount"))
    if total_cents == 0 and items:
        total_cents = sum(item["amount_cents"] for item in items)

    return {
        "merchant": (parsed.get("merchant_name") or parsed.get("merchant") or None),
        "purchased_at": parsed.get("date") or parsed.get("purchasedAt") or None,
        "currency": parsed.get("currency") or "INR",
        "tax_cents": _cents(parsed.get("tax")),
        "discount_cents": _cents(parsed.get("discount")),
        "additional_charges_cents": _cents(parsed.get("additional_charges")),
        "total_cents": total_cents,
        "items": items,
        "raw": parsed,
    }


def parse_gemini_receipt_text(text: str) -> dict:
    return normalize_receipt(json.loads(extract_json_object(text)))


def totals_match(receipt: dict) -> bool:
    return abs(sum(item["amount_cents"] for item in receipt["items"]) - int(receipt["total_cents"])) <= 1


def _mime_from_upload(uploaded_file) -> str:
    mime = getattr(uploaded_file, "type", None) or "image/jpeg"
    if mime not in SUPPORTED_MIME_TYPES:
        raise ValueError("Upload a JPEG, PNG, or WebP receipt image.")
    return mime


def extract_receipt_from_upload(uploaded_file) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required for receipt OCR.")

    from google import genai
    from google.genai import types
    from io import BytesIO
    from PIL import Image

    mime = _mime_from_upload(uploaded_file)
    bytes_data = uploaded_file.getvalue()
    Image.open(BytesIO(bytes_data)).verify()
    client = genai.Client(api_key=api_key)
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    def request(previous: dict | None = None) -> dict:
        response = client.models.generate_content(
            model=model,
            contents=[
                build_gemini_prompt(previous),
                types.Part.from_bytes(data=bytes_data, mime_type=mime),
            ],
            config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"),
        )
        if not response.text:
            raise ValueError("Gemini returned no receipt text.")
        return parse_gemini_receipt_text(response.text)

    first = request()
    if totals_match(first):
        return first
    return request({"total_cents": first["total_cents"], "item_sum_cents": sum(i["amount_cents"] for i in first["items"]), "items": first["items"]})


def image_data_url(uploaded_file) -> str:
    mime = _mime_from_upload(uploaded_file)
    return f"data:{mime};base64,{base64.b64encode(uploaded_file.getvalue()).decode('ascii')}"
