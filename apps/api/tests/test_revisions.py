from app.core.database import SessionLocal
from app.core.security import create_access_token, hash_password
from app.models import User


def account(username, role):
    with SessionLocal() as db:
        user = User(username=username, full_name=username, role=role,
                    hashed_password=hash_password("Test-Strong-Password-123"), is_active=True,
                    must_change_password=False)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id, {"Authorization": "Bearer " + create_access_token(username, role)}


def test_checkpoint_restore_review_and_audit(client):
    author_id, author = account("author-engineer", "engineer")
    _, reviewer = account("independent-admin", "admin")
    _, outsider = account("unrelated-engineer", "engineer")
    project = client.post("/api/projects", headers=author, json={"name": "Checkpoint plant", "capacity_m3_d": 10000})
    assert project.status_code == 200, project.text
    pid = project.json()["id"]
    base = f"/api/projects/{pid}"
    first = client.post(base + "/revisions", headers=author, json={"title": "Initial design"})
    assert first.status_code == 201, first.text
    r = first.json()
    rid = r["id"]
    assert r["is_current"] and r["status"] == "draft"
    assert client.get(base + "/revisions", headers=outsider).status_code == 404
    changed = client.patch(base, headers=author, json={"capacity_m3_d": 20000})
    assert changed.status_code == 200, changed.text
    detail = client.get(base + f"/revisions/{rid}", headers=author).json()
    assert detail["snapshot"]["basis"]["capacity_m3_d"] == 10000
    assert not detail["is_current"]
    submitted = client.post(base + f"/revisions/{rid}/submit", headers=author)
    assert submitted.status_code == 200
    denied = client.post(base + f"/revisions/{rid}/decision", headers=author, json={"decision":"approved","note":"Checked"})
    assert denied.status_code == 403
    approved = client.post(base + f"/revisions/{rid}/decision", headers=reviewer, json={"decision":"approved","note":"Independent review"})
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert not approved.json()["is_current"]
    run = client.post(base + "/design-runs", headers=author)
    assert run.status_code == 200, run.text
    restored = client.post(base + f"/revisions/{rid}/restore", headers=author)
    assert restored.status_code == 200, restored.text
    assert restored.json()["status"] == "draft"
    assert client.get(base, headers=author).json()["capacity_m3_d"] == 10000
    assert client.get(base, headers=author).json()["owner_id"] == author_id
    assert client.get(base + "/design-runs/latest", headers=author).status_code == 404
    history = client.get(base + "/revisions", headers=author).json()
    assert len(history) == 3
    assert any(v["status"] == "approved" for v in history)
    assert any("پشتیبان" in v["title"] for v in history)
    assert client.get(base + "/audit", headers=outsider).status_code == 404
    events = client.get(base + "/audit", headers=author).json()
    assert {"project.created","project.basis_updated","revision.created","revision.approved","revision.restored","design.plant_run"} <= {e["action"] for e in events}
    assert client.get("/api/admin/audit", headers=author).status_code == 403
    assert client.get("/api/admin/audit", headers=reviewer).status_code == 200


def test_independent_review_and_viewer_cannot_restore(client):
    _, admin = account("admin-author", "admin")
    viewer_id, viewer = account("viewer-review", "viewer")
    project = client.post("/api/projects", headers=admin, json={"name":"Review plant"}).json()
    base = f"/api/projects/{project['id']}"
    r = client.post(base+"/revisions", headers=admin,json={"title":"Review checkpoint"}).json()
    url = base + f"/revisions/{r['id']}"
    assert client.post(url+"/submit",headers=admin).status_code == 200
    assert client.post(url+"/decision",headers=admin,json={"decision":"approved","note":"Self review"}).status_code == 403
    grant=client.put(f"/api/admin/projects/{project['id']}/members/{viewer_id}",headers=admin,json={"role":"viewer"})
    assert grant.status_code == 200
    assert client.get(url,headers=viewer).status_code == 200
    assert client.post(url+"/restore",headers=viewer).status_code == 403
    assert client.post(base+"/revisions",headers=viewer,json={"title":"Forbidden"}).status_code == 403
