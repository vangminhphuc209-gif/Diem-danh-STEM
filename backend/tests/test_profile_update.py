"""Unit tests for PUT /api/v1/auth/me (self-update phone, email/Gmail, full_name)."""
import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def client(monkeypatch, tmp_path):
    db_file = tmp_path / "test_profile.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("DISABLE_RATE_LIMIT", "true")

    import app.config as cfg
    import app.database as db_mod
    monkeypatch.setattr(cfg, "DB_PATH", db_file)
    monkeypatch.setattr(db_mod, "DB_PATH", db_file)

    db_mod.init_db()

    from app.main import app as fastapi_app
    from app.core.security import generate_salt, hash_password
    from app.routers.auth import _make_token

    conn = db_mod.get_db()
    try:
        conn.execute(
            "INSERT INTO schools (id, school_code, name) VALUES (1, 'test-school', 'Truong Test')"
        )
        salt = generate_salt()
        pw_hash = hash_password("TestPass123!", salt)
        conn.execute(
            """INSERT INTO users (id, school_id, username, email, phone, password_hash, salt, full_name, role, status, verified_status)
               VALUES (101, 1, 'hs_test1', 'old@gmail.com', '0901111111', ?, ?, 'Nguyen Van A', 'STUDENT', 'ACTIVE', 'VERIFIED')""",
            (pw_hash, salt),
        )
        conn.execute(
            """INSERT INTO users (id, school_id, username, email, phone, password_hash, salt, full_name, role, status, verified_status)
               VALUES (102, 1, 'hs_test2', 'other@gmail.com', '0902222222', ?, ?, 'Tran Thi B', 'STUDENT', 'ACTIVE', 'VERIFIED')""",
            (pw_hash, salt),
        )
        conn.commit()
        user_row = dict(conn.execute("SELECT * FROM users WHERE id=101").fetchone())
    finally:
        conn.close()

    token = _make_token(user_row)
    tc = TestClient(fastapi_app)
    tc.headers.update({"Authorization": f"Bearer {token}"})
    return tc


def test_update_phone_and_gmail_success(client):
    res = client.put(
        "/api/v1/auth/me",
        json={"phone": "+84 912 345 678", "email": "HocSinhMoi@Gmail.com", "full_name": "Nguyen Van An"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["status"] == "success"
    assert data["user"]["phone"] == "0912345678"
    assert data["user"]["email"] == "hocsinhmoi@gmail.com"
    assert data["user"]["full_name"] == "Nguyen Van An"

    # Verify persisted in GET /api/v1/auth/me
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["phone"] == "0912345678"
    assert me.json()["user"]["email"] == "hocsinhmoi@gmail.com"


def test_update_invalid_phone_and_email(client):
    r1 = client.put("/api/v1/auth/me", json={"phone": "12345"})
    assert r1.status_code == 422

    r2 = client.put("/api/v1/auth/me", json={"email": "not-an-email"})
    assert r2.status_code == 422


def test_update_duplicate_phone_in_same_school_rejected(client):
    res = client.put("/api/v1/auth/me", json={"phone": "0902222222"})
    assert res.status_code == 409
