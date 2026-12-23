from app.calc.base import DesignInput
from app.calc.param_catalog import get_unit_schema, list_unit_types_for_standard
from app.calc.standards.dwa_a131.units import run_asp_train


def test_dwa_schemas_cover_asp_units():
    schemas = list_unit_types_for_standard("dwa_a131")
    types = {s.unit_type for s in schemas}
    assert {
        "screen",
        "grit",
        "primary_clarifier",
        "aeration",
        "secondary_clarifier",
        "ras",
        "thickener",
        "digester",
        "disinfection",
        "pump",
    }.issubset(types)
    screen = get_unit_schema("dwa_a131", "screen")
    assert screen is not None
    assert any(f.key == "bar_spacing_mm" for f in screen.inputs)
    assert screen.guide.summary_fa
    assert len(screen.guide.formulas) >= 1


def test_unit_modules_numeric_sanity():
    data = DesignInput(
        capacity_m3_d=10000,
        bod_mg_l=250,
        cod_mg_l=500,
        tss_mg_l=220,
        tn_mg_l=40,
        tp_mg_l=7,
        temperature_c=15,
        effluent_bod_mg_l=20,
        effluent_tss_mg_l=20,
        peak_factor=2.0,
    )
    result = run_asp_train(data)
    assert result.standard_id == "dwa_a131"
    assert "aeration" in result.unit_results
    assert result.unit_results["aeration"]["volume_m3"] > 1000
    assert result.unit_results["screen"]["channel_width_m"] > 0
    assert result.unit_results["secondary_clarifier"]["area_m2"] > 0
    assert result.unit_results["ras"]["ras_flow_m3_d"] == 7500
    assert any(t.unit_type == "aeration" for t in result.traces)
    assert result.unit_results["aeration"]["qto_drivers"]["concrete_m3"] > 0


def test_api_schema_and_e2e(client):
    schema = client.get("/api/standards/dwa_a131/units/screen/schema")
    assert schema.status_code == 200
    assert schema.json()["unit_type"] == "screen"
    assert len(schema.json()["inputs"]) >= 5
    assert schema.json()["guide"]["purpose_fa"]
    assert schema.json()["guide"]["formulas"][0]["equation"]

    create = client.post(
        "/api/projects",
        json={
            "name": "Municipal E2E",
            "capacity_m3_d": 10000,
            "bod_mg_l": 250,
            "standard_id": "dwa_a131",
            "peak_factor": 2.0,
        },
    )
    assert create.status_code == 200
    pid = create.json()["id"]

    # override screen params
    upd = client.put(
        f"/api/projects/{pid}/unit-params/screen",
        json={"unit_type": "screen", "params": {"n_channels": 3, "bar_spacing_mm": 15}},
    )
    assert upd.status_code == 200
    assert upd.json()["unit_params"]["screen"]["n_channels"] == 3

    design = client.post(f"/api/projects/{pid}/design-runs")
    assert design.status_code == 200
    body = design.json()
    assert set(body["unit_results"]) >= {
        "screen",
        "grit",
        "aeration",
        "secondary_clarifier",
        "disinfection",
    }
    assert body["unit_results"]["screen"]["params_used"]["n_channels"] == 3
    assert body["mass_balance"]["influent"]["Q"] == 10000
    pollutant_loads = body["mass_balance"]["pollutant_loads"]
    bod_load = next(item for item in pollutant_loads if item["parameter"] == "BOD")
    assert bod_load["influent_kg_d"] == 2500
    assert bod_load["effluent_kg_d"] == 200
    assert bod_load["removal_percent"] == 92.0

    qto = client.post(f"/api/projects/{pid}/qto")
    assert qto.status_code == 200
    sources = {i["source_unit"] for i in qto.json()}
    assert "aeration" in sources
    assert "screen" in sources
    assert len(qto.json()) >= 8

    est = client.post(f"/api/projects/{pid}/estimate")
    assert est.status_code == 200
    assert sum(i["total_price"] for i in est.json()) > 0

    pdf = client.get(f"/api/projects/{pid}/reports/pdf")
    assert pdf.status_code == 200
