"""Per-unit design calculators for municipal ASP (DWA path)."""

from __future__ import annotations

from typing import Any

from app.calc.base import DesignInput, UnitDesignResult
from app.calc.standards.dwa_a131.units.common import (
    civil_from_volume,
    eq_diameter,
    params,
    round_map,
    trace,
)

STD = "dwa_a131"


def design_screen(data: DesignInput, stream: dict[str, float]) -> UnitDesignResult:
    p = params(STD, "screen", data.unit_params)
    q_peak_m3_s = data.q_peak / 86400.0
    n = int(p["n_channels"])
    v = float(p["approach_velocity_mps"])
    depth = float(p["channel_depth_m"])
    width = (q_peak_m3_s / n) / (v * depth) if v * depth else 0.0
    length = max(4.0, width * 3.0)
    headloss = 0.15 + 0.05 * (20.0 / max(float(p["bar_spacing_mm"]), 1.0))
    screenings = data.q_avg * float(p["screenings_rate_l_per_1000m3"]) / 1e6
    channel_vol = n * width * depth * length
    civil = {
        "concrete_m3": channel_vol * 0.35,
        "excavation_m3": channel_vol * 1.5,
    }
    results = round_map(
        {
            "channel_width_m": width,
            "channel_length_m": length,
            "water_depth_m": depth * 0.75,
            "headloss_m": headloss,
            "screenings_m3_d": screenings,
            "equipment_count": float(n),
            **civil,
        }
    )
    tr = [
        trace(
            "dwa.screen.channel_width",
            "عرض کانال آشغالگیر",
            "W = (Q_peak/n) / (v × h)",
            "screen",
            {"Q_peak_m3_s": q_peak_m3_s, "n": n, "v": v, "h": depth},
            {"W_m": results["channel_width_m"]},
            f"type={p['screen_type']}; bar_spacing={p['bar_spacing_mm']} mm",
            {"Q": "m3/s", "v": "m/s", "h": "m"},
            {"W": "m"},
        )
    ]
    return UnitDesignResult(
        unit_type="screen",
        label_fa="آشغالگیر",
        params_used=p,
        results=results,
        qto_drivers=round_map({**civil, "equipment_count": float(n)}),
        traces=tr,
        stream_out=dict(stream),
    )


def design_grit(data: DesignInput, stream: dict[str, float]) -> UnitDesignResult:
    p = params(STD, "grit", data.unit_params)
    hrt_h = float(p["hrt_min"]) / 60.0
    n = int(p["n_units"])
    depth = float(p["depth_m"])
    volume = data.q_peak / 24.0 * hrt_h
    vol_each = volume / n
    area = vol_each / depth
    # length from horizontal velocity at peak per unit
    q_each = (data.q_peak / 86400.0) / n
    v_h = float(p["horizontal_velocity_mps"])
    width = area / max((vol_each / (area * v_h)) if area and v_h else 1.0, 0.1) if False else None
    # simpler rectangular: L = V/(W*H) with W from area/L approx square
    length = (area) ** 0.5 * 2.5
    width_m = area / length if length else 0.0
    grit_prod = data.q_avg * 0.03 / 1000.0  # ~0.03 m3/1000m3 typical
    civil = civil_from_volume(volume, depth)
    results = round_map(
        {
            "volume_m3": volume,
            "surface_area_m2": area * n,
            "length_m": length,
            "width_m": width_m,
            "grit_production_m3_d": grit_prod,
            "equipment_count": float(n),
            "concrete_m3": civil["concrete_m3"],
            "excavation_m3": civil["excavation_m3"],
        }
    )
    tr = [
        trace(
            "dwa.grit.volume",
            "حجم دانه‌گیر",
            "V = Q_peak × HRT",
            "grit",
            {"Q_peak": data.q_peak, "HRT_h": hrt_h, "n": n},
            {"V_m3": results["volume_m3"]},
            f"type={p['grit_type']}",
            {"Q": "m3/d", "HRT": "h"},
            {"V": "m3"},
        )
    ]
    return UnitDesignResult(
        unit_type="grit",
        label_fa="دانه‌گیر",
        params_used=p,
        results=results,
        qto_drivers=round_map(
            {
                "concrete_m3": civil["concrete_m3"],
                "excavation_m3": civil["excavation_m3"],
                "formwork_m2": civil["formwork_m2"],
                "equipment_count": float(n),
            }
        ),
        traces=tr,
        stream_out=dict(stream),
    )


def design_primary(data: DesignInput, stream: dict[str, float]) -> UnitDesignResult:
    p = params(STD, "primary_clarifier", data.unit_params)
    if not p.get("enabled", True):
        out = dict(stream)
        return UnitDesignResult(
            unit_type="primary_clarifier",
            label_fa="ته‌نشینی اولیه (غیرفعال)",
            params_used=p,
            results={"enabled": False, "area_total_m2": 0, "volume_m3": 0},
            qto_drivers={},
            traces=[],
            stream_out=out,
        )
    sor = float(p["surface_overflow_m3_m2_d"])
    n = int(p["n_units"])
    swd = float(p["side_water_depth_m"])
    area_total = data.q_avg / sor if sor else 0.0
    area_each = area_total / n
    volume = area_total * swd
    bod_out = stream["bod_mg_l"] * (1 - float(p["bod_removal_frac"]))
    tss_out = stream["tss_mg_l"] * (1 - float(p["tss_removal_frac"]))
    civil = civil_from_volume(volume, swd)
    results = round_map(
        {
            "area_total_m2": area_total,
            "area_each_m2": area_each,
            "diameter_m": eq_diameter(area_each),
            "volume_m3": volume,
            "bod_out_mg_l": bod_out,
            "tss_out_mg_l": tss_out,
            "concrete_m3": civil["concrete_m3"],
            "excavation_m3": civil["excavation_m3"],
            "equipment_count": float(n),
        }
    )
    tr = [
        trace(
            "dwa.primary.area",
            "سطح ته‌نشینی اولیه",
            "A = Q / q_A",
            "primary_clarifier",
            {"Q": data.q_avg, "q_A": sor},
            {"A_m2": results["area_total_m2"]},
            f"SWD={swd} m; n={n}",
            {"Q": "m3/d", "q_A": "m3/(m2·d)"},
            {"A": "m2"},
        )
    ]
    out = dict(stream)
    out["bod_mg_l"] = bod_out
    out["tss_mg_l"] = tss_out
    out["cod_mg_l"] = stream.get("cod_mg_l", data.cod_mg_l) * (1 - float(p["bod_removal_frac"]) * 0.8)
    return UnitDesignResult(
        unit_type="primary_clarifier",
        label_fa="ته‌نشینی اولیه",
        params_used=p,
        results=results,
        qto_drivers=round_map(
            {
                "concrete_m3": civil["concrete_m3"],
                "excavation_m3": civil["excavation_m3"],
                "formwork_m2": civil["formwork_m2"],
                "equipment_count": float(n),
            }
        ),
        traces=tr,
        stream_out=out,
    )


def design_aeration(data: DesignInput, stream: dict[str, float]) -> UnitDesignResult:
    p = params(STD, "aeration", data.unit_params)
    bod = stream["bod_mg_l"]
    bod_load = data.q_avg * bod / 1000.0  # kg/d
    mlss = float(p["mlss_mg_l"])
    fm_target = float(p["f_m_kg_kg_d"])
    # Volume from F/M: FM = (Q*BOD/1000) / (MLSS/1000 * V) => V = BOD_load / (FM * MLSS/1000)
    volume = bod_load / (fm_target * mlss / 1000.0) if fm_target and mlss else 0.0
    hrt_h = volume / data.q_avg * 24.0 if data.q_avg else 0.0
    fm_check = bod_load / (mlss / 1000.0 * volume) if volume and mlss else 0.0
    o2 = bod_load * float(p["oxygen_req_kg_o2_kg_bod"])
    power = o2 / 24.0 / float(p["soe_kg_kwh"]) if p["soe_kg_kwh"] else 0.0
    swd = float(p["side_water_depth_m"])
    n = int(p["n_basins"])
    civil = civil_from_volume(volume, swd)
    results = round_map(
        {
            "volume_m3": volume,
            "hrt_h": hrt_h,
            "fm_check": fm_check,
            "oxygen_kg_d": o2,
            "air_power_kw": power,
            "surface_area_m2": civil["surface_area_m2"],
            "concrete_m3": civil["concrete_m3"],
            "excavation_m3": civil["excavation_m3"],
            "formwork_m2": civil["formwork_m2"],
            "equipment_count": float(max(n, 2)),
            "sludge_age_d": float(p["sludge_age_d"]),
            "mlss_mg_l": mlss,
        }
    )
    tr = [
        trace(
            "dwa.aeration.volume_fm",
            "حجم هوادهی از F/M",
            "V = (Q·BOD/1000) / (F/M · MLSS/1000)",
            "aeration",
            {"Q": data.q_avg, "BOD": bod, "FM": fm_target, "MLSS": mlss, "SRT": p["sludge_age_d"]},
            {"V": results["volume_m3"], "HRT_h": results["hrt_h"], "FM_check": results["fm_check"]},
            "Simplified ASP sizing pending full DWA-A 131 kinetics",
            {"Q": "m3/d", "BOD": "mg/L", "MLSS": "mg/L"},
            {"V": "m3"},
        ),
        trace(
            "dwa.aeration.oxygen",
            "نیاز اکسیژن",
            "O2 = BOD_load × f_O2",
            "aeration",
            {"BOD_load": bod_load, "f_O2": p["oxygen_req_kg_o2_kg_bod"]},
            {"O2_kg_d": results["oxygen_kg_d"], "P_kW": results["air_power_kw"]},
            f"SOE={p['soe_kg_kwh']} kg/kWh",
            {"BOD_load": "kg/d"},
            {"O2": "kg/d", "P": "kW"},
        ),
    ]
    out = dict(stream)
    # approximate effluent before clarifier (soluble)
    out["bod_mg_l"] = min(bod, max(data.effluent_bod_mg_l * 1.5, bod * 0.15))
    return UnitDesignResult(
        unit_type="aeration",
        label_fa="حوض هوادهی",
        params_used=p,
        results=results,
        qto_drivers=round_map(
            {
                "concrete_m3": civil["concrete_m3"],
                "excavation_m3": civil["excavation_m3"],
                "formwork_m2": civil["formwork_m2"],
                "equipment_count": float(max(n, 2)),
            }
        ),
        traces=tr,
        stream_out=out,
    )


def design_secondary(data: DesignInput, stream: dict[str, float], mlss: float) -> UnitDesignResult:
    p = params(STD, "secondary_clarifier", data.unit_params)
    sor = float(p["surface_overflow_m3_m2_h"])
    n = int(p["n_units"])
    swd = float(p["side_water_depth_m"])
    area = (data.q_avg / 24.0) / sor if sor else 0.0
    # solids loading check
    slr = float(p["solids_loading_kg_m2_h"])
    area_slr = (data.q_avg / 24.0 * mlss / 1000.0) / slr if slr else 0.0
    area = max(area, area_slr)
    area_each = area / n
    volume = area * swd
    civil = civil_from_volume(volume, swd)
    results = round_map(
        {
            "area_m2": area,
            "area_each_m2": area_each,
            "equiv_diameter_m": eq_diameter(area_each),
            "volume_m3": volume,
            "concrete_m3": civil["concrete_m3"],
            "excavation_m3": civil["excavation_m3"],
            "equipment_count": float(n),
        }
    )
    tr = [
        trace(
            "dwa.secondary.area",
            "سطح ته‌نشینی ثانویه",
            "A = max(Q/24/q_A, (Q/24·MLSS/1000)/SLR)",
            "secondary_clarifier",
            {"Q": data.q_avg, "q_A": sor, "MLSS": mlss, "SLR": slr},
            {"A_m2": results["area_m2"], "D_eq": results["equiv_diameter_m"]},
            f"n={n}; SWD={swd}",
            {"Q": "m3/d", "q_A": "m3/(m2·h)"},
            {"A": "m2"},
        )
    ]
    out = dict(stream)
    out["bod_mg_l"] = data.effluent_bod_mg_l
    out["tss_mg_l"] = data.effluent_tss_mg_l
    return UnitDesignResult(
        unit_type="secondary_clarifier",
        label_fa="ته‌نشینی ثانویه",
        params_used=p,
        results=results,
        qto_drivers=round_map(
            {
                "concrete_m3": civil["concrete_m3"],
                "excavation_m3": civil["excavation_m3"],
                "formwork_m2": civil["formwork_m2"],
                "equipment_count": float(n),
            }
        ),
        traces=tr,
        stream_out=out,
    )


def design_ras(data: DesignInput, stream: dict[str, float]) -> UnitDesignResult:
    p = params(STD, "ras", data.unit_params)
    ras = data.q_avg * float(p["ras_ratio"])
    was = data.q_avg * float(p["was_frac_of_q"])
    n_ras = int(p["n_ras_pumps"])
    n_was = int(p["n_was_pumps"])
    # N-1 capacity for peak RAS
    pump_cap = (ras * data.peak_factor / 24.0) / max(n_ras - 1, 1)
    results = round_map(
        {
            "ras_flow_m3_d": ras,
            "was_flow_m3_d": was,
            "pump_capacity_m3_h": pump_cap,
            "equipment_count": float(n_ras + n_was),
            "ratio": float(p["ras_ratio"]),
        }
    )
    tr = [
        trace(
            "dwa.ras.flow",
            "دبی برگشت لجن",
            "Q_ras = Q × R",
            "ras",
            {"Q": data.q_avg, "R": p["ras_ratio"]},
            {"Q_ras": results["ras_flow_m3_d"], "Q_was": results["was_flow_m3_d"]},
            f"pumps RAS={n_ras}, WAS={n_was}",
            {"Q": "m3/d"},
            {"Q_ras": "m3/d"},
        )
    ]
    return UnitDesignResult(
        unit_type="ras",
        label_fa="برگشت لجن",
        params_used=p,
        results=results,
        qto_drivers=round_map({"equipment_count": float(n_ras + n_was)}),
        traces=tr,
        stream_out=dict(stream),
    )


def design_thickener(data: DesignInput, stream: dict[str, float], was_m3_d: float, was_solids_pct: float) -> UnitDesignResult:
    p = params(STD, "thickener", data.unit_params)
    # solids mass from WAS
    solids_kg_d = was_m3_d * (was_solids_pct / 100.0) * 1000.0
    loading = float(p["solids_loading_kg_m2_d"])
    area = solids_kg_d / loading if loading else 0.0
    n = int(p["n_units"])
    swd = float(p["side_water_depth_m"])
    area_each = area / n if n else area
    volume = area * swd
    uf_pct = float(p["underflow_solids_pct"])
    underflow = solids_kg_d / (uf_pct / 100.0 * 1000.0) if uf_pct else 0.0
    civil = civil_from_volume(max(volume, 1.0), swd)
    results = round_map(
        {
            "area_m2": area,
            "diameter_m": eq_diameter(area_each),
            "volume_m3": volume,
            "underflow_m3_d": underflow,
            "concrete_m3": civil["concrete_m3"],
            "excavation_m3": civil["excavation_m3"],
            "equipment_count": float(n),
        }
    )
    tr = [
        trace(
            "dwa.thickener.area",
            "سطح تغلیظ",
            "A = M_solids / q_s",
            "thickener",
            {"M_kg_d": solids_kg_d, "q_s": loading},
            {"A_m2": results["area_m2"], "Q_uf": results["underflow_m3_d"]},
            f"feed≈{was_solids_pct}%; UF={uf_pct}%",
            {"M": "kg/d", "q_s": "kg/(m2·d)"},
            {"A": "m2"},
        )
    ]
    return UnitDesignResult(
        unit_type="thickener",
        label_fa="تغلیظ",
        params_used=p,
        results=results,
        qto_drivers=round_map(
            {
                "concrete_m3": civil["concrete_m3"],
                "excavation_m3": civil["excavation_m3"],
                "formwork_m2": civil["formwork_m2"],
                "equipment_count": float(n),
            }
        ),
        traces=tr,
        stream_out=dict(stream),
    )


def design_digester(data: DesignInput, stream: dict[str, float], sludge_m3_d: float) -> UnitDesignResult:
    p = params(STD, "digester", data.unit_params)
    srt = float(p["srt_d"])
    n = int(p["n_units"])
    volume = sludge_m3_d * srt
    depth = 6.0
    civil = civil_from_volume(max(volume, 1.0), depth)
    results = round_map(
        {
            "volume_m3": volume,
            "hrt_d": srt,
            "concrete_m3": civil["concrete_m3"],
            "excavation_m3": civil["excavation_m3"],
            "equipment_count": float(n + (1 if p["digester_type"] == "anaerobic" else 2)),
            "vs_reduction_frac": float(p["vs_reduction_frac"]),
        }
    )
    tr = [
        trace(
            "dwa.digester.volume",
            "حجم هاضم",
            "V = Q_sludge × SRT",
            "digester",
            {"Q_sludge": sludge_m3_d, "SRT": srt, "type": p["digester_type"]},
            {"V_m3": results["volume_m3"]},
            f"VS reduction target={p['vs_reduction_frac']}",
            {"Q": "m3/d", "SRT": "d"},
            {"V": "m3"},
        )
    ]
    return UnitDesignResult(
        unit_type="digester",
        label_fa="هضم",
        params_used=p,
        results=results,
        qto_drivers=round_map(
            {
                "concrete_m3": civil["concrete_m3"],
                "excavation_m3": civil["excavation_m3"],
                "formwork_m2": civil["formwork_m2"],
                "equipment_count": results["equipment_count"],
            }
        ),
        traces=tr,
        stream_out=dict(stream),
    )


def design_disinfection(data: DesignInput, stream: dict[str, float]) -> UnitDesignResult:
    p = params(STD, "disinfection", data.unit_params)
    t_min = float(p["contact_time_min"])
    volume = data.q_peak / 1440.0 * t_min
    n = int(p["n_channels"])
    # assume 1.2m width, 1.5m depth
    depth = 1.5
    width = 1.2
    length = volume / (n * width * depth) if n else 0.0
    cl2 = data.q_avg * float(p["chlorine_dose_mg_l"]) / 1000.0 if p["method"] == "chlorine" else 0.0
    civil = {
        "concrete_m3": volume * 0.4,
        "excavation_m3": volume * 1.4,
    }
    results = round_map(
        {
            "volume_m3": volume,
            "channel_length_m": length,
            "chlorine_kg_d": cl2,
            "concrete_m3": civil["concrete_m3"],
            "excavation_m3": civil["excavation_m3"],
            "equipment_count": float(n if p["method"] == "uv" else max(n, 2)),
        }
    )
    tr = [
        trace(
            "dwa.disinfection.contact",
            "حجم تماس گندزدایی",
            "V = Q_peak × t / 1440",
            "disinfection",
            {"Q_peak": data.q_peak, "t_min": t_min, "method": p["method"]},
            {"V_m3": results["volume_m3"], "Cl2_kg_d": results["chlorine_kg_d"]},
            f"dose={p['chlorine_dose_mg_l']} mg/L",
            {"Q": "m3/d", "t": "min"},
            {"V": "m3"},
        )
    ]
    return UnitDesignResult(
        unit_type="disinfection",
        label_fa="گندزدایی",
        params_used=p,
        results=results,
        qto_drivers=round_map({**civil, "equipment_count": results["equipment_count"]}),
        traces=tr,
        stream_out=dict(stream),
    )


def design_pump(data: DesignInput, stream: dict[str, float]) -> UnitDesignResult:
    p = params(STD, "pump", data.unit_params)
    duty = float(p["duty_flow_m3_h"]) or (data.q_peak / 24.0)
    n_duty = int(p["n_duty"])
    n_sb = int(p["n_standby"])
    head = float(p["head_m"])
    eff = float(p["efficiency"])
    # P(kW) = ρ g Q H / (η) with Q in m3/s
    q_s = duty / 3600.0
    power = (1000 * 9.81 * q_s * head) / (eff * 1000.0) if eff else 0.0
    wet_well = duty * 5.0 / 60.0  # 5 min storage
    civil = {"concrete_m3": wet_well * 0.5, "excavation_m3": wet_well * 1.6}
    results = round_map(
        {
            "installed_flow_m3_h": duty,
            "power_kw": power * n_duty,
            "equipment_count": float(n_duty + n_sb),
            "wet_well_volume_m3": wet_well,
            **civil,
        }
    )
    tr = [
        trace(
            "dwa.pump.power",
            "توان پمپ",
            "P = ρ g Q H / η",
            "pump",
            {"Q_m3_h": duty, "H": head, "eta": eff, "n_duty": n_duty},
            {"P_kW_total": results["power_kw"]},
            "Peak-based duty if not overridden",
            {"Q": "m3/h", "H": "m"},
            {"P": "kW"},
        )
    ]
    return UnitDesignResult(
        unit_type="pump",
        label_fa="ایستگاه پمپاژ",
        params_used=p,
        results=results,
        qto_drivers=round_map({**civil, "equipment_count": results["equipment_count"]}),
        traces=tr,
        stream_out=dict(stream),
    )
