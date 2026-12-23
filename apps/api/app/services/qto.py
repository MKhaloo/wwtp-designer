import json
from pathlib import Path

from app.models import DesignRun

SEED = Path(__file__).resolve().parents[2] / "seed"
RULES_ASP = SEED / "qto_rules_asp.json"
RULES_NETWORK = SEED / "qto_rules_network.json"

UNIT_LABELS = {
    "screen": "آشغالگیر",
    "grit": "دانه‌گیر",
    "primary_clarifier": "ته‌نشینی اولیه",
    "aeration": "حوض هوادهی",
    "secondary_clarifier": "ته‌نشینی ثانویه",
    "ras": "برگشت لجن",
    "thickener": "تغلیظ",
    "digester": "هضم",
    "disinfection": "گندزدایی",
    "pump": "ایستگاه پمپاژ",
    "manhole": "منهول",
    "pipe": "لوله",
    "outfall": "نقطه تحویل",
    "lift_station": "ایستگاه پمپاژ شبکه",
}


def _load_rules(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def build_quantity_items(design_run: DesignRun) -> list[dict]:
    units = design_run.unit_results or {}
    node_results = (design_run.mass_balance or {}).get("node_results") or {}
    rules_path = RULES_NETWORK if design_run.standard_id == "network_gravity" else RULES_ASP
    rules = _load_rules(rules_path)
    items: list[dict] = []

    if node_results:
        unit_instances = [
            (
                str(node_id),
                str(payload.get("unit_type") or ""),
                payload,
            )
            for node_id, payload in node_results.items()
        ]
    else:
        unit_instances = [
            (str(unit_type), str(unit_type), payload)
            for unit_type, payload in units.items()
        ]

    for instance_id, unit_type, payload in unit_instances:
        drivers = dict(payload.get("qto_drivers") or {})
        if not drivers:
            for key in (
                "concrete_m3",
                "excavation_m3",
                "formwork_m2",
                "equipment_count",
                "pipe_length_m",
                "trench_excavation_m3",
                "manhole_count",
            ):
                if key in payload and isinstance(payload[key], (int, float)):
                    drivers[key] = float(payload[key])
        label = (
            payload.get("node_label")
            or payload.get("label_fa")
            or UNIT_LABELS.get(unit_type, unit_type)
        )
        for rule in rules:
            driver = rule["driver"]
            if driver not in drivers:
                continue
            qty = float(drivers[driver]) * float(rule.get("factor", 1.0))
            if qty <= 0:
                continue
            suffix = instance_id.upper()[-8:] if node_results else unit_type.upper()[:6]
            code = f"{rule['code']}-{suffix}"
            items.append(
                {
                    "code": code,
                    "description": rule["description_template"].format(
                        unit_label=label, unit_type=unit_type
                    ),
                    "unit": rule["unit"],
                    "quantity": round(qty, 2),
                    "source_unit": unit_type,
                }
            )

    if not items:
        items.append(
            {
                "code": "GEN-PLACEHOLDER",
                "description": "متره در انتظار نتایج طراحی کامل",
                "unit": "ls",
                "quantity": 1,
                "source_unit": "",
            }
        )
    return items
