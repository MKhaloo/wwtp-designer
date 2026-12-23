"""Stub gravity-network unit design with Manning estimates and FormulaTrace."""

from __future__ import annotations

import math
from typing import Any

from app.calc.base import DesignInput, FormulaTrace, UnitDesignResult
from app.calc.param_catalog.catalog import merge_params


def _trace(
    *,
    unit_type: str,
    formula_id: str,
    name: str,
    equation: str,
    inputs: dict,
    outputs: dict,
    assumptions: str = "",
) -> FormulaTrace:
    return FormulaTrace(
        formula_id=formula_id,
        name=name,
        equation=equation,
        reference="network_gravity stub",
        edition="0.1",
        assumptions=assumptions,
        units_in={},
        units_out={},
        inputs=inputs,
        outputs=outputs,
        unit_type=unit_type,
        reference_id="network_gravity_preliminary",
        method_kind="heuristic",
        implementation_status="experimental",
    )


def design_manhole(data: DesignInput, overrides: dict | None = None) -> UnitDesignResult:
    p = merge_params("network_gravity", "manhole", overrides)
    depth = float(p["ground_elev_m"]) - float(p["invert_elev_m"])
    dia = float(p["diameter_m"])
    excav = math.pi * (dia / 2 + 0.3) ** 2 * max(depth, 0.5)
    concrete = math.pi * dia * max(depth, 0.5) * 0.15 + math.pi * (dia / 2) ** 2 * 0.2
    results = {
        "depth_m": round(depth, 3),
        "excavation_m3": round(excav, 2),
        "concrete_m3": round(concrete, 2),
        "equipment_count": 1.0,
    }
    t = _trace(
        unit_type="manhole",
        formula_id="mh.depth",
        name="عمق منهول",
        equation="H = Z_g - Z_i",
        inputs={"ground_elev_m": p["ground_elev_m"], "invert_elev_m": p["invert_elev_m"]},
        outputs={"depth_m": results["depth_m"]},
    )
    return UnitDesignResult(
        unit_type="manhole",
        label_fa="منهول",
        params_used=p,
        results=results,
        qto_drivers={
            "excavation_m3": results["excavation_m3"],
            "concrete_m3": results["concrete_m3"],
            "equipment_count": 1.0,
            "manhole_count": 1.0,
        },
        traces=[t],
    )


def design_pipe(data: DesignInput, overrides: dict | None = None) -> UnitDesignResult:
    p = merge_params("network_gravity", "pipe", overrides)
    length = float(p["length_m"])
    d_m = float(p["diameter_mm"]) / 1000.0
    slope = float(p["slope"])
    n = float(p["n_manning"])
    q_design = float(p["design_flow_lps"]) / 1000.0  # m3/s

    area = math.pi * (d_m / 2) ** 2
    rh = d_m / 4.0
    v_full = (1.0 / n) * (rh ** (2.0 / 3.0)) * (slope**0.5)
    q_full = v_full * area
    fill = min(q_design / q_full, 1.5) if q_full > 0 else 0.0
    # approximate velocity at partial fill ~ full * fill^0.5 (stub)
    v_approx = v_full * max(fill, 0.05) ** 0.5
    trench_w = d_m + 0.6
    trench_d = d_m + 1.0
    excav = length * trench_w * trench_d

    results = {
        "velocity_mps": round(v_approx, 3),
        "full_flow_lps": round(q_full * 1000, 2),
        "fill_ratio": round(fill, 3),
        "trench_excavation_m3": round(excav, 2),
        "pipe_length_m": round(length, 2),
        "equipment_count": max(1.0, round(length / 6.0, 1)),
        "warning": "پرشدگی بالا — بررسی شیب/قطر" if fill > 0.8 else "",
    }
    t = _trace(
        unit_type="pipe",
        formula_id="pipe.manning_full",
        name="مانینگ مقطع پر",
        equation="Q=(1/n)·A·R^(2/3)·S^(1/2)",
        inputs={"n": n, "D_m": d_m, "S": slope},
        outputs={"Q_full_lps": results["full_flow_lps"], "V_approx": results["velocity_mps"], "fill": fill},
        assumptions="تقریب پرشدگی خطی؛ هیدرولیک کامل فاز بعد",
    )
    return UnitDesignResult(
        unit_type="pipe",
        label_fa="لوله ثقلی",
        params_used=p,
        results=results,
        qto_drivers={
            "pipe_length_m": length,
            "trench_excavation_m3": results["trench_excavation_m3"],
            "excavation_m3": results["trench_excavation_m3"],
            "equipment_count": results["equipment_count"],
        },
        traces=[t],
    )


def design_outfall(data: DesignInput, overrides: dict | None = None) -> UnitDesignResult:
    p = merge_params("network_gravity", "outfall", overrides)
    results = {
        "structure_count": 1.0,
        "concrete_m3": 4.0,
    }
    return UnitDesignResult(
        unit_type="outfall",
        label_fa="نقطه تحویل",
        params_used=p,
        results=results,
        qto_drivers={"concrete_m3": 4.0, "equipment_count": 1.0},
        traces=[],
    )


def design_lift_station(data: DesignInput, overrides: dict | None = None) -> UnitDesignResult:
    p = merge_params("network_gravity", "lift_station", overrides)
    q = float(p["duty_flow_lps"]) / 1000.0
    h = float(p["head_m"])
    n_duty = int(p["n_duty"])
    n_standby = int(p["n_standby"])
    wet = max(8.0, q * 300)  # ~5 min store stub
    power = (9810 * q * h) / (0.65 * 1000)  # kW approx
    results = {
        "wet_well_m3": round(wet, 2),
        "power_kw": round(power, 2),
        "equipment_count": float(n_duty + n_standby),
        "concrete_m3": round(wet * 0.35, 2),
        "excavation_m3": round(wet * 1.4, 2),
    }
    t = _trace(
        unit_type="lift_station",
        formula_id="ls.power",
        name="توان تقریبی",
        equation="P = ρ g Q H / η",
        inputs={"Q_m3s": q, "H": h, "eta": 0.65},
        outputs={"P_kW": results["power_kw"]},
    )
    return UnitDesignResult(
        unit_type="lift_station",
        label_fa="ایستگاه پمپاژ شبکه",
        params_used=p,
        results=results,
        qto_drivers={
            "concrete_m3": results["concrete_m3"],
            "excavation_m3": results["excavation_m3"],
            "equipment_count": results["equipment_count"],
        },
        traces=[t],
    )


DESIGNERS = {
    "manhole": design_manhole,
    "pipe": design_pipe,
    "outfall": design_outfall,
    "lift_station": design_lift_station,
}


def run_network_units(data: DesignInput, present_types: set[str] | None = None) -> tuple[dict[str, Any], list[FormulaTrace]]:
    types = present_types or set(DESIGNERS)
    unit_results: dict[str, Any] = {}
    traces: list[FormulaTrace] = []
    for ut in sorted(types):
        fn = DESIGNERS.get(ut)
        if not fn:
            continue
        overrides = (data.unit_params or {}).get(ut)
        ur = fn(data, overrides)
        unit_results[ut] = ur.to_dict()
        traces.extend(ur.traces)
    return unit_results, traces
