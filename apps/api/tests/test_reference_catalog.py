def test_reference_catalog_exposes_bibliography_and_readiness(client):
    response = client.get("/api/standards/references")
    assert response.status_code == 200
    packs = {item["id"]: item for item in response.json()}

    assert "iran_pbo_129_1403" in packs
    assert packs["dwa_a131_2016"]["implementation_status"] == "partial"
    assert packs["metcalf_eddy_5e_2014"]["verification_status"] == "not_started"
    assert packs["iwa_asm_family"]["scope"] == "dynamic_simulation"


def test_standard_embeds_reference_metadata(client):
    response = client.get("/api/standards")
    assert response.status_code == 200
    standards = {item["id"]: item for item in response.json()}

    assert standards["dwa_a131"]["reference"]["edition"] == "2016-06"
    assert standards["metcalf_eddy"]["reference"]["access"] == "copyrighted_book"
    assert standards["network_gravity"]["reference"]["implementation_status"] == "experimental"


def test_formula_trace_declares_reference_and_assurance(client):
    project = client.post(
        "/api/projects",
        json={"name": "Trace assurance", "capacity_m3_d": 5000, "standard_id": "dwa_a131"},
    ).json()
    response = client.post(f"/api/projects/{project['id']}/design-runs")
    assert response.status_code == 200
    trace = response.json()["traces"][0]

    assert trace["reference_id"] == "dwa_a131_2016"
    assert trace["implementation_status"] == "partial"
    assert trace["method_kind"] == "preliminary_engineering"
