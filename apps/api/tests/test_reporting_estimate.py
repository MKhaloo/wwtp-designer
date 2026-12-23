from io import BytesIO

from openpyxl import load_workbook

from app.models import BoqLine, DesignRun, Project
from app.services.estimate import map_qto_to_boq
from app.services.reports import build_excel, build_pdf


def _project(name: str = "تصفیه خانه نمونه") -> Project:
    return Project(
        name=name,
        description="گزارش کنترل کیفیت",
        capacity_m3_d=12_500,
        bod_mg_l=260,
        cod_mg_l=510,
        tss_mg_l=230,
        tn_mg_l=42,
        tp_mg_l=7.5,
        temperature_c=15,
        effluent_bod_mg_l=20,
        effluent_tss_mg_l=20,
        standard_id="dwa_a131",
        peak_factor=2.1,
    )


def _design() -> DesignRun:
    return DesignRun(
        project_id=1,
        standard_id="dwa_a131",
        run_kind="plant",
        status="partial",
        message="نیازمند بازبینی مهندس مسئول",
        input_snapshot={},
        graph_snapshot={},
        input_hash="test",
        unit_results={
            "aeration": {
                "label_fa": "حوض هوادهی",
                "volume_m3": 3_450.25,
                "oxygen_kg_d": 1_820.5,
                "qto_drivers": {"concrete_m3": 500},
            }
        },
        traces=[
            {
                "unit_type": "aeration",
                "formula_id": "aer.volume",
                "name": "حجم هوادهی",
                "equation": "V = L / (Bv * X)",
                "reference": "DWA-A 131 (2016)",
                "status": "internal_sanity_only",
                "outputs": {"volume_m3": 3_450.25},
            }
        ],
        mass_balance={},
    )


def _boq() -> list[BoqLine]:
    return [
        BoqLine(
            project_id=1,
            design_run_id=1,
            price_book_code="CONC-UNIT-AERATI",
            description="بتن ریزی حوض هوادهی - قیمت نمونه",
            unit="m3",
            quantity=500,
            unit_price=12_500_000,
            total_price=6_250_000_000,
        )
    ]


def test_network_price_families_have_explicit_nonzero_sample_prices():
    items = [
        {"code": "PIPE-LEN-PIPE", "description": "لوله", "unit": "m", "quantity": 10},
        {"code": "TRENCH-EXC-PIPE", "description": "ترانشه", "unit": "m3", "quantity": 12},
        {"code": "NET-EXC-MANHOL", "description": "خاکبرداری", "unit": "m3", "quantity": 2},
        {"code": "NET-CONC-MANHOL", "description": "بتن", "unit": "m3", "quantity": 1},
        {"code": "MH-COUNT-MANHOL", "description": "منهول", "unit": "ea", "quantity": 1},
        {"code": "NET-EQ-LIFT_S", "description": "تجهیزات", "unit": "ea", "quantity": 2},
    ]

    lines = map_qto_to_boq(items)

    assert len(lines) == len(items)
    assert all(line["unit_price"] > 0 for line in lines)
    assert all(line["total_price"] > 0 for line in lines)
    assert not any(line["description"].startswith("[فاقد قیمت]") for line in lines)


def test_unknown_price_is_never_a_silent_zero():
    [line] = map_qto_to_boq(
        [{"code": "UNMAPPED-ITEM", "description": "قلم جدید", "unit": "ea", "quantity": 3}]
    )

    assert line["unit_price"] == 0
    assert line["total_price"] == 0
    assert line["description"].startswith("[فاقد قیمت]")


def test_pdf_and_excel_reports_are_well_formed_and_excel_columns_align():
    project = _project()
    design = _design()
    boq = _boq()

    pdf = build_pdf(project, design, boq)
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 8_000

    workbook_bytes = build_excel(project, boq, design.traces, design.unit_results)
    workbook = load_workbook(BytesIO(workbook_bytes), data_only=False)

    assert workbook.sheetnames == ["Summary", "BOQ", "Units", "Traces"]
    boq_sheet = workbook["BOQ"]
    assert boq_sheet.max_column == 6
    assert [cell.value for cell in boq_sheet[1]] == [
        "Code",
        "Description",
        "Unit",
        "Qty",
        "Unit Price (IRR)",
        "Total (IRR)",
    ]
    assert [cell.value for cell in boq_sheet[2]] == [
        "CONC-UNIT-AERATI",
        "بتن ریزی حوض هوادهی - قیمت نمونه",
        "m3",
        500,
        12_500_000,
        6_250_000_000,
    ]
    assert boq_sheet.sheet_view.rightToLeft is True
    assert workbook["Units"].max_column == 3
    assert workbook["Traces"].max_column == 6


def test_excel_escapes_formula_like_user_text():
    payload = build_excel(_project("=HYPERLINK(\"https://invalid.example\")"), [], [], {})
    workbook = load_workbook(BytesIO(payload), data_only=False)

    assert workbook["Summary"]["B2"].value.startswith("'=")
