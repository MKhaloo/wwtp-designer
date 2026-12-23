from __future__ import annotations

import math
from typing import Any

from app.calc.base import FormulaTrace
from app.calc.param_catalog.catalog import merge_params


REF = "DWA-A 131:2016 + explicitly documented preliminary engineering assumptions"
EDITION = "DWA 2016; implementation pack 0.2 (partial, not independently verified)"


def params(standard_id: str, unit_type: str, unit_params: dict[str, dict]) -> dict[str, Any]:
    return merge_params(standard_id, unit_type, (unit_params or {}).get(unit_type))


def trace(
    formula_id: str,
    name: str,
    equation: str,
    unit_type: str,
    inputs: dict,
    outputs: dict,
    assumptions: str,
    units_in: dict[str, str] | None = None,
    units_out: dict[str, str] | None = None,
    status: str = "partial",
    reference_locator: str | None = None,
    method_kind: str = "preliminary_engineering",
) -> FormulaTrace:
    return FormulaTrace(
        formula_id=formula_id,
        name=name,
        equation=equation,
        reference=REF,
        edition=EDITION,
        assumptions=assumptions,
        units_in=units_in or {},
        units_out=units_out or {},
        inputs=inputs,
        outputs=outputs,
        status=status,
        unit_type=unit_type,
        reference_id="dwa_a131_2016",
        reference_locator=reference_locator,
        method_kind=method_kind,
        implementation_status="partial",
    )


def round_map(d: dict[str, float], nd: int = 3) -> dict[str, float]:
    return {k: round(float(v), nd) for k, v in d.items()}


def eq_diameter(area_m2: float) -> float:
    return math.sqrt(max(area_m2, 0.0) * 4.0 / math.pi)


def civil_from_volume(volume_m3: float, depth_m: float) -> dict[str, float]:
    """Rough civil drivers from process volume."""
    area = volume_m3 / depth_m if depth_m else 0.0
    wall_area = math.sqrt(max(area, 0.0)) * 4.0 * depth_m  # square tank approx
    concrete = volume_m3 * 0.18 + wall_area * 0.25  # slab+walls heuristic
    excavation = volume_m3 * 1.35
    formwork = wall_area * 1.05
    return {
        "concrete_m3": concrete,
        "excavation_m3": excavation,
        "formwork_m2": formwork,
        "surface_area_m2": area,
    }
