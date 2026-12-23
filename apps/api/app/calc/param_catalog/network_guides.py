from app.calc.param_catalog.types import FormulaGuide, UnitGuide

F = FormulaGuide

NETWORK_GUIDES: dict[str, UnitGuide] = {
    "manhole": UnitGuide(
        summary_fa="نقطه دسترسی و اتصال در شبکه جمع‌آوری فاضلاب.",
        purpose_fa="بازرسی، نگهداری، تغییر جهت و اتصال انشعابات.",
        how_it_works_fa="منهول در تراز زمین قرار می‌گیرد و کف آن با تراز لوله هماهنگ است. عمق از اختلاف تراز زمین و کف به‌دست می‌آید.",
        tips_fa=["در معابر پرتردد دریچه heavy استفاده شود.", "اختلاف تراز ورودی/خروجی را برای افت لحاظ کنید."],
        formulas=[
            F(name_fa="عمق منهول", equation="H = Z_ground − Z_invert", meaning_fa="عمق مفید دسترسی.", variables_fa="Z بر حسب متر"),
        ],
    ),
    "pipe": UnitGuide(
        summary_fa="لوله ثقلی انتقال فاضلاب بین منهول‌ها.",
        purpose_fa="انتقال هیدرولیکی با سرعت خودشوینده و پرشدگی مجاز.",
        how_it_works_fa="با شیب و زبری مانینگ، ظرفیت و سرعت تقریبی محاسبه می‌شود و با دبی طراحی مقایسه می‌گردد.",
        tips_fa=["حداقل سرعت حدود ۰.۶ m/s هدف‌گذاری شود.", "پرشدگی طراحی معمولاً زیر ۰.۷–۰.۸ است."],
        formulas=[
            F(name_fa="مانینگ (پر)", equation="Q = (1/n)·A·R^(2/3)·S^(1/2)", meaning_fa="دبی ظرفیت مقطع پر.", variables_fa="n زبری · A سطح · R شعاع هیدرولیکی · S شیب"),
            F(name_fa="سرعت", equation="V = Q / A", meaning_fa="سرعت متوسط مقطع.", variables_fa="Q m³/s · A m²"),
        ],
    ),
    "outfall": UnitGuide(
        summary_fa="نقطه پایان شبکه و تحویل به تصفیه‌خانه یا پذیرنده.",
        purpose_fa="اتصال هیدرولیکی ایمن و قابل اندازه‌گیری.",
        how_it_works_fa="تراز کف تحویل باید با ورودی واحد بعدی سازگار باشد.",
        tips_fa=["امکان نمونه‌برداری و اندازه‌گیری دبی را پیش‌بینی کنید."],
        formulas=[],
    ),
    "lift_station": UnitGuide(
        summary_fa="ایستگاه بالابر برای عبور از محدودیت تراز.",
        purpose_fa="پمپاژ فاضلاب وقتی مسیر ثقلی ممکن نیست.",
        how_it_works_fa="چاه تر ذخیره کوتاه‌مدت می‌سازد و پمپ‌های duty/standby جریان را به تراز بالاتر می‌فرستند.",
        tips_fa=["حداقل یک پمپ آماده الزامی است.", "سیستم هشدار سیلاب ضروری است."],
        formulas=[
            F(name_fa="توان", equation="P = ρ g Q H / η", meaning_fa="توان تقریبی پمپ.", variables_fa="Q m³/s · H m"),
        ],
    ),
}
