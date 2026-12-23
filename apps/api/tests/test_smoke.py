def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_standards_registered(client):
    r = client.get("/api/standards")
    assert r.status_code == 200
    ids = {s["id"] for s in r.json()}
    assert ids == {"dwa_a131", "metcalf_eddy", "qasim", "network_gravity"}


def test_vertical_slice_dwa(client):
    create = client.post(
        "/api/projects",
        json={
            "name": "Smoke ASP",
            "capacity_m3_d": 10000,
            "bod_mg_l": 250,
            "standard_id": "dwa_a131",
        },
    )
    assert create.status_code == 200
    project_id = create.json()["id"]

    fs = client.get(f"/api/projects/{project_id}/flowsheet")
    assert fs.status_code == 200
    assert len(fs.json()["nodes"]) >= 5

    design = client.post(f"/api/projects/{project_id}/design-runs")
    assert design.status_code == 200
    body = design.json()
    assert body["standard_id"] == "dwa_a131"
    assert "aeration" in body["unit_results"]
    assert len(body["traces"]) >= 1

    qto = client.post(f"/api/projects/{project_id}/qto")
    assert qto.status_code == 200
    assert len(qto.json()) >= 1

    est = client.post(f"/api/projects/{project_id}/estimate")
    assert est.status_code == 200
    assert len(est.json()) >= 1

    pdf = client.get(f"/api/projects/{project_id}/reports/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")

    xlsx = client.get(f"/api/projects/{project_id}/reports/excel")
    assert xlsx.status_code == 200
