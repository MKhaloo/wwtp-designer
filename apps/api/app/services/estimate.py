from __future__ import annotations

import csv
from pathlib import Path

SEED_PRICEBOOK = Path(__file__).resolve().parents[2] / "seed" / "pricebook_sample.csv"

# Planning-level sample prices in IRR. They are deliberately labelled as samples
# in the price book and must not be presented as a contractual estimate.
DEFAULT_PRICES = {
    "CONC-UNIT": ("بتن ریزی - قیمت نمونه", "m3", 12_500_000),
    "EXC-UNIT": ("خاکبرداری - قیمت نمونه", "m3", 850_000),
    "FORM-UNIT": ("قالب بندی - قیمت نمونه", "m2", 2_200_000),
    "EQ-UNIT": ("تجهیزات - قیمت نمونه", "ea", 350_000_000),
    "PIPE-LEN": ("لوله فاضلاب - قیمت نمونه", "m", 18_000_000),
    "TRENCH-EXC": ("خاکبرداری ترانشه - قیمت نمونه", "m3", 1_150_000),
    "NET-EXC": ("خاکبرداری شبکه - قیمت نمونه", "m3", 1_150_000),
    "NET-CONC": ("بتن سازه شبکه - قیمت نمونه", "m3", 13_500_000),
    "MH-COUNT": ("منهول پیش ساخته/درجا - قیمت نمونه", "ea", 280_000_000),
    "NET-EQ": ("تجهیزات شبکه - قیمت نمونه", "ea", 420_000_000),
    "GEN-PLACEHOLDER": ("قلم عمومی", "ls", 0),
}


def load_pricebook() -> dict[str, tuple[str, str, float]]:
    if not SEED_PRICEBOOK.exists():
        return DEFAULT_PRICES.copy()
    book: dict[str, tuple[str, str, float]] = {}
    with SEED_PRICEBOOK.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        for row in reader:
            code = (row.get("code") or "").strip()
            if not code:
                continue
            book[code] = (
                (row.get("description") or code).strip(),
                (row.get("unit") or "").strip(),
                float(row.get("unit_price") or 0),
            )
    return book or DEFAULT_PRICES.copy()


def _lookup(book: dict[str, tuple[str, str, float]], code: str) -> tuple[str, str, float]:
    if code in book:
        return book[code]

    # QTO appends a unit suffix (e.g. CONC-UNIT-AERATI). Match a complete
    # price-family prefix and prefer the most specific family.
    matches = [(key, value) for key, value in book.items() if code.startswith(f"{key}-")]
    if matches:
        return max(matches, key=lambda item: len(item[0]))[1]
    return ("فاقد قیمت - نیازمند قیمت گذاری", "", 0.0)


def map_qto_to_boq(quantity_items: list) -> list[dict]:
    book = load_pricebook()
    lines: list[dict] = []
    for item in quantity_items:
        code = item.code if hasattr(item, "code") else item["code"]
        quantity = item.quantity if hasattr(item, "quantity") else item["quantity"]
        fallback_description = item.description if hasattr(item, "description") else item["description"]
        fallback_unit = item.unit if hasattr(item, "unit") else item["unit"]
        price_description, price_unit, unit_price = _lookup(book, code)
        is_missing = price_description.startswith("فاقد قیمت")
        description = f"[فاقد قیمت] {fallback_description}" if is_missing else fallback_description
        lines.append(
            {
                "price_book_code": code,
                "description": description,
                "unit": price_unit or fallback_unit,
                "quantity": quantity,
                "unit_price": unit_price,
                "total_price": round(quantity * unit_price, 0),
            }
        )
    return lines
