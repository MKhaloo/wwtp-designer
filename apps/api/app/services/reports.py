from __future__ import annotations

import io
import html
import json
import os
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import BoqLine, DesignRun, Project

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except ImportError:  # pragma: no cover - explicit degraded fallback
    arabic_reshaper = None
    get_display = None


_FONT_CACHE: tuple[str, str] | None = None


def _font_candidates() -> list[tuple[Path, Path]]:
    custom = os.getenv("WWTP_PDF_FONT")
    custom_bold = os.getenv("WWTP_PDF_FONT_BOLD")
    candidates: list[tuple[Path, Path]] = []
    if custom:
        candidates.append((Path(custom), Path(custom_bold or custom)))
    candidates.extend(
        [
            (
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            ),
            (Path(r"C:\Windows\Fonts\tahoma.ttf"), Path(r"C:\Windows\Fonts\tahomabd.ttf")),
            (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
        ]
    )
    return candidates


def _report_fonts() -> tuple[str, str]:
    """Register a Unicode font that can render Persian; fall back explicitly."""

    global _FONT_CACHE
    if _FONT_CACHE:
        return _FONT_CACHE
    for regular_path, bold_path in _font_candidates():
        if regular_path.exists() and bold_path.exists():
            pdfmetrics.registerFont(TTFont("WWTPUnicode", str(regular_path)))
            pdfmetrics.registerFont(TTFont("WWTPUnicodeBold", str(bold_path)))
            _FONT_CACHE = ("WWTPUnicode", "WWTPUnicodeBold")
            return _FONT_CACHE
    _FONT_CACHE = ("Helvetica", "Helvetica-Bold")
    return _FONT_CACHE


def _contains_rtl(value: object) -> bool:
    return any("\u0600" <= char <= "\u06ff" for char in str(value))


def _display_text(value: object) -> str:
    text = str(value if value is not None else "-")
    if _contains_rtl(text) and arabic_reshaper and get_display:
        return get_display(arabic_reshaper.reshape(text))
    return text


def _fmt(value: object) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:,.3f}".rstrip("0").rstrip(".")
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))
    return str(value)


def _styles() -> tuple[dict[str, ParagraphStyle], str, str]:
    regular, bold = _report_fonts()
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "WwtpTitle",
            parent=base["Title"],
            fontName=bold,
            fontSize=18,
            leading=25,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#0B5963"),
            spaceAfter=5 * mm,
        ),
        "subtitle": ParagraphStyle(
            "WwtpSubtitle",
            parent=base["BodyText"],
            fontName=regular,
            fontSize=9,
            leading=14,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#5A6A6C"),
            spaceAfter=4 * mm,
        ),
        "heading": ParagraphStyle(
            "WwtpHeading",
            parent=base["Heading2"],
            fontName=bold,
            fontSize=12,
            leading=18,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#0B5963"),
            spaceBefore=5 * mm,
            spaceAfter=2.5 * mm,
        ),
        "subheading": ParagraphStyle(
            "WwtpSubHeading",
            parent=base["Heading3"],
            fontName=bold,
            fontSize=10,
            leading=15,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#146F78"),
            spaceBefore=2.5 * mm,
            spaceAfter=1.5 * mm,
        ),
        "body_rtl": ParagraphStyle(
            "WwtpBodyRtl",
            parent=base["BodyText"],
            fontName=regular,
            fontSize=8.3,
            leading=13,
            alignment=TA_RIGHT,
        ),
        "body_ltr": ParagraphStyle(
            "WwtpBodyLtr",
            parent=base["BodyText"],
            fontName=regular,
            fontSize=8.3,
            leading=13,
            alignment=TA_LEFT,
        ),
        "small": ParagraphStyle(
            "WwtpSmall",
            parent=base["BodyText"],
            fontName=regular,
            fontSize=7.2,
            leading=10,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#465557"),
        ),
        "warning": ParagraphStyle(
            "WwtpWarning",
            parent=base["BodyText"],
            fontName=bold,
            fontSize=8,
            leading=12,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#8A4B08"),
        ),
    }
    return styles, regular, bold


def _p(value: object, styles: dict[str, ParagraphStyle], style: str | None = None) -> Paragraph:
    selected = style or ("body_rtl" if _contains_rtl(value) else "body_ltr")
    return Paragraph(html.escape(_display_text(_fmt(value))), styles[selected])


def _table_style(header: bool = False) -> TableStyle:
    commands: list[tuple] = [
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#BCD2D5")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor("#F4F8F8")]),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B7F8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#07545C")),
            ]
        )
    return TableStyle(commands)


def build_pdf(project: Project, design: DesignRun | None, boq: list[BoqLine]) -> bytes:
    """Build an auditable, Persian-capable preliminary engineering report."""

    buffer = io.BytesIO()
    styles, regular_font, _bold_font = _styles()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"WWTP Designer - {project.name}",
        author="WWTP Designer",
    )

    def on_page(pdf_canvas, document) -> None:
        pdf_canvas.saveState()
        pdf_canvas.setStrokeColor(colors.HexColor("#D7E4E5"))
        pdf_canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
        pdf_canvas.setFont(regular_font, 7)
        pdf_canvas.setFillColor(colors.HexColor("#66787A"))
        pdf_canvas.drawString(18 * mm, 8.5 * mm, "WWTP Designer - Preliminary Engineering Report")
        pdf_canvas.drawRightString(A4[0] - 18 * mm, 8.5 * mm, f"Page {document.page}")
        pdf_canvas.restoreState()

    story: list[Any] = [
        _p("دفترچه محاسبات مهندسی تصفیه خانه فاضلاب", styles, "title"),
        _p("گزارش طراحی مقدماتی - نتایج باید توسط مهندس مسئول بازبینی و تایید شوند", styles, "subtitle"),
    ]

    project_rows = [
        [_p(project.name, styles), _p("نام پروژه", styles)],
        [_p(project.standard_id, styles), _p("بسته مرجع طراحی", styles)],
        [_p(f"{project.capacity_m3_d:,.0f} m3/d", styles), _p("دبی متوسط", styles)],
        [_p(f"{getattr(project, 'peak_factor', 2.0):.2f}", styles), _p("ضریب پیک", styles)],
        [_p(f"{project.bod_mg_l:g} / {project.cod_mg_l:g} / {project.tss_mg_l:g} mg/L", styles), _p("BOD / COD / TSS ورودی", styles)],
        [_p(f"{project.tn_mg_l:g} / {project.tp_mg_l:g} mg/L", styles), _p("TN / TP ورودی", styles)],
        [_p(f"{project.effluent_bod_mg_l:g} / {project.effluent_tss_mg_l:g} mg/L", styles), _p("اهداف BOD / TSS خروجی", styles)],
    ]
    project_table = Table(project_rows, colWidths=[105 * mm, 50 * mm], hAlign="RIGHT")
    project_table.setStyle(_table_style())
    story.extend([project_table, Spacer(1, 3 * mm)])

    if design:
        status = str(design.status or "unknown")
        status_text = f"وضعیت محاسبات: {status} - {design.message or ''}"
        is_success = status.lower() in {"ok", "ready", "complete", "completed"}
        status_table = Table([[_p(status_text, styles, "body_rtl" if is_success else "warning")]], colWidths=[155 * mm])
        status_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E4F4E8") if is_success else colors.HexColor("#FFF4D8")),
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#6AA878") if is_success else colors.HexColor("#D8A24C")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.extend([status_table, _p("نتایج طراحی واحدها", styles, "heading")])

        for unit_type, payload in (design.unit_results or {}).items():
            label = payload.get("label_fa") or unit_type
            rows = [[_p("مقدار", styles), _p("پارامتر / نتیجه", styles)]]
            for key, value in payload.items():
                if key in {"label_fa", "params_used", "qto_drivers", "stream_out"}:
                    continue
                rows.append([_p(value, styles), _p(key, styles)])
            if len(rows) == 1:
                rows.append([_p("-", styles), _p("نتیجه ای ثبت نشده", styles)])
            unit_table = Table(rows, colWidths=[79 * mm, 76 * mm], repeatRows=1, hAlign="RIGHT")
            unit_table.setStyle(_table_style(header=True))
            story.append(KeepTogether([_p(f"{label} ({unit_type})", styles, "subheading"), unit_table]))

        mass_balance = design.mass_balance or {}
        pollutant_loads = mass_balance.get("pollutant_loads") or []
        if pollutant_loads:
            story.append(_p("بار جرمی آلاینده‌ها", styles, "heading"))
            load_rows = [[
                _p("آلاینده", styles),
                _p("ورودی kg/d", styles),
                _p("خروجی kg/d", styles),
                _p("حذف kg/d", styles),
                _p("حذف %", styles),
            ]]
            for item in pollutant_loads:
                load_rows.append([
                    _p(item.get("label_fa") or item.get("parameter"), styles),
                    _p(item.get("influent_kg_d"), styles),
                    _p(item.get("effluent_kg_d"), styles),
                    _p(item.get("removed_kg_d"), styles),
                    _p(item.get("removal_percent"), styles),
                ])
            load_table = Table(load_rows, colWidths=[30 * mm, 31 * mm, 31 * mm, 31 * mm, 25 * mm], repeatRows=1, hAlign="RIGHT")
            load_table.setStyle(_table_style(header=True))
            story.extend([load_table, Spacer(1, 2 * mm)])
            if mass_balance.get("coverage_note"):
                story.append(_p(mass_balance["coverage_note"], styles, "warning"))

        profile = mass_balance.get("hydraulic_profile") or {}
        segments = profile.get("segments") or []
        if segments:
            story.extend([PageBreak(), _p("پروفیل هیدرولیکی مقدماتی شبکه", styles, "heading")])
            story.append(_p(
                f"روش: {profile.get('method', '-')} · تعداد لوله: {profile.get('pipe_count', 0)} · طول کل: {_fmt(profile.get('total_length_m'))} m",
                styles,
                "body_ltr",
            ))
            profile_rows = [[
                _p("لوله", styles), _p("DN mm", styles), _p("Q L/s", styles),
                _p("شیب", styles), _p("V m/s", styles), _p("y/D", styles),
                _p("کف ابتدا m", styles), _p("کف انتها m", styles),
                _p("سطح آب ابتدا m", styles), _p("سطح آب انتها m", styles),
            ]]
            for item in segments:
                profile_rows.append([
                    _p(item.get("label") or item.get("node_id"), styles),
                    _p(item.get("diameter_mm"), styles),
                    _p(item.get("design_flow_lps"), styles),
                    _p(item.get("slope"), styles),
                    _p(item.get("velocity_mps"), styles),
                    _p(item.get("fill_ratio"), styles),
                    _p(item.get("hydraulic_status"), styles),
                    _p(item.get("upstream_invert_m"), styles),
                    _p(item.get("downstream_invert_m"), styles),
                    _p(item.get("water_level_start_m"), styles),
                    _p(item.get("water_level_end_m"), styles),
                ])
            profile_table = Table(
                profile_rows,
                colWidths=[20 * mm, 12 * mm, 13 * mm, 11 * mm, 12 * mm, 10 * mm, 17 * mm, 17 * mm, 15 * mm, 17 * mm, 17 * mm],
                repeatRows=1,
                hAlign="RIGHT",
            )
            profile_table.setStyle(_table_style(header=True))
            story.extend([profile_table, Spacer(1, 2 * mm)])
            for warning in profile.get("warnings") or []:
                story.append(_p(f"هشدار: {warning}", styles, "warning"))
            for limitation in profile.get("limitations") or []:
                story.append(_p(f"محدودیت: {limitation}", styles, "small"))

        traces = list(design.traces or [])
        if traces:
            story.extend([PageBreak(), _p("ردپای محاسبات و مراجع", styles, "heading")])
            for trace_item in traces[:60]:
                trace_rows = [
                    [_p(trace_item.get("formula_id", "-"), styles), _p("شناسه فرمول", styles)],
                    [_p(trace_item.get("name", "-"), styles), _p("شرح", styles)],
                    [_p(trace_item.get("equation", "-"), styles), _p("رابطه", styles)],
                    [_p(trace_item.get("reference", "-"), styles), _p("مرجع", styles)],
                    [_p(trace_item.get("status", "-"), styles), _p("وضعیت اعتبار", styles)],
                    [_p(trace_item.get("outputs", {}), styles, "small"), _p("خروجی ثبت شده", styles)],
                ]
                trace_table = Table(trace_rows, colWidths=[116 * mm, 39 * mm], hAlign="RIGHT")
                trace_table.setStyle(_table_style())
                story.append(KeepTogether([trace_table, Spacer(1, 2.5 * mm)]))

    story.extend([PageBreak(), _p("متره و برآورد مقدماتی", styles, "heading")])
    boq_rows = [
        [
            _p("مبلغ", styles),
            _p("بهای واحد", styles),
            _p("مقدار", styles),
            _p("واحد", styles),
            _p("شرح", styles),
            _p("کد", styles),
        ]
    ]
    total = 0.0
    for row in boq:
        total += float(row.total_price or 0)
        boq_rows.append(
            [
                _p(f"{row.total_price:,.0f}", styles),
                _p(f"{row.unit_price:,.0f}", styles),
                _p(_fmt(row.quantity), styles),
                _p(row.unit, styles),
                _p(row.description, styles),
                _p(row.price_book_code, styles),
            ]
        )
    if len(boq_rows) == 1:
        boq_rows.append([_p("-", styles)] * 6)
    boq_table = Table(
        boq_rows,
        colWidths=[29 * mm, 27 * mm, 18 * mm, 14 * mm, 47 * mm, 20 * mm],
        repeatRows=1,
        hAlign="RIGHT",
    )
    boq_table.setStyle(_table_style(header=True))
    story.extend(
        [
            boq_table,
            Spacer(1, 3 * mm),
            _p(f"جمع کل نمونه: {total:,.0f} ریال", styles, "subheading"),
            _p(
                "هشدار: قیمت ها نمونه و برای مقایسه گزینه های مقدماتی هستند. برآورد قراردادی باید با فهرست بهای سال پروژه، شاخص تعدیل، ضرایب منطقه و پیشنهادهای تامین کنندگان به روز شود.",
                styles,
                "warning",
            ),
        ]
    )

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return buffer.getvalue()


def _excel_safe(value: Any) -> Any:
    if isinstance(value, str) and value[:1] in {"=", "+", "-", "@"}:
        return "'" + value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _style_sheet(ws, widths: list[int], *, freeze: str | None = None) -> None:
    ws.sheet_view.rightToLeft = True
    if freeze:
        ws.freeze_panes = freeze
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0B7F8A")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for idx, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)


def build_excel(
    project: Project,
    boq: list[BoqLine],
    traces: list[dict[str, Any]] | None = None,
    unit_results: dict | None = None,
    mass_balance: dict | None = None,
) -> bytes:
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    summary.append(["Field", "Value"])
    for label, value in (
        ("Project", project.name),
        ("Standard", project.standard_id),
        ("Qavg (m3/d)", project.capacity_m3_d),
        ("Peak factor", getattr(project, "peak_factor", 2.0)),
        ("BOD/COD/TSS (mg/L)", f"{project.bod_mg_l}/{project.cod_mg_l}/{project.tss_mg_l}"),
        ("Effluent BOD/TSS (mg/L)", f"{project.effluent_bod_mg_l}/{project.effluent_tss_mg_l}"),
    ):
        summary.append([label, _excel_safe(value)])
    _style_sheet(summary, [30, 55], freeze="A2")

    ws = wb.create_sheet("BOQ")
    ws.append(["Code", "Description", "Unit", "Qty", "Unit Price (IRR)", "Total (IRR)"])
    for row in boq:
        ws.append(
            [
                _excel_safe(row.price_book_code),
                _excel_safe(row.description),
                row.unit,
                row.quantity,
                row.unit_price,
                row.total_price,
            ]
        )
    _style_sheet(ws, [22, 55, 12, 16, 20, 22], freeze="A2")
    for row in ws.iter_rows(min_row=2, min_col=4, max_col=6):
        for cell in row:
            cell.number_format = "#,##0.00"

    ws2 = wb.create_sheet("Units")
    ws2.append(["unit_type", "key", "value"])
    for unit, payload in (unit_results or {}).items():
        for key, value in payload.items():
            ws2.append([_excel_safe(unit), _excel_safe(key), _excel_safe(value)])
    _style_sheet(ws2, [25, 32, 80], freeze="A2")

    ws3 = wb.create_sheet("Traces")
    ws3.append(["unit_type", "formula_id", "name", "reference", "status", "outputs"])
    for trace_item in traces or []:
        ws3.append(
            [
                _excel_safe(trace_item.get("unit_type")),
                _excel_safe(trace_item.get("formula_id")),
                _excel_safe(trace_item.get("name")),
                _excel_safe(trace_item.get("reference")),
                _excel_safe(trace_item.get("status")),
                _excel_safe(trace_item.get("outputs")),
            ]
        )
    _style_sheet(ws3, [22, 35, 35, 55, 18, 70], freeze="A2")

    analysis = mass_balance or {}
    pollutant_loads = analysis.get("pollutant_loads") or []
    if pollutant_loads:
        ws4 = wb.create_sheet("Mass Balance")
        ws4.append(["Parameter", "Influent (mg/L)", "Effluent (mg/L)", "Influent (kg/d)", "Effluent (kg/d)", "Removed (kg/d)", "Removal (%)"])
        for item in pollutant_loads:
            ws4.append([
                _excel_safe(item.get("parameter")),
                item.get("influent_mg_l"),
                item.get("effluent_mg_l"),
                item.get("influent_kg_d"),
                item.get("effluent_kg_d"),
                item.get("removed_kg_d"),
                item.get("removal_percent"),
            ])
        _style_sheet(ws4, [18, 20, 20, 22, 22, 20, 16], freeze="A2")
        if analysis.get("coverage_note"):
            ws4.append(["Coverage note", _excel_safe(analysis["coverage_note"])])
    
    profile = analysis.get("hydraulic_profile") or {}
    segments = profile.get("segments") or []
    if segments:
        ws5 = wb.create_sheet("Hydraulic Profile")
        ws5.append([
            "Node ID", "Pipe", "Upstream", "Downstream", "Length (m)", "DN (mm)",
            "Q (L/s)", "Slope (m/m)", "Manning n", "Velocity (m/s)", "Depth (m)",
            "Fill ratio", "Full Q (L/s)", "Max free-surface Q (L/s)",
            "Upstream invert (m)", "Downstream invert (m)", "Water level start (m)",
            "Water level end (m)", "Hydraulic status", "Warnings",
        ])
        for item in segments:
            ws5.append([
                _excel_safe(item.get("node_id")),
                _excel_safe(item.get("label")),
                _excel_safe(item.get("upstream_label")),
                _excel_safe(item.get("downstream_label")),
                item.get("length_m"),
                item.get("diameter_mm"),
                item.get("design_flow_lps"),
                item.get("slope"),
                item.get("manning_n"),
                item.get("velocity_mps"),
                item.get("depth_m"),
                item.get("fill_ratio"),
                item.get("full_flow_lps"),
                item.get("max_partial_flow_lps"),
                item.get("upstream_invert_m"),
                item.get("downstream_invert_m"),
                item.get("water_level_start_m"),
                item.get("water_level_end_m"),
                _excel_safe(item.get("hydraulic_status")),
                _excel_safe("؛ ".join(item.get("warnings") or [])),
            ])
        _style_sheet(ws5, [18, 22, 22, 22, 14, 12, 12, 14, 12, 15, 13, 13, 16, 22, 20, 20, 22, 22, 18, 60], freeze="A2")

        flow_rows = profile.get("flow_balance") or []
        if flow_rows:
            ws6 = wb.create_sheet("Junction Balance")
            ws6.append(["Node ID", "Node", "Incoming (L/s)", "Lateral (L/s)", "Outgoing (L/s)", "Residual (L/s)", "Tolerance (L/s)", "Status", "Warnings"])
            for item in flow_rows:
                ws6.append([
                    _excel_safe(item.get("node_id")),
                    _excel_safe(item.get("label")),
                    item.get("incoming_lps"),
                    item.get("lateral_inflow_lps"),
                    item.get("outgoing_lps"),
                    item.get("residual_lps"),
                    item.get("tolerance_lps"),
                    _excel_safe(item.get("status")),
                    _excel_safe("؛ ".join(item.get("warnings") or [])),
                ])
            _style_sheet(ws6, [18, 24, 18, 18, 18, 18, 18, 14, 60], freeze="A2")

    node_results = analysis.get("node_results") or {}
    if node_results:
        ws7 = wb.create_sheet("Network Node Results")
        ws7.append(["Node ID", "Node", "Unit Type", "Result", "Value"])
        for node_id, payload in node_results.items():
            result_keys = set(payload) - {"node_id", "node_label", "unit_type", "label_fa", "params_used", "qto_drivers", "stream_out"}
            for key in sorted(result_keys):
                ws7.append([
                    _excel_safe(node_id),
                    _excel_safe(payload.get("node_label")),
                    _excel_safe(payload.get("unit_type")),
                    _excel_safe(key),
                    _excel_safe(payload.get(key)),
                ])
        _style_sheet(ws7, [18, 28, 22, 32, 60], freeze="A2")

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
