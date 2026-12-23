from io import BytesIO

from openpyxl import load_workbook

from app.calc.network.hydraulics import build_hydraulic_profile, circular_pipe_hydraulics


def test_circular_pipe_partial_flow_is_solved_from_exact_geometry():
    result = circular_pipe_hydraulics(
        design_flow_lps=20,
        diameter_mm=300,
        slope=0.003,
        manning_n=0.013,
    )
    assert result["hydraulic_status"] in {"ok", "warning"}
    assert 0 < result["fill_ratio"] < 0.94
    assert result["velocity_mps"] > 0
    assert abs(result["solved_flow_lps"] - 20) < 1e-6
    assert result["max_partial_flow_lps"] > result["full_flow_lps"]


def test_circular_pipe_flags_surcharge_without_inventing_open_channel_depth():
    result = circular_pipe_hydraulics(
        design_flow_lps=500,
        diameter_mm=300,
        slope=0.001,
        manning_n=0.013,
    )
    assert result["hydraulic_status"] == "surcharge"
    assert result["fill_ratio"] is None
    assert result["depth_m"] is None
    assert result["velocity_mps"] is None
    assert result["warnings"]


def test_hydraulic_profile_checks_inverts_and_junction_flow_balance():
    nodes = [
        {"id": "mh1", "data": {"unitType": "manhole", "labelFa": "منهول ۱", "params": {"ground_elev_m": 102, "invert_elev_m": 100, "lateral_inflow_lps": 20}}},
        {"id": "pipe1", "data": {"unitType": "pipe", "labelFa": "لوله ۱", "params": {"length_m": 100, "diameter_mm": 300, "slope": 0.002, "n_manning": 0.013, "design_flow_lps": 20}}},
        {"id": "mh2", "data": {"unitType": "manhole", "labelFa": "منهول ۲", "params": {"ground_elev_m": 101, "invert_elev_m": 99.8, "lateral_inflow_lps": 0}}},
        {"id": "pipe2", "data": {"unitType": "pipe", "labelFa": "لوله ۲", "params": {"length_m": 80, "diameter_mm": 300, "slope": 0.002, "n_manning": 0.013, "design_flow_lps": 20}}},
        {"id": "outfall", "data": {"unitType": "outfall", "labelFa": "خروجی", "params": {"invert_elev_m": 99.64, "max_flow_lps": 80}}},
    ]
    edges = [
        {"id": "e1", "source": "mh1", "target": "pipe1"},
        {"id": "e2", "source": "pipe1", "target": "mh2"},
        {"id": "e3", "source": "mh2", "target": "pipe2"},
        {"id": "e4", "source": "pipe2", "target": "outfall"},
    ]
    result = build_hydraulic_profile(nodes, edges)

    assert result["pipe_count"] == 2
    assert result["total_length_m"] == 180
    assert len(result["segments"]) == 2
    assert abs(result["segments"][0]["calculated_downstream_invert_m"] - 99.8) < 1e-9
    assert abs(result["segments"][1]["calculated_downstream_invert_m"] - 99.64) < 1e-9
    manholes = [item for item in result["flow_balance"] if item["node_id"].startswith("mh")]
    assert all(abs(item["residual_lps"]) < 1e-9 for item in manholes)


def test_network_design_uses_per_node_parameters_and_exports_profile(client):
    create = client.post(
        "/api/projects",
        json={"name": "Node Specific Hydraulic Profile", "capacity_m3_d": 8000},
    )
    assert create.status_code == 200
    project_id = create.json()["id"]

    network = client.get(f"/api/projects/{project_id}/network")
    assert network.status_code == 200
    node_ids = {node["id"] for node in network.json()["nodes"]}
    assert {"mh1", "pipe1", "mh2", "pipe2", "outfall"} <= node_ids

    baseline = client.post(f"/api/projects/{project_id}/network/design-runs")
    assert baseline.status_code == 200, baseline.text
    baseline_hash = baseline.json()["input_hash"]

    def update_node(unit_type: str, node_id: str, params: dict):
        response = client.put(
            f"/api/projects/{project_id}/unit-params/{unit_type}",
            json={"unit_type": unit_type, "node_id": node_id, "params": params},
        )
        assert response.status_code == 200, response.text

    update_node("manhole", "mh1", {"ground_elev_m": 102, "invert_elev_m": 100, "lateral_inflow_lps": 18})
    update_node("pipe", "pipe1", {"length_m": 50, "slope": 0.003, "design_flow_lps": 18})
    update_node("manhole", "mh2", {"ground_elev_m": 101, "invert_elev_m": 99.85})
    update_node("pipe", "pipe2", {"length_m": 80, "slope": 0.002, "design_flow_lps": 18})
    update_node("outfall", "outfall", {"invert_elev_m": 99.69, "max_flow_lps": 80})

    design = client.post(f"/api/projects/{project_id}/network/design-runs")
    assert design.status_code == 200, design.text
    body = design.json()
    profile = body["mass_balance"]["hydraulic_profile"]
    assert body["status"] == "partial"
    assert len(profile["segments"]) == 2
    assert profile["segments"][0]["length_m"] == 50
    assert profile["segments"][1]["length_m"] == 80
    assert body["mass_balance"]["node_results"]["pipe1"]["params_used"]["length_m"] == 50
    assert body["mass_balance"]["node_results"]["pipe2"]["params_used"]["length_m"] == 80
    assert all("node_id" in trace for trace in body["traces"])
    assert body["input_hash"] != baseline_hash

    repeated = client.post(f"/api/projects/{project_id}/network/design-runs")
    assert repeated.status_code == 200
    assert repeated.json()["input_hash"] == body["input_hash"]

    qto = client.post(
        f"/api/projects/{project_id}/qto?kind=network&design_run_id={body['id']}"
    )
    assert qto.status_code == 200, qto.text
    codes = {item["code"] for item in qto.json()}
    assert any(code.endswith("-PIPE1") for code in codes)
    assert any(code.endswith("-PIPE2") for code in codes)

    excel = client.get(
        f"/api/projects/{project_id}/reports/excel?kind=network&design_run_id={body['id']}"
    )
    assert excel.status_code == 200
    workbook = load_workbook(BytesIO(excel.content), read_only=True)
    assert "Hydraulic Profile" in workbook.sheetnames
    assert "Junction Balance" in workbook.sheetnames
    assert "Network Node Results" in workbook.sheetnames
    profile_sheet = workbook["Hydraulic Profile"]
    headers = [cell.value for cell in next(profile_sheet.iter_rows(min_row=1, max_row=1))]
    assert "Water level start (m)" in headers
    assert "Water level end (m)" in headers

    pdf = client.get(
        f"/api/projects/{project_id}/reports/pdf?kind=network&design_run_id={body['id']}"
    )
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
