"""Preliminary steady-state hydraulic calculations for circular gravity sewers.

The partial-flow solution uses the exact circular-segment area and wetted
perimeter, with a bounded numerical inversion of Manning's equation. It is
not a dynamic sewer-network solver and does not model surcharge/backwater.
"""
from __future__ import annotations

from math import acos, isfinite, pi, sqrt
from typing import Any

from app.calc.param_catalog.catalog import merge_params


def _circular_section(diameter_m: float, depth_m: float) -> tuple[float, float, float]:
    """Return area [m2], wetted perimeter [m], and hydraulic radius [m]."""
    radius = diameter_m / 2.0
    depth = min(max(depth_m, 0.0), diameter_m)
    if depth <= 0.0:
        return 0.0, 0.0, 0.0
    if depth >= diameter_m:
        area = pi * radius * radius
        perimeter = 2.0 * pi * radius
        return area, perimeter, area / perimeter

    cosine = min(1.0, max(-1.0, (radius - depth) / radius))
    theta = acos(cosine)
    chord_half = sqrt(max(0.0, 2.0 * radius * depth - depth * depth))
    area = radius * radius * theta - (radius - depth) * chord_half
    perimeter = 2.0 * radius * theta
    return area, perimeter, area / perimeter if perimeter > 0 else 0.0


def _manning_at_depth(
    diameter_m: float,
    depth_m: float,
    slope: float,
    manning_n: float,
) -> tuple[float, float, float]:
    area, perimeter, hydraulic_radius = _circular_section(diameter_m, depth_m)
    if area <= 0.0 or perimeter <= 0.0 or hydraulic_radius <= 0.0:
        return 0.0, 0.0, 0.0
    velocity = (1.0 / manning_n) * hydraulic_radius ** (2.0 / 3.0) * sqrt(slope)
    return velocity * area, velocity, area


def circular_pipe_hydraulics(
    design_flow_lps: float,
    diameter_mm: float,
    slope: float,
    manning_n: float,
) -> dict[str, Any]:
    """Solve normal depth and velocity for a circular conduit under Manning.

    The open-channel solution is searched only up to 0.94D, near the maximum
    discharge branch. Flows above that capacity are reported as surcharge
    candidates; no fictitious open-channel depth is returned.
    """
    values = (design_flow_lps, diameter_mm, slope, manning_n)
    if not all(isfinite(float(value)) for value in values):
        raise ValueError("پارامترهای هیدرولیکی باید عدد متناهی باشند")
    if design_flow_lps < 0 or diameter_mm <= 0 or slope <= 0 or manning_n <= 0:
        raise ValueError("دبی نمی‌تواند منفی و قطر، شیب و ضریب مانینگ باید مثبت باشند")

    diameter_m = diameter_mm / 1000.0
    flow_m3_s = design_flow_lps / 1000.0
    full_flow, full_velocity, full_area = _manning_at_depth(
        diameter_m, diameter_m, slope, manning_n
    )

    # Circular open-channel discharge peaks just below a full pipe.
    # Golden-section maximization locates the peak; the subsequent bisection
    # is restricted to the monotonic rising branch.
    left, right = 0.80, 0.94
    golden = (sqrt(5.0) - 1.0) / 2.0
    x1 = right - golden * (right - left)
    x2 = left + golden * (right - left)
    q1 = _manning_at_depth(diameter_m, diameter_m * x1, slope, manning_n)[0]
    q2 = _manning_at_depth(diameter_m, diameter_m * x2, slope, manning_n)[0]
    for _ in range(72):
        if q1 < q2:
            left = x1
            x1, q1 = x2, q2
            x2 = left + golden * (right - left)
            q2 = _manning_at_depth(diameter_m, diameter_m * x2, slope, manning_n)[0]
        else:
            right = x2
            x2, q2 = x1, q1
            x1 = right - golden * (right - left)
            q1 = _manning_at_depth(diameter_m, diameter_m * x1, slope, manning_n)[0]
    upper_ratio = (left + right) / 2.0
    max_partial_flow = _manning_at_depth(
        diameter_m, diameter_m * upper_ratio, slope, manning_n
    )[0]
    if flow_m3_s > max_partial_flow * (1.0 + 1e-9):
        return {
            "hydraulic_status": "surcharge",
            "depth_m": None,
            "fill_ratio": None,
            "velocity_mps": None,
            "area_m2": None,
            "wetted_perimeter_m": None,
            "hydraulic_radius_m": None,
            "full_flow_lps": full_flow * 1000.0,
            "max_partial_flow_lps": max_partial_flow * 1000.0,
            "capacity_ratio_full": flow_m3_s / full_flow if full_flow > 0 else None,
            "warnings": ["دبی از ظرفیت بیشینه جریان آزاد مقطع بیشتر است؛ بررسی جریان تحت فشار و خط HGL لازم است."],
        }

    if flow_m3_s <= 0.0:
        return {
            "hydraulic_status": "no_flow",
            "depth_m": 0.0,
            "fill_ratio": 0.0,
            "velocity_mps": 0.0,
            "area_m2": 0.0,
            "wetted_perimeter_m": 0.0,
            "hydraulic_radius_m": 0.0,
            "full_flow_lps": full_flow * 1000.0,
            "max_partial_flow_lps": max_partial_flow * 1000.0,
            "capacity_ratio_full": 0.0,
            "warnings": ["دبی طراحی صفر است؛ سرعت خودشویندگی قابل ارزیابی نیست."],
        }

    low = 0.0
    high = upper_ratio
    for _ in range(80):
        middle = (low + high) / 2.0
        trial_flow = _manning_at_depth(
            diameter_m, diameter_m * middle, slope, manning_n
        )[0]
        if trial_flow < flow_m3_s:
            low = middle
        else:
            high = middle

    fill_ratio = (low + high) / 2.0
    depth_m = diameter_m * fill_ratio
    actual_flow, velocity, area = _manning_at_depth(
        diameter_m, depth_m, slope, manning_n
    )
    _area, perimeter, hydraulic_radius = _circular_section(diameter_m, depth_m)

    warnings: list[str] = []
    if fill_ratio > 0.80:
        warnings.append("نسبت پرشدگی از ۰٫۸ بیشتر است؛ قطر یا شیب بازبینی شود.")
    if velocity < 0.60:
        warnings.append("سرعت کمتر از معیار غربالگری ۰٫۶ m/s است؛ خطر رسوب‌گذاری بررسی شود.")
    if velocity > 3.0:
        warnings.append("سرعت از ۳ m/s بیشتر است؛ فرسایش و تمهیدات انرژی بررسی شود.")

    return {
        "hydraulic_status": "warning" if warnings else "ok",
        "depth_m": depth_m,
        "fill_ratio": fill_ratio,
        "velocity_mps": velocity,
        "area_m2": area,
        "wetted_perimeter_m": perimeter,
        "hydraulic_radius_m": hydraulic_radius,
        "full_flow_lps": full_flow * 1000.0,
        "max_partial_flow_lps": max_partial_flow * 1000.0,
        "capacity_ratio_full": flow_m3_s / full_flow if full_flow > 0 else None,
        "solved_flow_lps": actual_flow * 1000.0,
        "warnings": warnings,
    }


def _node_params(node: dict, project_params: dict) -> dict:
    data = node.get("data") or {}
    unit_type = str(data.get("unitType") or "")
    defaults = merge_params(
        "network_gravity", unit_type, (project_params or {}).get(unit_type)
    )
    defaults.update(data.get("params") or {})
    return defaults


def build_hydraulic_profile(
    nodes: list[dict],
    edges: list[dict],
    project_params: dict | None = None,
) -> dict[str, Any]:
    """Build a directed pipe schedule, invert profile and junction flow checks."""
    project_params = project_params or {}
    nodes_by_id = {str(node.get("id")): node for node in nodes}
    incoming: dict[str, list[str]] = {node_id: [] for node_id in nodes_by_id}
    outgoing: dict[str, list[str]] = {node_id: [] for node_id in nodes_by_id}
    for edge in edges:
        source = str(edge.get("source") or "")
        target = str(edge.get("target") or "")
        if source in nodes_by_id and target in nodes_by_id:
            outgoing[source].append(target)
            incoming[target].append(source)

    types = {
        node_id: str((node.get("data") or {}).get("unitType") or "")
        for node_id, node in nodes_by_id.items()
    }
    params_by_id = {
        node_id: _node_params(node, project_params)
        for node_id, node in nodes_by_id.items()
    }
    labels = {
        node_id: str((node.get("data") or {}).get("labelFa") or node_id)
        for node_id, node in nodes_by_id.items()
    }

    segments: list[dict[str, Any]] = []
    all_warnings: list[str] = []
    pipe_flow: dict[str, float] = {}

    for node_id, unit_type in types.items():
        if unit_type != "pipe":
            continue
        p = params_by_id[node_id]
        flow = float(p.get("design_flow_lps") or 0.0)
        pipe_flow[node_id] = flow
        upstream_ids = [item for item in incoming[node_id] if types.get(item) != "pipe"]
        downstream_ids = [item for item in outgoing[node_id] if types.get(item) != "pipe"]
        segment_warnings: list[str] = []

        if len(upstream_ids) != 1:
            segment_warnings.append("برای لوله باید دقیقاً یک گره بالادست مشخص باشد.")
        if len(downstream_ids) != 1:
            segment_warnings.append("برای لوله باید دقیقاً یک گره پایین‌دست مشخص باشد.")

        upstream_id = upstream_ids[0] if upstream_ids else None
        downstream_id = downstream_ids[0] if downstream_ids else None
        upstream_invert = None
        downstream_invert = None
        if upstream_id:
            upstream_invert = params_by_id[upstream_id].get("invert_elev_m")
        if downstream_id:
            downstream_invert = params_by_id[downstream_id].get("invert_elev_m")

        length = float(p.get("length_m") or 0.0)
        diameter = float(p.get("diameter_mm") or 0.0)
        slope = float(p.get("slope") or 0.0)
        roughness = float(p.get("n_manning") or 0.0)
        try:
            hydraulic = circular_pipe_hydraulics(flow, diameter, slope, roughness)
        except (TypeError, ValueError) as exc:
            hydraulic = {
                "hydraulic_status": "invalid",
                "depth_m": None,
                "fill_ratio": None,
                "velocity_mps": None,
                "full_flow_lps": None,
                "max_partial_flow_lps": None,
                "warnings": [str(exc)],
            }

        calculated_downstream = (
            float(upstream_invert) - slope * length
            if upstream_invert is not None else None
        )
        geometric_slope = None
        invert_difference = None
        if upstream_invert is not None and downstream_invert is not None and length > 0:
            geometric_slope = (
                float(upstream_invert) - float(downstream_invert)
            ) / length
            invert_difference = (
                float(downstream_invert) - float(calculated_downstream)
                if calculated_downstream is not None else None
            )
            if invert_difference is not None and abs(invert_difference) > 0.02:
                segment_warnings.append(
                    "تراز کف پایین‌دست با افت حاصل از شیب و طول لوله سازگار نیست."
                )
        elif upstream_invert is None:
            segment_warnings.append("تراز کف بالادست برداشت یا تعریف نشده است.")
        elif downstream_invert is None:
            segment_warnings.append("تراز کف پایین‌دست برداشت نشده؛ مقدار آن از شیب طراحی برآورد شد.")

        effective_downstream = (
            float(downstream_invert)
            if downstream_invert is not None
            else calculated_downstream
        )
        depth = hydraulic.get("depth_m")
        water_level_start = (
            float(upstream_invert) + float(depth)
            if upstream_invert is not None and depth is not None else None
        )
        water_level_end = (
            effective_downstream + float(depth)
            if effective_downstream is not None and depth is not None else None
        )
        segment_warnings.extend(hydraulic.get("warnings") or [])
        segment_warnings = list(dict.fromkeys(segment_warnings))
        all_warnings.extend(
            f"{labels[node_id]}: {warning}" for warning in segment_warnings
        )

        segments.append({
            "node_id": node_id,
            "label": labels[node_id],
            "upstream_node_id": upstream_id,
            "upstream_label": labels.get(upstream_id) if upstream_id else None,
            "downstream_node_id": downstream_id,
            "downstream_label": labels.get(downstream_id) if downstream_id else None,
            "length_m": length,
            "diameter_mm": diameter,
            "design_flow_lps": flow,
            "slope": slope,
            "geometric_slope": geometric_slope,
            "manning_n": roughness,
            "upstream_invert_m": upstream_invert,
            "downstream_invert_m": effective_downstream,
            "calculated_downstream_invert_m": calculated_downstream,
            "invert_difference_m": invert_difference,
            "design_drop_m": slope * length,
            "water_level_start_m": water_level_start,
            "water_level_end_m": water_level_end,
            "depth_m": depth,
            "fill_ratio": hydraulic.get("fill_ratio"),
            "velocity_mps": hydraulic.get("velocity_mps"),
            "full_flow_lps": hydraulic.get("full_flow_lps"),
            "max_partial_flow_lps": hydraulic.get("max_partial_flow_lps"),
            "capacity_ratio_full": hydraulic.get("capacity_ratio_full"),
            "hydraulic_status": hydraulic.get("hydraulic_status"),
            "warnings": segment_warnings,
        })

    flow_balance: list[dict[str, Any]] = []
    for node_id, unit_type in types.items():
        if unit_type == "manhole":
            p = params_by_id[node_id]
            inflow_pipes = [item for item in incoming[node_id] if item in pipe_flow]
            outflow_pipes = [item for item in outgoing[node_id] if item in pipe_flow]
            inflow = sum(pipe_flow[item] for item in inflow_pipes)
            outflow = sum(pipe_flow[item] for item in outflow_pipes)
            lateral = float(p.get("lateral_inflow_lps") or 0.0)
            residual = inflow + lateral - outflow
            tolerance = max(0.1, 0.05 * max(inflow + lateral, outflow))
            warnings: list[str] = []
            if not inflow_pipes and outflow_pipes and lateral <= 0:
                warnings.append("ورودی مرزی این منهول تعریف نشده؛ دبی ورودی حوضه باید مشخص شود.")
            elif inflow_pipes and abs(residual) > tolerance:
                warnings.append("موازنه دبی در این منهول برقرار نیست؛ دبی جانبی یا دبی لوله‌ها بازبینی شود.")
            all_warnings.extend(f"{labels[node_id]}: {warning}" for warning in warnings)
            flow_balance.append({
                "node_id": node_id,
                "label": labels[node_id],
                "incoming_lps": inflow,
                "lateral_inflow_lps": lateral,
                "outgoing_lps": outflow,
                "residual_lps": residual,
                "tolerance_lps": tolerance,
                "status": "warning" if warnings else "ok",
                "warnings": warnings,
            })
        elif unit_type == "outfall":
            p = params_by_id[node_id]
            inflow = sum(pipe_flow[item] for item in incoming[node_id] if item in pipe_flow)
            capacity = float(p.get("max_flow_lps") or 0.0)
            warnings = []
            if capacity > 0 and inflow > capacity:
                warnings.append("دبی ورودی از ظرفیت مجاز نقطه تحویل بیشتر است.")
                all_warnings.extend(f"{labels[node_id]}: {warning}" for warning in warnings)
            flow_balance.append({
                "node_id": node_id,
                "label": labels[node_id],
                "incoming_lps": inflow,
                "capacity_lps": capacity,
                "status": "warning" if warnings else "ok",
                "warnings": warnings,
            })

    pipe_count = len(segments)
    total_length = sum(float(item["length_m"]) for item in segments)
    fills = [float(item["fill_ratio"]) for item in segments if item.get("fill_ratio") is not None]
    velocities = [float(item["velocity_mps"]) for item in segments if item.get("velocity_mps") is not None]
    warnings = list(dict.fromkeys(all_warnings))
    return {
        "status": "partial",
        "method": "Manning equation with exact circular-segment geometry and numerical normal-depth solution",
        "pipe_count": pipe_count,
        "total_length_m": total_length,
        "max_fill_ratio": max(fills) if fills else None,
        "min_velocity_mps": min(velocities) if velocities else None,
        "max_velocity_mps": max(velocities) if velocities else None,
        "warning_count": len(warnings),
        "segments": segments,
        "flow_balance": flow_balance,
        "warnings": warnings,
        "limitations": [
            "تحلیل در حالت پایدار و جریان آزاد انجام شده است؛ جریان تحت فشار و منحنی پس‌زدگی حل نمی‌شود.",
            "افت موضعی منهول، ورودی و خروجی، تراز آب پذیرنده و اثرات پایین‌دست در حلگر دینامیکی لحاظ نشده‌اند.",
            "برای بستن موازنه در منهول‌های مرزی، دبی ورودی جانبی باید صریحاً تعریف شود.",
            "این خروجی پروفیل مقدماتی است و جایگزین مدل هیدرولیکی تفصیلی و کنترل مهندس مسئول نیست.",
        ],
    }
