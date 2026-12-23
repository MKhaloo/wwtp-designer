"""Graph-aware preliminary design for gravity sewer networks."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.calc.base import DesignInput, DesignResult
from app.calc.network.hydraulics import build_hydraulic_profile
from app.calc.network.modules import DESIGNERS
from app.calc.param_catalog.catalog import merge_params


def run_network_graph(
    data: DesignInput,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> DesignResult:
    node_results: dict[str, dict[str, Any]] = {}
    traces: list[dict[str, Any]] = []
    instances_by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for node in nodes:
        node_id = str(node.get("id") or "")
        node_data = node.get("data") or {}
        unit_type = str(node_data.get("unitType") or "")
        designer = DESIGNERS.get(unit_type)
        if designer is None:
            continue

        params = merge_params(
            "network_gravity", unit_type, (data.unit_params or {}).get(unit_type)
        )
        params.update(node_data.get("params") or {})
        result = designer(data, params)
        payload = result.to_dict()
        payload.update({
            "node_id": node_id,
            "node_label": str(node_data.get("labelFa") or node_id),
            "unit_type": unit_type,
        })
        node_results[node_id] = payload
        instances_by_type[unit_type].append(payload)

        for trace_item in result.traces:
            trace_payload = trace_item.to_dict()
            trace_payload["node_id"] = node_id
            trace_payload["node_label"] = payload["node_label"]
            traces.append(trace_payload)

    unit_results: dict[str, dict[str, Any]] = {}
    for unit_type, instances in instances_by_type.items():
        representative = dict(instances[0])
        representative["instance_count"] = len(instances)
        representative["instance_ids"] = [item["node_id"] for item in instances]
        aggregate_drivers: dict[str, float] = defaultdict(float)
        for item in instances:
            for key, value in (item.get("qto_drivers") or {}).items():
                if isinstance(value, (int, float)):
                    aggregate_drivers[key] += float(value)
        representative["aggregate_qto_drivers"] = dict(aggregate_drivers)
        unit_results[unit_type] = representative

    profile = build_hydraulic_profile(nodes, edges, data.unit_params)
    network_summary = {
        "pipe_count": profile["pipe_count"],
        "total_length_m": profile["total_length_m"],
        "warning_count": profile["warning_count"],
        "hydraulic_status": "partial",
    }
    mass_balance = {
        "network": network_summary,
        "hydraulic_profile": profile,
        "flow_balance": profile["flow_balance"],
        "node_results": node_results,
    }

    return DesignResult(
        standard_id="network_gravity",
        status="partial",
        message=(
            "محاسبات شبکه بر مبنای گره‌های واقعی گراف انجام شد. "
            "حل جریان آزاد لوله دایره‌ای با هندسه مقطع دقیق و پروفیل تراز کف ارائه شده است؛ "
            "مدل دینامیکی، جریان تحت فشار و افت‌های موضعی در این نسخه حل نمی‌شوند."
        ),
        unit_results=unit_results,
        traces=traces,
        mass_balance=mass_balance,
    )
