"""Seed gravity trunk line: MH1 — Pipe — MH2 — Pipe — Outfall."""

NETWORK_TRUNK_TEMPLATE = {
    "nodes": [
        {
            "id": "mh1",
            "type": "unitNode",
            "position": {"x": 40, "y": 140},
            "data": {"unitType": "manhole", "labelFa": "منهول ۱", "labelEn": "MH-1"},
        },
        {
            "id": "pipe1",
            "type": "unitNode",
            "position": {"x": 240, "y": 140},
            "data": {"unitType": "pipe", "labelFa": "لوله ۱", "labelEn": "Pipe-1"},
        },
        {
            "id": "mh2",
            "type": "unitNode",
            "position": {"x": 440, "y": 140},
            "data": {"unitType": "manhole", "labelFa": "منهول ۲", "labelEn": "MH-2"},
        },
        {
            "id": "pipe2",
            "type": "unitNode",
            "position": {"x": 640, "y": 140},
            "data": {"unitType": "pipe", "labelFa": "لوله ۲", "labelEn": "Pipe-2"},
        },
        {
            "id": "outfall",
            "type": "unitNode",
            "position": {"x": 840, "y": 140},
            "data": {"unitType": "outfall", "labelFa": "تحویل به تصفیه", "labelEn": "Outfall"},
        },
    ],
    "edges": [
        {"id": "ne1", "source": "mh1", "target": "pipe1"},
        {"id": "ne2", "source": "pipe1", "target": "mh2"},
        {"id": "ne3", "source": "mh2", "target": "pipe2"},
        {"id": "ne4", "source": "pipe2", "target": "outfall"},
    ],
    "viewport": {"x": 20, "y": 40, "zoom": 0.9},
}

NETWORK_UNIT_CATALOG = [
    {"unitType": "manhole", "labelFa": "منهول", "labelEn": "Manhole"},
    {"unitType": "pipe", "labelFa": "لوله ثقلی", "labelEn": "Gravity pipe"},
    {"unitType": "outfall", "labelFa": "نقطه تحویل", "labelEn": "Outfall"},
    {"unitType": "lift_station", "labelFa": "ایستگاه پمپاژ", "labelEn": "Lift station"},
]
