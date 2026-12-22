"""Automated functional and security tests for Sistem Event Kampus."""

import re
from pathlib import Path

import pytest

from app import create_app


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _extract_csrf_token(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "CSRF token tidak ditemukan pada form HTML"
    return match.group(1)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_event_kampus.db"
    monkeypatch.setenv("FLASK_SECRET_KEY", "test-only-ephemeral-secret-key-0001")
    monkeypatch.setenv("ADMIN_USERNAME", "admin_test")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminTestPass!99")
    monkeypatch.setenv("USER_USERNAME", "mhs_test")
    monkeypatch.setenv("USER_PASSWORD", "UserTestPass!99")

    app = create_app({"TESTING": True, "DATABASE_PATH": str(db_file)})
    with app.test_client() as test_client:
        yield test_client


def _login(client, username: str, password: str):
    page = client.get("/login")
    token = _extract_csrf_token(page.get_data(as_text=True))
    return client.post(
        "/login",
        data={"csrf_token": token, "username": username, "password": password},
        follow_redirects=True,
    )


def test_health_and_unauthenticated_redirect(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    resp = client.get("/dashboard", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_1_valid_login_and_security_headers(client):
    resp = _login(client, "admin_test", "AdminTestPass!99")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Dashboard Event Kampus" in body
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"


def test_2_invalid_login_rejected(client):
    resp = _login(client, "admin_test", "PasswordSalah123")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Username atau password salah." in body

    denied_dash = client.get("/dashboard", follow_redirects=False)
    assert denied_dash.status_code == 302


def test_3_rbac_user_denied_on_admin_routes(client):
    _login(client, "mhs_test", "UserTestPass!99")

    for admin_path in ["/admin", "/admin/events/new", "/admin/audit-logs"]:
        resp = client.get(admin_path)
        assert resp.status_code == 403
        assert "403 ACCESS DENIED" in resp.get_data(as_text=True)

    # User mencoba POST langsung ke endpoint admin
    dash = client.get("/dashboard")
    token = _extract_csrf_token(dash.get_data(as_text=True))
    post_resp = client.post(
        "/admin/events/1/delete",
        data={"csrf_token": token},
    )
    assert post_resp.status_code == 403


def test_4_no_hardcoded_secrets_in_source_and_dockerignore(client):
    for filename in ["app.py", "database.py", "security.py", "Dockerfile"]:
        content = (PROJECT_ROOT / filename).read_text(encoding="utf-8")
        assert "admin123" not in content
        assert "AdminTestPass!99" not in content
        assert "ADMIN_PASSWORD =" not in content

    dockerignore = (PROJECT_ROOT / ".dockerignore").read_text(encoding="utf-8")
    assert ".env" in dockerignore
    assert "*.db" in dockerignore


def test_admin_crud_event_and_user_registration_flow(client):
    # Admin membuat event baru dengan kuota 1
    _login(client, "admin_test", "AdminTestPass!99")
    form_page = client.get("/admin/events/new")
    token = _extract_csrf_token(form_page.get_data(as_text=True))
    create_resp = client.post(
        "/admin/events/new",
        data={
            "csrf_token": token,
            "title": "Workshop Keamanan Docker",
            "category": "Workshop",
            "event_date": "2026-12-30",
            "location": "Lab Cloud",
            "quota": "1",
            "status": "OPEN",
            "description": "Praktik hardening container.",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    admin_body = create_resp.get_data(as_text=True)
    assert "Workshop Keamanan Docker" in admin_body
    assert "Manajemen Daftar Event" in admin_body
    assert "Tambah Peserta" not in admin_body
    assert "Data Pendaftaran" not in admin_body

    # Admin tidak dapat mendaftar sebagai peserta event (khusus USER)
    reg_attempt = client.post("/events/1/register", data={"csrf_token": token})
    assert reg_attempt.status_code == 403

    # Logout admin
    logout_token = _extract_csrf_token(create_resp.get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_token}, follow_redirects=True)

    # User login: dashboard tidak memuat form biodata; pendaftaran biodata ada di detail event
    dash_user = _login(client, "mhs_test", "UserTestPass!99")
    dash_html = dash_user.get_data(as_text=True)
    assert "Pendaftaran Event Mahasiswa (Isi Biodata)" not in dash_html

    detail = client.get("/events/4")
    assert detail.status_code == 200
    detail_html = detail.get_data(as_text=True)
    assert "Email Pribadi" in detail_html
    assert "Jurusan" in detail_html
    reg_token = _extract_csrf_token(detail_html)
    reg_resp = client.post(
        "/events/4/register",
        data={
            "csrf_token": reg_token,
            "name": "Budi Mahasiswa",
            "nim": "230101099",
            "email": "budi.pribadi@gmail.com",
            "department": "Teknik Informatika",
        },
        follow_redirects=True,
    )
    assert reg_resp.status_code == 200
    reg_body = reg_resp.get_data(as_text=True)
    assert "Pendaftaran event berhasil disimpan." in reg_body
    assert "budi.pribadi@gmail.com" in reg_body


def test_csrf_protection_blocks_missing_token(client):
    _login(client, "admin_test", "AdminTestPass!99")
    resp = client.post("/logout", data={})
    assert resp.status_code == 400
