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


from app.calc.network.hydraulics import circular_pipe_hydraulics


def design_pipe(data: DesignInput, overrides: dict | None = None) -> UnitDesignResult:
    p = merge_params("network_gravity", "pipe", overrides)
    length = float(p["length_m"])
    diameter_mm = float(p["diameter_mm"])
    slope = float(p["slope"])
    n = float(p["n_manning"])
    q_design_lps = float(p["design_flow_lps"])
    hydraulic = circular_pipe_hydraulics(q_design_lps, diameter_mm, slope, n)

    d_m = diameter_mm / 1000.0
    trench_w = d_m + 0.6
    trench_d = d_m + 1.0
    excav = length * trench_w * trench_d
    warnings = list(hydraulic.get("warnings") or [])
    results = {
        "velocity_mps": round(hydraulic["velocity_mps"], 3) if hydraulic.get("velocity_mps") is not None else None,
        "full_flow_lps": round(hydraulic["full_flow_lps"], 2),
        "max_partial_flow_lps": round(hydraulic["max_partial_flow_lps"], 2),
        "fill_ratio": round(hydraulic["fill_ratio"], 3) if hydraulic.get("fill_ratio") is not None else None,
        "depth_m": round(hydraulic["depth_m"], 3) if hydraulic.get("depth_m") is not None else None,
        "capacity_ratio_full": round(hydraulic["capacity_ratio_full"], 3) if hydraulic.get("capacity_ratio_full") is not None else None,
        "hydraulic_status": hydraulic["hydraulic_status"],
        "trench_excavation_m3": round(excav, 2),
        "pipe_length_m": round(length, 2),
        "equipment_count": max(1.0, round(length / 6.0, 1)),
        "warning": "؛ ".join(warnings),
    }
    t = _trace(
        unit_type="pipe",
        formula_id="pipe.manning.circular_partial",
        name="هیدرولیک لوله دایره‌ای با جریان جزئی",
        equation="Q=(1/n)·A(y)·R(y)^(2/3)·S^(1/2); solve y/D",
        inputs={
            "Q_design_lps": q_design_lps,
            "D_m": d_m,
            "S": slope,
            "n": n,
        },
        outputs={
            "Q_full_lps": results["full_flow_lps"],
            "Q_max_partial_lps": results["max_partial_flow_lps"],
            "depth_m": results["depth_m"],
            "velocity_mps": results["velocity_mps"],
            "fill_ratio": results["fill_ratio"],
            "hydraulic_status": results["hydraulic_status"],
        },
        assumptions="جریان پایدار و یکنواخت در مقطع دایره‌ای؛ جریان تحت فشار و افت‌های موضعی در این حلگر لحاظ نشده‌اند.",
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
