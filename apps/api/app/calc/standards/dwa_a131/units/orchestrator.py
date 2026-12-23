from __future__ import annotations

from app.calc.base import DesignInput, DesignResult, UnitDesignResult
from app.calc.param_catalog.catalog import merge_params
from app.calc.standards.dwa_a131.units import modules as m
from app.calc.standards.dwa_a131.units.common import trace


def run_asp_train(data: DesignInput) -> DesignResult:
    stream = {
        "q_m3_d": data.q_avg,
        "bod_mg_l": data.bod_mg_l,
        "cod_mg_l": data.cod_mg_l,
        "tss_mg_l": data.tss_mg_l,
        "tn_mg_l": data.tn_mg_l,
        "tp_mg_l": data.tp_mg_l,
    }
    units: list[UnitDesignResult] = []

    peak_tr = trace(
        "dwa.a131.flow.peak",
        "دبی‌های طراحی",
        "Q_peak = Q × f_peak ; Q_min = Q × f_min",
        "plant",
        {"Q": data.q_avg, "f_peak": data.peak_factor, "f_min": data.q_min_factor},
        {"Q_peak": data.q_peak, "Q_min": data.q_min, "T_design": data.t_design},
        f"elevation={data.elevation_m} m",
        {"Q": "m3/d"},
        {"Q_peak": "m3/d"},
        status="partial",
    )

    screen = m.design_screen(data, stream)
    units.append(screen)
    stream = screen.stream_out

    grit = m.design_grit(data, stream)
    units.append(grit)
    stream = grit.stream_out

    primary = m.design_primary(data, stream)
    units.append(primary)
    stream = primary.stream_out

    aeration = m.design_aeration(data, stream)
    units.append(aeration)
    stream = aeration.stream_out
    mlss = float(aeration.params_used.get("mlss_mg_l", 3500))

    secondary = m.design_secondary(data, stream, mlss=mlss)
    units.append(secondary)
    stream = secondary.stream_out

    ras = m.design_ras(data, stream)
    units.append(ras)
    was = float(ras.results.get("was_flow_m3_d", 0))

    thickener = m.design_thickener(data, stream, was_m3_d=was, was_solids_pct=0.8)
    units.append(thickener)
    sludge = float(thickener.results.get("underflow_m3_d", was * 0.25))

    digester = m.design_digester(data, stream, sludge_m3_d=max(sludge, was * 0.2))
    units.append(digester)

    disinfection = m.design_disinfection(data, stream)
    units.append(disinfection)
    stream = disinfection.stream_out

    # optional generic pump station using defaults
    pump = m.design_pump(data, stream)
    units.append(pump)

    unit_results = {u.unit_type: u.to_dict() for u in units}
    all_traces = [peak_tr] + [t for u in units for t in u.traces]

    pollutant_loads = []
    for parameter, label, influent_concentration, effluent_concentration in (
        ("BOD", "BOD₅", data.bod_mg_l, stream.get("bod_mg_l")),
        ("COD", "COD", data.cod_mg_l, stream.get("cod_mg_l")),
        ("TSS", "TSS", data.tss_mg_l, stream.get("tss_mg_l")),
    ):
        if effluent_concentration is None:
            continue
        influent_load = data.q_avg * float(influent_concentration) / 1000.0
        effluent_load = data.q_avg * float(effluent_concentration) / 1000.0
        removed_load = influent_load - effluent_load
        pollutant_loads.append({
            "parameter": parameter,
            "label_fa": label,
            "influent_mg_l": float(influent_concentration),
            "effluent_mg_l": float(effluent_concentration),
            "influent_kg_d": influent_load,
            "effluent_kg_d": effluent_load,
            "removed_kg_d": removed_load,
            "removal_percent": (
                removed_load / influent_load * 100.0
                if influent_load > 0 else None
            ),
        })

    mass_balance = {
        "status": "partial",
        "flow_m3_d": data.q_avg,
        "flow_peak_m3_d": data.q_peak,
        "influent": {
            "Q": data.q_avg,
            "BOD": data.bod_mg_l,
            "COD": data.cod_mg_l,
            "TSS": data.tss_mg_l,
        },
        "after_primary": {
            "BOD": primary.stream_out.get("bod_mg_l"),
            "TSS": primary.stream_out.get("tss_mg_l"),
        },
        "effluent": {
            "BOD": stream.get("bod_mg_l"),
            "COD": stream.get("cod_mg_l"),
            "TSS": stream.get("tss_mg_l"),
        },
        "pollutant_loads": pollutant_loads,
        "sludge": {
            "WAS_m3_d": was,
            "thickened_m3_d": sludge,
        },
        "coverage_note": (
            "بار جرمی BOD، COD و TSS از دبی متوسط و غلظت‌های مدل مقدماتی محاسبه شده است. "
            "موازنه کامل جامدات، نیتروژن، فسفر، جریان‌های برگشتی و گاز هاضم در این نسخه بسته نمی‌شود."
        ),
    }

    return DesignResult(
        standard_id="dwa_a131",
        status="partial",
        message=(
            "طراحی واحدبه‌واحد مسیر DWA/ASP با برگه پارامتر و درایور متره اجرا شد. "
            "روابط مستند و قابل ردگیری‌اند؛ تکمیل سینتیک کامل A 131 در نسخه‌های بعد."
        ),
        unit_results=unit_results,
        traces=all_traces,
        mass_balance=mass_balance,
    )


def default_unit_params() -> dict[str, dict]:
    types = [
        "screen",
        "grit",
        "primary_clarifier",
        "aeration",
        "secondary_clarifier",
        "ras",
        "thickener",
        "digester",
        "disinfection",
        "pump",
    ]
    return {t: merge_params("dwa_a131", t, None) for t in types}
