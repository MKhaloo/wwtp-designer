"""Default ASP municipal flowsheet template for React Flow."""

ASP_MUNICIPAL_TEMPLATE = {
    "nodes": [
        {
            "id": "screen",
            "type": "unitNode",
            "position": {"x": 0, "y": 120},
            "data": {"unitType": "screen", "labelFa": "آشغالگیر", "labelEn": "Screen"},
        },
        {
            "id": "grit",
            "type": "unitNode",
            "position": {"x": 180, "y": 120},
            "data": {"unitType": "grit", "labelFa": "دانه‌گیر", "labelEn": "Grit chamber"},
        },
        {
            "id": "primary_clarifier",
            "type": "unitNode",
            "position": {"x": 360, "y": 120},
            "data": {
                "unitType": "primary_clarifier",
                "labelFa": "ته‌نشینی اولیه",
                "labelEn": "Primary clarifier",
            },
        },
        {
            "id": "aeration",
            "type": "unitNode",
            "position": {"x": 540, "y": 120},
            "data": {"unitType": "aeration", "labelFa": "حوض هوادهی", "labelEn": "Aeration"},
        },
        {
            "id": "secondary_clarifier",
            "type": "unitNode",
            "position": {"x": 720, "y": 120},
            "data": {
                "unitType": "secondary_clarifier",
                "labelFa": "ته‌نشینی ثانویه",
                "labelEn": "Secondary clarifier",
            },
        },
        {
            "id": "disinfection",
            "type": "unitNode",
            "position": {"x": 900, "y": 120},
            "data": {
                "unitType": "disinfection",
                "labelFa": "گندزدایی",
                "labelEn": "Disinfection",
            },
        },
        {
            "id": "ras",
            "type": "unitNode",
            "position": {"x": 630, "y": 280},
            "data": {"unitType": "ras", "labelFa": "برگشت لجن", "labelEn": "RAS"},
        },
        {
            "id": "thickener",
            "type": "unitNode",
            "position": {"x": 720, "y": 400},
            "data": {"unitType": "thickener", "labelFa": "تغلیظ", "labelEn": "Thickener"},
        },
        {
            "id": "digester",
            "type": "unitNode",
            "position": {"x": 900, "y": 400},
            "data": {"unitType": "digester", "labelFa": "هضم", "labelEn": "Digester"},
        },
    ],
    "edges": [
        {"id": "e1", "source": "screen", "target": "grit"},
        {"id": "e2", "source": "grit", "target": "primary_clarifier"},
        {"id": "e3", "source": "primary_clarifier", "target": "aeration"},
        {"id": "e4", "source": "aeration", "target": "secondary_clarifier"},
        {"id": "e5", "source": "secondary_clarifier", "target": "disinfection"},
        {"id": "e6", "source": "secondary_clarifier", "target": "ras"},
        {"id": "e7", "source": "ras", "target": "aeration"},
        {"id": "e8", "source": "secondary_clarifier", "target": "thickener"},
        {"id": "e9", "source": "thickener", "target": "digester"},
    ],
    "viewport": {"x": 40, "y": 40, "zoom": 0.85},
}

UNIT_CATALOG = [
    {"unitType": "screen", "labelFa": "آشغالگیر", "labelEn": "Screen"},
    {"unitType": "grit", "labelFa": "دانه‌گیر", "labelEn": "Grit chamber"},
    {"unitType": "primary_clarifier", "labelFa": "ته‌نشینی اولیه", "labelEn": "Primary clarifier"},
    {"unitType": "aeration", "labelFa": "حوض هوادهی", "labelEn": "Aeration"},
    {"unitType": "secondary_clarifier", "labelFa": "ته‌نشینی ثانویه", "labelEn": "Secondary clarifier"},
    {"unitType": "ras", "labelFa": "برگشت لجن", "labelEn": "RAS"},
    {"unitType": "thickener", "labelFa": "تغلیظ", "labelEn": "Thickener"},
    {"unitType": "digester", "labelFa": "هضم", "labelEn": "Digester"},
    {"unitType": "disinfection", "labelFa": "گندزدایی", "labelEn": "Disinfection"},
    {"unitType": "pump", "labelFa": "پمپ", "labelEn": "Pump"},
    {"unitType": "splitter", "labelFa": "تقسیم‌کننده", "labelEn": "Splitter"},
    {"unitType": "combiner", "labelFa": "ترکیب‌کننده", "labelEn": "Combiner"},
]
