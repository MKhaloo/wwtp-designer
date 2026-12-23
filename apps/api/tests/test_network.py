from app.calc.base import DesignInput
from app.calc.network.adapter import NetworkGravityAdapter
from app.calc.param_catalog import get_unit_schema, list_unit_types_for_standard


def test_network_schemas_and_guides():
    schemas = list_unit_types_for_standard("network_gravity")
    types = {s.unit_type for s in schemas}
    assert {"manhole", "pipe", "outfall", "lift_station"} <= types
    pipe = get_unit_schema("network_gravity", "pipe")
    assert pipe is not None
    assert pipe.guide.summary_fa
    assert pipe.guide.safety_fa
    assert any(f.key == "n_manning" for f in pipe.inputs)


def test_network_adapter_stub():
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
        unit_params={"pipe": {"length_m": 50, "diameter_mm": 300, "slope": 0.005}},
    )
    result = NetworkGravityAdapter().run(data)
    assert result.standard_id == "network_gravity"
    assert "pipe" in result.unit_results
    assert result.unit_results["pipe"]["velocity_mps"] > 0
    assert result.unit_results["manhole"]["depth_m"] > 0
    assert any(t.unit_type == "pipe" for t in result.traces)


def test_network_api_e2e(client):
    create = client.post(
        "/api/projects",
        json={"name": "Network E2E", "capacity_m3_d": 8000, "standard_id": "dwa_a131"},
    )
    assert create.status_code == 200
    pid = create.json()["id"]

    net = client.get(f"/api/projects/{pid}/network")
    assert net.status_code == 200
    body = net.json()
    assert len(body["nodes"]) >= 3
    assert any(n["data"]["unitType"] == "manhole" for n in body["nodes"])

    save = client.put(
        f"/api/projects/{pid}/network",
        json={"nodes": body["nodes"], "edges": body["edges"], "viewport": body["viewport"]},
    )
    assert save.status_code == 200

    schema = client.get("/api/standards/network_gravity/units/pipe/schema")
    assert schema.status_code == 200
    assert schema.json()["guide"]["safety_fa"]

    design = client.post(f"/api/projects/{pid}/network/design-runs")
    assert design.status_code == 200
    dbody = design.json()
    assert dbody["standard_id"] == "network_gravity"
    assert "pipe" in dbody["unit_results"]
    assert dbody["unit_results"]["pipe"]["fill_ratio"] >= 0

    qto = client.post(f"/api/projects/{pid}/qto")
    assert qto.status_code == 200
    sources = {i["source_unit"] for i in qto.json()}
    assert "pipe" in sources or "manhole" in sources

    catalog = client.get("/api/network-unit-catalog")
    assert catalog.status_code == 200
    assert len(catalog.json()) >= 4
