"""Validation at the engineering/API boundary."""

from collections import Counter, deque
from math import isfinite
from typing import Any

from fastapi import HTTPException

from app.calc.param_catalog import get_unit_schema


def validate_unit_params(standard_id: str, unit_type: str, raw: dict[str, Any]) -> dict[str, Any]:
    schema = get_unit_schema(standard_id, unit_type)
    if schema is None:
        raise HTTPException(status_code=422, detail=f"پارامترهای واحد {unit_type} برای این مرجع تعریف نشده است")

    fields = {field.key: field for field in schema.inputs}
    unknown = sorted(set(raw) - set(fields))
    if unknown:
        raise HTTPException(status_code=422, detail=f"پارامتر ناشناخته: {', '.join(unknown)}")

    validated: dict[str, Any] = {}
    errors: list[str] = []
    for key, value in raw.items():
        field = fields[key]
        if not field.editable:
            errors.append(f"{key}: قابل ویرایش نیست")
            continue
        try:
            if field.dtype == "boolean":
                if not isinstance(value, bool):
                    raise ValueError("باید boolean باشد")
                normalized: Any = value
            elif field.dtype == "integer":
                if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value:
                    raise ValueError("باید عدد صحیح باشد")
                normalized = int(value)
            elif field.dtype == "number":
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError("باید عدد باشد")
                normalized = float(value)
            elif field.dtype in {"string", "enum"}:
                if not isinstance(value, str):
                    raise ValueError("باید متن باشد")
                normalized = value
            else:
                normalized = value

            if field.options is not None and normalized not in field.options:
                raise ValueError(f"یکی از {field.options} انتخاب شود")
            if isinstance(normalized, (int, float)) and not isinstance(normalized, bool):
                if not isfinite(normalized):
                    raise ValueError("باید عدد متناهی باشد")
                if field.min is not None and normalized < field.min:
                    raise ValueError(f"حداقل {field.min}")
                if field.max is not None and normalized > field.max:
                    raise ValueError(f"حداکثر {field.max}")
            validated[key] = normalized
        except ValueError as exc:
            errors.append(f"{key}: {exc}")

    if errors:
        raise HTTPException(status_code=422, detail=errors)
    return validated


def validate_graph(nodes: list[dict], edges: list[dict], standard_id: str) -> list[str]:
    """Reject structurally invalid graphs and return non-fatal warnings."""

    if not nodes:
        raise HTTPException(status_code=422, detail="گراف طراحی حداقل به یک واحد نیاز دارد")
    node_ids = [str(node.get("id", "")).strip() for node in nodes]
    if any(not node_id for node_id in node_ids):
        raise HTTPException(status_code=422, detail="تمام گره‌ها باید شناسه معتبر داشته باشند")
    duplicates = sorted(node_id for node_id, count in Counter(node_ids).items() if count > 1)
    if duplicates:
        raise HTTPException(status_code=422, detail=f"شناسه گره تکراری: {', '.join(duplicates)}")

    node_set = set(node_ids)
    unit_types: list[str] = []
    unsupported: list[str] = []
    for node in nodes:
        unit_type = str((node.get("data") or {}).get("unitType", "")).strip()
        if not unit_type or get_unit_schema(standard_id, unit_type) is None:
            unsupported.append(unit_type or "<missing>")
        unit_types.append(unit_type)
    if unsupported:
        raise HTTPException(status_code=422, detail=f"نوع واحد پشتیبانی‌نشده: {', '.join(sorted(set(unsupported)))}")

    adjacency: dict[str, set[str]] = {node_id: set() for node_id in node_ids}
    dangling: list[str] = []
    edge_ids: list[str] = []
    for index, edge in enumerate(edges):
        edge_id = str(edge.get("id") or f"edge-{index}")
        edge_ids.append(edge_id)
        source = str(edge.get("source", ""))
        target = str(edge.get("target", ""))
        if source not in node_set or target not in node_set:
            dangling.append(edge_id)
            continue
        adjacency[source].add(target)
        adjacency[target].add(source)
    if len(edge_ids) != len(set(edge_ids)):
        raise HTTPException(status_code=422, detail="شناسه یال تکراری است")
    if dangling:
        raise HTTPException(status_code=422, detail=f"یال با اتصال نامعتبر: {', '.join(dangling)}")

    isolated = [node_id for node_id, neighbours in adjacency.items() if not neighbours]
    if isolated and len(nodes) > 1:
        raise HTTPException(status_code=422, detail=f"گره بدون اتصال: {', '.join(isolated)}")
    if node_ids:
        seen = {node_ids[0]}
        queue = deque([node_ids[0]])
        while queue:
            current = queue.popleft()
            for neighbour in adjacency[current] - seen:
                seen.add(neighbour)
                queue.append(neighbour)
        if len(seen) != len(node_ids):
            raise HTTPException(status_code=422, detail="گراف شامل بیش از یک بخش جدا از هم است")

    warnings: list[str] = []
    repeated_types = sorted(unit_type for unit_type, count in Counter(unit_types).items() if count > 1)
    if repeated_types:
        if standard_id == "network_gravity":
            warnings.append(
                "واحدهای هم‌نوع در چند گره استفاده شده‌اند؛ ورودی‌های اختصاصی هر گره را جداگانه بازبینی کنید: "
                + ", ".join(repeated_types)
            )
        else:
            warnings.append(
                "در مسیر فعلی تصفیه‌خانه، پارامترهای واحدهای هم‌نوع مشترک هستند: " + ", ".join(repeated_types)
            )
    return warnings
