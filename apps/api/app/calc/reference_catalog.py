"""Authoritative reference-pack metadata for engineering calculations.

The catalog deliberately stores bibliographic and implementation metadata only.
Copyrighted standards and books are not reproduced here.  A calculation pack may
only be marked ``verified`` after its equations have independent benchmark cases.
"""

from __future__ import annotations

from copy import deepcopy


REFERENCE_PACKS: dict[str, dict] = {
    "iran_pbo_129_1403": {
        "id": "iran_pbo_129_1403",
        "adapter_id": None,
        "title_fa": "ضابطه ۱۲۹ — ضوابط طراحی تصفیه‌خانه‌های فاضلاب شهری",
        "title_en": "Iran Guideline 129 — Municipal Wastewater Treatment Plant Design",
        "publisher": "سازمان برنامه و بودجه کشور / وزارت نیرو",
        "edition": "بازنگری ۱۴۰۳",
        "year": 2024,
        "scope": "national_design_basis",
        "source_url": "https://faolex.fao.org/docs/pdf/ira236471.pdf",
        "access": "public_official_circular_copy",
        "implementation_status": "planned",
        "verification_status": "not_started",
        "notes_fa": (
            "مرجع پایه بومی برای ورودی‌ها، الزامات عمومی و کنترل انطباق. "
            "از ۱۴۰۵/۰۷/۰۱ برای قراردادهای عمومی و PPP لازم‌الاجرا اعلام شده است."
        ),
    },
    "dwa_a131_2016": {
        "id": "dwa_a131_2016",
        "adapter_id": "dwa_a131",
        "title_fa": "DWA-A 131 — طراحی تصفیه‌خانه لجن فعال تک‌مرحله‌ای",
        "title_en": "DWA-A 131 — Dimensioning of Single-stage Activated Sludge Plants",
        "publisher": "DWA",
        "edition": "2016-06",
        "year": 2016,
        "scope": "deterministic_process_sizing",
        "source_url": "https://www.dinmedia.de/en/technical-rule/dwa-a-131/255921935",
        "access": "licensed_standard",
        "implementation_status": "partial",
        "verification_status": "internal_sanity_only",
        "notes_fa": "پیاده‌سازی فعلی مقدماتی است و تا تکمیل نمونه‌های مرجع، برای طراحی نهایی تأییدشده نیست.",
    },
    "metcalf_eddy_5e_2014": {
        "id": "metcalf_eddy_5e_2014",
        "adapter_id": "metcalf_eddy",
        "title_fa": "Metcalf & Eddy — مهندسی فاضلاب: تصفیه و بازیابی منابع",
        "title_en": "Wastewater Engineering: Treatment and Resource Recovery",
        "publisher": "McGraw-Hill",
        "edition": "5th edition",
        "year": 2014,
        "scope": "engineering_practice_reference",
        "source_url": (
            "https://www.mheducation.com/highered/product/"
            "wastewater-engineering-treatment-and-resource-recovery-metcalf-and-eddy.html"
        ),
        "access": "copyrighted_book",
        "implementation_status": "planned",
        "verification_status": "not_started",
        "notes_fa": "فرمول‌ها باید با ارجاع فصل/جدول و مثال مستقل وارد شوند؛ متن کتاب در محصول کپی نمی‌شود.",
    },
    "qasim_2e_1999": {
        "id": "qasim_2e_1999",
        "adapter_id": "qasim",
        "title_fa": "قسیم — برنامه‌ریزی، طراحی و بهره‌برداری تصفیه‌خانه فاضلاب",
        "title_en": "Wastewater Treatment Plants: Planning, Design, and Operation",
        "publisher": "CRC Press",
        "edition": "2nd edition",
        "year": 1999,
        "scope": "engineering_practice_reference",
        "source_url": (
            "https://www.routledge.com/Wastewater-Treatment-Plants-Planning-Design-and-Operation-"
            "Second-Edition/Qasim/p/book/9781566766883"
        ),
        "access": "copyrighted_book",
        "implementation_status": "planned",
        "verification_status": "not_started",
        "notes_fa": "به‌عنوان بسته مرجع مستقل پیاده‌سازی و با مثال‌های عددی کنترل خواهد شد.",
    },
    "iwa_asm_family": {
        "id": "iwa_asm_family",
        "adapter_id": None,
        "title_fa": "خانواده مدل‌های لجن فعال IWA: ASM1 / ASM2d / ASM3",
        "title_en": "IWA Activated Sludge Models: ASM1 / ASM2d / ASM3",
        "publisher": "IWA Publishing",
        "edition": "Scientific and Technical Report No. 9",
        "year": 2006,
        "scope": "dynamic_simulation",
        "source_url": "https://iwaponline.com/ebooks/book/96/",
        "access": "licensed_reference",
        "implementation_status": "future_plugin",
        "verification_status": "not_started",
        "notes_fa": "موتور دینامیکی جدا از هسته طراحی مقدماتی و با benchmarkهای BSM1/BSM2 توسعه می‌یابد.",
    },
    "ten_states_2026": {
        "id": "ten_states_2026",
        "adapter_id": None,
        "title_fa": "استانداردهای پیشنهادی تأسیسات فاضلاب — Ten States",
        "title_en": "Recommended Standards for Wastewater Facilities 2026",
        "publisher": "Great Lakes–Upper Mississippi River Board",
        "edition": "2026",
        "year": 2026,
        "scope": "design_review_checklist",
        "source_url": (
            "https://www.health.state.mn.us/communities/environment/water/tenstates/standards.html"
        ),
        "access": "public_or_purchasable",
        "implementation_status": "planned",
        "verification_status": "not_started",
        "notes_fa": "برای کنترل ضوابط عمومی، افزونگی، بهره‌برداری و ایمنی؛ نه جایگزین مقررات محلی.",
    },
    "network_gravity_preliminary": {
        "id": "network_gravity_preliminary",
        "adapter_id": "network_gravity",
        "title_fa": "محاسبات مقدماتی شبکه ثقلی — مانینگ",
        "title_en": "Preliminary Gravity Sewer Sizing — Manning",
        "publisher": "WWTP Designer engineering pack",
        "edition": "0.2 experimental",
        "year": 2026,
        "scope": "preliminary_network_screening",
        "source_url": (
            "https://www.health.state.mn.us/communities/environment/water/tenstates/standards.html"
        ),
        "access": "internal_pack_with_public_guidance",
        "implementation_status": "experimental",
        "verification_status": "internal_sanity_only",
        "notes_fa": (
            "صرفاً غربالگری اولیه است؛ پروفیل هیدرولیکی، HGL، تنوع مقاطع و کنترل ضوابط محلی هنوز کامل نیست."
        ),
    },
}


def list_reference_packs() -> list[dict]:
    """Return stable, mutation-safe reference metadata for API clients."""

    return [deepcopy(pack) for pack in REFERENCE_PACKS.values()]


def get_reference_pack(reference_id: str) -> dict | None:
    pack = REFERENCE_PACKS.get(reference_id)
    return deepcopy(pack) if pack else None


def get_adapter_reference(adapter_id: str) -> dict | None:
    for pack in REFERENCE_PACKS.values():
        if pack.get("adapter_id") == adapter_id:
            return deepcopy(pack)
    return None
