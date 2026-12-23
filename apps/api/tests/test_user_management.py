from app.core.database import SessionLocal
from app.core.security import create_access_token, hash_password, verify_password
from app.models import Project, User


def _create_user(username: str, role: str, password: str = "Strong-Test-Pass-2026!") -> User:
    db = SessionLocal()
    try:
        user = User(
            username=username,
            full_name=username.title(),
            role=role,
            hashed_password=hash_password(password),
            is_active=True,
            must_change_password=False,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()


def _headers(username: str, role: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(username, role)}"}


def test_admin_user_lifecycle_and_first_login_password_change(client):
    admin = _create_user("root-admin", "admin")
    admin_headers = _headers(admin.username, admin.role)

    denied = client.get("/api/admin/users")
    assert denied.status_code == 403

    created = client.post(
        "/api/admin/users",
        headers=admin_headers,
        json={
            "username": "new.engineer",
            "full_name": "مهندس تازه",
            "email": "engineer@example.org",
            "role": "engineer",
            "password": "Initial-Password-2026!",
        },
    )
    assert created.status_code == 201, created.text
    user = created.json()
    assert user["username"] == "new.engineer"
    assert user["must_change_password"] is True
    assert "hashed_password" not in user

    login = client.post(
        "/api/auth/login",
        json={"username": "new.engineer", "password": "Initial-Password-2026!"},
    )
    assert login.status_code == 200, login.text
    session = login.json()
    assert session["must_change_password"] is True

    changed = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {session['access_token']}"},
        json={
            "current_password": "Initial-Password-2026!",
            "new_password": "Personal-Password-2026!",
        },
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["must_change_password"] is False
    revoked = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {session['access_token']}"},
    )
    assert revoked.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={"username": "new.engineer", "password": "Personal-Password-2026!"},
    )
    assert new_login.status_code == 200
    assert new_login.json()["must_change_password"] is False

    users = client.get("/api/admin/users", headers=admin_headers)
    assert users.status_code == 200
    assert any(item["username"] == "new.engineer" for item in users.json())


def test_project_ownership_and_viewer_permissions_are_enforced(client):
    admin = _create_user("scope-admin", "admin")
    engineer = _create_user("scope-engineer", "engineer")
    viewer = _create_user("scope-viewer", "viewer")
    admin_headers = _headers(admin.username, admin.role)
    engineer_headers = _headers(engineer.username, engineer.role)
    viewer_headers = _headers(viewer.username, viewer.role)

    project_response = client.post(
        "/api/projects",
        headers=admin_headers,
        json={"name": "پروژه مالکیت", "capacity_m3_d": 12000, "standard_id": "dwa_a131"},
    )
    assert project_response.status_code == 200, project_response.text
    project_id = project_response.json()["id"]
    assert project_response.json()["owner_id"] == admin.id

    hidden = client.get(f"/api/projects/{project_id}", headers=engineer_headers)
    assert hidden.status_code == 404

    share = client.put(
        f"/api/admin/projects/{project_id}/members/{viewer.id}",
        headers=admin_headers,
        json={"role": "viewer"},
    )
    assert share.status_code == 200, share.text

    visible = client.get(f"/api/projects/{project_id}", headers=viewer_headers)
    assert visible.status_code == 200
    forbidden = client.patch(
        f"/api/projects/{project_id}",
        headers=viewer_headers,
        json={"name": "تغییر غیرمجاز"},
    )
    assert forbidden.status_code == 403

    removed = client.delete(
        f"/api/admin/projects/{project_id}/members/{viewer.id}",
        headers=admin_headers,
    )
    assert removed.status_code == 204
    hidden_again = client.get(f"/api/projects/{project_id}", headers=viewer_headers)
    assert hidden_again.status_code == 404


def test_inactive_users_cannot_reuse_existing_tokens(client):
    admin = _create_user("deactivate-admin", "admin")
    target = _create_user("deactivated-user", "engineer")
    admin_headers = _headers(admin.username, admin.role)
    old_token = _headers(target.username, target.role)

    response = client.patch(
        f"/api/admin/users/{target.id}",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert response.status_code == 200
    rejected = client.get("/api/projects", headers=old_token)
    assert rejected.status_code == 401
