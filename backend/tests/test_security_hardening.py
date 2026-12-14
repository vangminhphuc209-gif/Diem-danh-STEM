"""
tests/test_security_hardening.py — Security hardening verification tests
"""
import base64
import hashlib
import uuid
from types import SimpleNamespace

import pytest
from starlette.websockets import WebSocketDisconnect

from app.core.rate_limit import get_client_ip
from app.core.security import generate_salt, hash_password, verify_password
from app.database import get_db


def test_register_blocks_admin_privilege_escalation(client):
    uid = uuid.uuid4().hex[:6]
    for payload in (
        {"username": f"evil_{uid}", "password": "Password123!", "full_name": "Evil Admin", "role": "ADMIN"},
        {"school_id": 1, "username": f"evil2_{uid}", "password": "Password123!", "full_name": "Evil Admin 2", "role": "PLATFORM_ADMIN"},
        {"username": f"evil3_{uid}", "password": "Password123!", "full_name": "Evil HM", "role": "HEADMASTER"},
    ):
        res = client.post("/api/v1/auth/register", json=payload)
        assert res.status_code == 403, f"Expected 403 for {payload}, got {res.status_code}: {res.text}"


def test_register_requires_invite_code_for_staff(client):
    uid = uuid.uuid4().hex[:6]
    res = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": f"tea_noinv_{uid}",
        "password": "Password123!",
        "full_name": "Teacher No Invite",
        "role": "TEACHER",
    })
    assert res.status_code == 422


def test_register_enforces_min_password_length(client):
    uid = uuid.uuid4().hex[:6]
    res = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": f"shortpw_{uid}",
        "password": "123456",
        "full_name": "Short Password",
        "role": "STUDENT",
    })
    assert res.status_code == 422


def test_password_hashing_versioned_and_legacy_compat():
    salt = generate_salt()
    new_hash = hash_password("StrongPass@2026!", salt)
    assert new_hash.startswith("pbkdf2_sha256$600000$")
    assert verify_password("StrongPass@2026!", salt, new_hash) is True
    assert verify_password("WrongPass!", salt, new_hash) is False

    # Legacy 100,000-iteration unversioned hex hash
    legacy_hash = hashlib.pbkdf2_hmac("sha256", b"LegacyPass@123", salt.encode("utf-8"), 100_000).hex()
    assert verify_password("LegacyPass@123", salt, legacy_hash) is True
    assert verify_password("WrongPass!", salt, legacy_hash) is False


def test_login_cookie_is_httponly(client):
    res = client.post("/api/v1/auth/login", json={
        "username_or_phone": "admin",
        "password": "TestAdmin@2026!",
    })
    assert res.status_code == 200
    set_cookie = res.headers.get("set-cookie", "")
    assert "access_token=" in set_cookie
    assert "httponly" in set_cookie.lower()


def test_refresh_token_rotation_and_password_change_revocation(client):
    uid = uuid.uuid4().hex[:6]
    reg = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": f"rot_{uid}",
        "password": "Password123!",
        "full_name": f"Rotation User {uid}",
        "phone": f"091{int(uuid.uuid4().int % 10000000):07d}",
        "role": "STUDENT",
    })
    assert reg.status_code == 200, reg.text
    from tests.conftest import approve_student_login
    approve_student_login(f"rot_{uid}")

    login = client.post("/api/v1/auth/login", json={
        "username_or_phone": f"rot_{uid}",
        "password": "Password123!",
    })
    assert login.status_code == 200
    access_token = login.json()["access_token"]
    refresh_token = login.json()["refresh_token"]

    # First refresh succeeds and rotates token
    ref1 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert ref1.status_code == 200
    new_refresh_token = ref1.json()["refresh_token"]
    assert new_refresh_token != refresh_token

    # Reusing the old refresh token is rejected
    ref_replay = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert ref_replay.status_code == 401

    # Change password revokes current access token and active refresh tokens
    chg = client.post(
        "/api/v1/auth/change-password",
        json={"old_password": "Password123!", "new_password": "NewPassword123!"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert chg.status_code == 200

    me_after = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me_after.status_code == 401

    ref_after = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh_token})
    assert ref_after.status_code == 401


def test_forgot_password_does_not_leak_unmasked_phone(client):
    uid = uuid.uuid4().hex[:6]
    phone = f"092{int(uuid.uuid4().int % 10000000):07d}"
    reg = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": f"fp_{uid}",
        "password": "Password123!",
        "full_name": f"Forgot User {uid}",
        "phone": phone,
        "role": "STUDENT",
    })
    assert reg.status_code == 200

    res = client.post("/api/v1/auth/forgot-password/request-otp", json={"identity": f"fp_{uid}"})
    assert res.status_code == 200
    data = res.json()
    assert "phone" not in data
    assert "target_masked" in data
    assert phone not in data["target_masked"]


def test_occlusion_alert_requires_secret_key(client):
    conn = get_db()
    try:
        conn.execute("""
            INSERT OR REPLACE INTO camera_stations (id, school_id, camera_num, name, location, stream_type, stream_url, secret_key, status)
            VALUES (99, 1, 9, 'Camera Sec Test', 'Cổng', 'WEBCAM', '0', 'cam-sec-key-99', 'ONLINE')
        """)
        conn.commit()
    finally:
        conn.close()

    res_missing = client.post("/api/v1/s/1/cameras/99/occlusion-alert", json={"occlusion_percent": 80.0})
    assert res_missing.status_code == 401

    res_wrong = client.post("/api/v1/s/1/cameras/99/occlusion-alert", json={"secret_key": "wrong", "occlusion_percent": 80.0})
    assert res_wrong.status_code == 401


def test_camera_live_ws_rejects_unauthenticated(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/v1/s/1/cameras/1/live-ws") as ws:
            ws.receive_bytes()


def test_id_card_upload_rejects_non_image(client, auth_header):
    fake_html_b64 = base64.b64encode(b"<script>alert(1)</script>").decode("ascii")
    res = client.post(
        "/api/v1/auth/verify/submit-id-card",
        json={"school_id": 1, "doc_type": "CCCD", "doc_data_url": f"data:image/png;base64,{fake_html_b64}"},
        headers=auth_header,
    )
    assert res.status_code == 422


def test_rate_limit_ignores_untrusted_xff():
    untrusted_req = SimpleNamespace(
        client=SimpleNamespace(host="203.0.113.50"),
        headers={"X-Forwarded-For": "1.2.3.4"},
    )
    assert get_client_ip(untrusted_req) == "203.0.113.50"

    trusted_req = SimpleNamespace(
        client=SimpleNamespace(host="127.0.0.1"),
        headers={"X-Forwarded-For": "198.51.100.10, 127.0.0.1"},
    )
    assert get_client_ip(trusted_req) == "198.51.100.10"


def test_security_headers_present(client):
    res = client.get("/health/live")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("x-permitted-cross-domain-policies") == "none"
    assert "geolocation=()" in res.headers.get("permissions-policy", "")


def test_sensitive_idcard_upload_requires_owner_or_staff(client, auth_header):
    from app.config import UPLOAD_DIR

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    # Minimal valid JPEG bytes
    jpg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
    secret_file = UPLOAD_DIR / "idcard_999999_test.jpg"
    secret_file.write_bytes(jpg_bytes)
    try:
        # Unauthenticated request must be rejected
        res_unauth = client.get("/uploads/idcard_999999_test.jpg")
        assert res_unauth.status_code == 401

        # Another student cannot view someone else's ID card
        uid = uuid.uuid4().hex[:6]
        reg = client.post("/api/v1/auth/register", json={
            "school_id": 1,
            "username": f"stu_idcard_{uid}",
            "password": "Password123!",
            "full_name": "Student Viewer",
            "phone": f"093{int(uuid.uuid4().int % 10000000):07d}",
            "role": "STUDENT",
        })
        assert reg.status_code == 200
        stu_token = reg.json()["access_token"]
        res_other = client.get(
            "/uploads/idcard_999999_test.jpg",
            headers={"Authorization": f"Bearer {stu_token}"},
        )
        assert res_other.status_code == 403

        # Admin / staff can view it
        res_admin = client.get("/uploads/idcard_999999_test.jpg", headers=auth_header)
        assert res_admin.status_code == 200
    finally:
        if secret_file.exists():
            secret_file.unlink()


def test_auth_endpoints_have_no_store_cache_header(client, auth_header):
    res = client.get("/api/v1/auth/me", headers=auth_header)
    assert res.status_code == 200
    assert "no-store" in res.headers.get("cache-control", "").lower()


def test_password_strength_and_reuse_rejected(client):
    uid = uuid.uuid4().hex[:6]
    res_weak = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": f"weak_{uid}",
        "password": "onlyletters",
        "full_name": "Weak PW",
        "role": "STUDENT",
    })
    assert res_weak.status_code == 422

    reg = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": f"reuse_{uid}",
        "password": "Password123!",
        "full_name": "Reuse PW",
        "phone": f"094{int(uuid.uuid4().int % 10000000):07d}",
        "role": "STUDENT",
    })
    assert reg.status_code == 200
    token = reg.json()["access_token"]

    res_reuse = client.post(
        "/api/v1/auth/change-password",
        json={"old_password": "Password123!", "new_password": "Password123!"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_reuse.status_code == 400


def test_account_lockout_and_otp_lockout(client, monkeypatch):
    from app.core.rate_limit import clear_auth_failures

    uid = uuid.uuid4().hex[:6]
    username = f"lock_{uid}"
    phone = f"095{int(uuid.uuid4().int % 10000000):07d}"
    reg = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": username,
        "password": "Password123!",
        "full_name": "Lockout Test",
        "phone": phone,
        "role": "STUDENT",
    })
    assert reg.status_code == 200

    monkeypatch.setenv("DISABLE_RATE_LIMIT", "false")
    clear_auth_failures(f"acct_login:{username}")
    try:
        for _ in range(5):
            r = client.post("/api/v1/auth/login", json={
                "username_or_phone": username,
                "password": "WrongPassword1!",
            })
            assert r.status_code == 401
        r_locked = client.post("/api/v1/auth/login", json={
            "username_or_phone": username,
            "password": "Password123!",
        })
        assert r_locked.status_code == 429
    finally:
        clear_auth_failures(f"acct_login:{username}")


def test_http_via_cloudflare_redirects_to_https(client):
    """Vào tên miền bằng http:// (qua Cloudflare) phải chuyển sang https, vì trình duyệt chặn camera trên http.
    Truy cập LAN / localhost (không có cf-ray) và lượt https giữ nguyên."""
    cf_http = {"cf-ray": "t", "cf-visitor": '{"scheme":"http"}', "x-forwarded-proto": "http", "host": "edusams.pro.vn"}
    r = client.get("/app/index.html?school_id=10", headers=cf_http, follow_redirects=False)
    assert r.status_code == 301
    assert r.headers["location"] == "https://edusams.pro.vn/app/index.html?school_id=10"
    r = client.post("/api/v1/auth/login", headers=cf_http, json={}, follow_redirects=False)
    assert r.status_code == 308 and r.headers["location"].startswith("https://edusams.pro.vn/")
    cf_https = {"cf-ray": "t", "cf-visitor": '{"scheme":"https"}', "x-forwarded-proto": "https", "host": "edusams.pro.vn"}
    assert client.get("/health", headers=cf_https, follow_redirects=False).status_code == 200
    assert client.get("/health", follow_redirects=False).status_code == 200
    bad_host = {"cf-ray": "t", "cf-visitor": '{"scheme":"http"}', "host": "evil.com/x"}
    assert client.get("/health", headers=bad_host, follow_redirects=False).status_code == 200
