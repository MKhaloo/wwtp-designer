import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.engineering_validation import validate_graph
from app.api.routes import projects as project_routes
from app.core.bootstrap import ensure_bootstrap_admin
from app.core.config import Settings, settings
from app.main import app


def _create_project(client, name: str = "Professional plant") -> int:
    response = client.post(
        "/api/projects",
        json={"name": name, "capacity_m3_d": 12_000, "standard_id": "dwa_a131"},
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]


def test_engineering_input_and_unit_parameter_validation(client):
    invalid_capacity = client.post("/api/projects", json={"name": "Bad flow", "capacity_m3_d": 0})
    assert invalid_capacity.status_code == 422

    invalid_relationship = client.post(
        "/api/projects",
        json={"name": "Bad COD", "bod_mg_l": 400, "cod_mg_l": 300},
    )
    assert invalid_relationship.status_code == 422

    project_id = _create_project(client)
    too_few_channels = client.put(
        f"/api/projects/{project_id}/unit-params/screen",
        json={"params": {"n_channels": 0}},
    )
    assert too_few_channels.status_code == 422

    path_body_mismatch = client.put(
        f"/api/projects/{project_id}/unit-params/screen",
        json={"unit_type": "grit", "params": {"n_channels": 2}},
    )
    assert path_body_mismatch.status_code == 422

    valid_path_only = client.put(
        f"/api/projects/{project_id}/unit-params/screen",
        json={"params": {"n_channels": 3}},
    )
    assert valid_path_only.status_code == 200
    assert valid_path_only.json()["unit_params"]["screen"]["n_channels"] == 3


def test_graph_validator_rejects_invalid_topology_and_warns_shared_params():
    valid_screen = {"id": "a", "data": {"unitType": "screen"}}
    valid_grit = {"id": "b", "data": {"unitType": "grit"}}

    with pytest.raises(HTTPException, match="تکراری"):
        validate_graph([valid_screen, {"id": "a", "data": {"unitType": "grit"}}], [], "dwa_a131")

    with pytest.raises(HTTPException, match="پشتیبانی"):
        validate_graph([{"id": "a", "data": {"unitType": "unknown"}}], [], "dwa_a131")

    with pytest.raises(HTTPException, match="اتصال نامعتبر"):
        validate_graph([valid_screen], [{"id": "e1", "source": "a", "target": "missing"}], "dwa_a131")

    with pytest.raises(HTTPException, match="جدا"):
        validate_graph(
            [
                valid_screen,
                valid_grit,
                {"id": "c", "data": {"unitType": "aeration"}},
                {"id": "d", "data": {"unitType": "disinfection"}},
            ],
            [
                {"id": "e1", "source": "a", "target": "b"},
                {"id": "e2", "source": "c", "target": "d"},
            ],
            "dwa_a131",
        )

    warnings = validate_graph(
        [valid_screen, {"id": "b", "data": {"unitType": "screen"}}],
        [{"id": "e1", "source": "a", "target": "b"}],
        "dwa_a131",
    )
    assert any("مشترک" in warning and "screen" in warning for warning in warnings)


def test_api_blocks_dangling_graph_before_design(client):
    project_id = _create_project(client, "Invalid graph")
    graph = client.get(f"/api/projects/{project_id}/flowsheet").json()
    graph["edges"][0]["target"] = "missing-node"
    saved = client.put(
        f"/api/projects/{project_id}/flowsheet",
        json={"nodes": graph["nodes"], "edges": graph["edges"], "viewport": graph["viewport"]},
    )
    assert saved.status_code == 200
    design = client.post(f"/api/projects/{project_id}/design-runs")
    assert design.status_code == 422


def test_reproducible_lineage_run_isolation_and_report_selection(client, monkeypatch):
    project_id = _create_project(client, "Lineage plant")

    first = client.post(f"/api/projects/{project_id}/design-runs")
    second = client.post(f"/api/projects/{project_id}/design-runs")
    assert first.status_code == second.status_code == 200
    first_run = first.json()
    plant_run = second.json()
    assert plant_run["run_kind"] == "plant"
    assert len(plant_run["input_hash"]) == 64
    assert first_run["input_hash"] == plant_run["input_hash"]
    assert plant_run["input_snapshot"]["capacity_m3_d"] == 12_000
    assert plant_run["graph_snapshot"]["nodes"]

    network = client.post(f"/api/projects/{project_id}/network/design-runs")
    assert network.status_code == 200
    network_run = network.json()
    assert network_run["run_kind"] == "network"
    assert network_run["standard_id"] == "network_gravity"
    assert network_run["graph_snapshot"]["validation_warnings"]

    latest_plant = client.get(f"/api/projects/{project_id}/design-runs/latest")
    latest_network = client.get(f"/api/projects/{project_id}/design-runs/latest?kind=network")
    assert latest_plant.json()["id"] == plant_run["id"]
    assert latest_network.json()["id"] == network_run["id"]

    plant_qto = client.post(f"/api/projects/{project_id}/qto?design_run_id={plant_run['id']}")
    assert plant_qto.status_code == 200
    assert {item["design_run_id"] for item in plant_qto.json()} == {plant_run["id"]}
    plant_boq = client.post(f"/api/projects/{project_id}/estimate?design_run_id={plant_run['id']}")
    assert plant_boq.status_code == 200
    assert {line["design_run_id"] for line in plant_boq.json()} == {plant_run["id"]}

    network_qto = client.post(f"/api/projects/{project_id}/qto?design_run_id={network_run['id']}")
    assert network_qto.status_code == 200
    network_boq = client.post(f"/api/projects/{project_id}/estimate?design_run_id={network_run['id']}")
    assert network_boq.status_code == 200
    assert {line["design_run_id"] for line in network_boq.json()} == {network_run["id"]}

    captured: dict = {}

    def fake_pdf(project, run, boq):
        captured["run_id"] = run.id
        captured["boq_run_ids"] = {line.design_run_id for line in boq}
        return b"%PDF-1.4\n"

    monkeypatch.setattr(project_routes, "build_pdf", fake_pdf)
    report = client.get(f"/api/projects/{project_id}/reports/pdf")
    assert report.status_code == 200
    assert captured == {"run_id": plant_run["id"], "boq_run_ids": {plant_run["id"]}}


def test_startup_is_non_destructive_and_readiness_checks_schema(client):
    project_id = _create_project(client, "Persistent project")
    assert client.get("/ready").json() == {"status": "ready", "database": "ok", "schema": "ok"}

    # A second application lifespan must never erase an existing project.
    with TestClient(app) as restarted:
        persisted = restarted.get(f"/api/projects/{project_id}")
        assert persisted.status_code == 200
        assert persisted.json()["name"] == "Persistent project"


def test_anonymous_access_is_explicitly_gated(client, monkeypatch):
    monkeypatch.setattr(settings, "allow_anonymous_dev", False)
    response = client.get("/api/projects")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_production_settings_reject_insecure_auth_configuration():
    with pytest.raises(ValidationError, match="SECRET_KEY must be changed"):
        Settings(_env_file=None, app_env="production", allow_anonymous_dev=False)
    with pytest.raises(ValidationError, match="ALLOW_ANONYMOUS_DEV"):
        Settings(
            _env_file=None,
            app_env="production",
            allow_anonymous_dev=True,
            secret_key="a-secure-production-secret-key-over-32-chars",
        )

    secure = Settings(
        _env_file=None,
        app_env="production",
        allow_anonymous_dev=False,
        secret_key="a-secure-production-secret-key-over-32-chars",
        admin_password="a-secure-admin-password",
    )
    assert secure.app_env == "production"


def test_stub_login_is_disabled_in_production(client, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "admin_username", "site-admin")
    monkeypatch.setattr(settings, "admin_password", type(settings.admin_password)("a-secure-admin-password"))
    ensure_bootstrap_admin()
    response = client.post("/api/auth/login", json={"username": "engineer", "password": "engineer"})
    assert response.status_code == 401
    valid = client.post("/api/auth/login", json={"username": "site-admin", "password": "a-secure-admin-password"})
    assert valid.status_code == 200
    assert valid.json()["role"] == "admin"
