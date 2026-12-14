"""
tests/test_qr_login.py — Đăng nhập nhanh bằng mã QR in sẵn (tài khoản Ban giám khảo).
"""
import secrets
import pytest

from app.database import get_db
from app.core.security import generate_salt, hash_password
from app.routers.auth import hash_quick_login_code

USERS = ("qr_bgk", "qr_teacher", "qr_pending")


@pytest.fixture(scope="module")
def qr():
    conn = get_db()
    salt = generate_salt(); h = hash_password("Qr@123456", salt)
    codes = {}
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(f"DELETE FROM quick_login_links WHERE user_id IN (SELECT id FROM users WHERE username IN ({','.join('?'*len(USERS))}))", USERS)
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?'*len(USERS))})", USERS)

        def user(name, role, approved):
            return conn.execute("""INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, login_approved)
                                   VALUES (1, ?, ?, ?, ?, ?, 'ACTIVE', ?)""", (name, h, salt, name, role, approved)).lastrowid

        def link(key, uid, expires="2099-01-01 00:00:00", revoked=None):
            codes[key] = secrets.token_urlsafe(24)
            conn.execute("INSERT INTO quick_login_links (user_id, code_hash, expires_at, revoked_at) VALUES (?,?,?,?)",
                         (uid, hash_quick_login_code(codes[key]), expires, revoked))

        bgk = user("qr_bgk", "STUDENT", 1)
        link("ok", bgk)
        link("expired", bgk, expires="2000-01-01 00:00:00")
        link("revoked", bgk, revoked="2026-01-01 00:00:00")
        link("teacher", user("qr_teacher", "TEACHER", 1))
        link("pending", user("qr_pending", "STUDENT", 0))
        conn.commit()
    finally:
        conn.close()
    yield codes
    conn = get_db()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        ids = f"SELECT id FROM users WHERE username IN ({','.join('?'*len(USERS))})"
        conn.execute(f"DELETE FROM quick_login_links WHERE user_id IN ({ids})", USERS)
        conn.execute(f"DELETE FROM user_refresh_tokens WHERE user_id IN ({ids})", USERS)
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?'*len(USERS))})", USERS)
        conn.commit()
    finally:
        conn.close()


def go(client, code):
    return client.post("/api/v1/auth/qr-login", json={"code": code})


def test_valid_code_logs_in(client, qr):
    r = go(client, qr["ok"])
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["user"]["username"] == "qr_bgk" and d["access_token"] and d["refresh_token"]
    assert "password_hash" not in d["user"] and "salt" not in d["user"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {d['access_token']}"})
    assert me.status_code == 200


def test_code_is_reusable_and_counted(client, qr):
    assert go(client, qr["ok"]).status_code == 200
    conn = get_db()
    try:
        n = conn.execute("SELECT use_count FROM quick_login_links WHERE code_hash=?", (hash_quick_login_code(qr["ok"]),)).fetchone()[0]
    finally:
        conn.close()
    assert n >= 2


@pytest.mark.parametrize("key", ["expired", "revoked"])
def test_expired_or_revoked_rejected(client, qr, key):
    assert go(client, qr[key]).status_code == 401


def test_wrong_or_short_code_rejected(client, qr):
    assert go(client, qr["ok"][:-3] + "abc").status_code == 401
    assert go(client, "short").status_code == 401


def test_staff_account_cannot_use_qr(client, qr):
    assert go(client, qr["teacher"]).status_code == 403


def test_unapproved_student_blocked(client, qr):
    r = go(client, qr["pending"])
    assert r.status_code == 403 and r.json()["detail"]["code"] == "PENDING_LOGIN_APPROVAL"


# ── Một mã QR chung chia nhiều suất ──────────────────────────────────────
POOL_USERS = ("qrp_1", "qrp_2")


@pytest.fixture(scope="module")
def pool():
    conn = get_db()
    salt = generate_salt(); h = hash_password("Qr@123456", salt)
    code = secrets.token_urlsafe(24)
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        uids = []
        for i, name in enumerate(POOL_USERS, 1):
            uid = conn.execute("""INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, login_approved)
                                  VALUES (1, ?, ?, ?, ?, 'STUDENT', 'ACTIVE', 1)""", (name, h, salt, name)).lastrowid
            conn.execute("""INSERT INTO students (user_id, school_id, student_code, full_name, qr_token, is_active, is_deleted)
                            VALUES (?, 1, ?, ?, ?, 1, 0)""", (uid, f"QRP-{i}", name, f"QRP-TOKEN-{i}"))
            uids.append(uid)
        link = conn.execute("INSERT INTO quick_login_links (user_id, code_hash, expires_at) VALUES (?,?, '2099-01-01 00:00:00')",
                            (uids[0], hash_quick_login_code(code))).lastrowid
        for i, uid in enumerate(uids, 1):
            conn.execute("INSERT INTO quick_login_pool (link_id, slot, user_id) VALUES (?,?,?)", (link, i, uid))
        conn.commit()
    finally:
        conn.close()
    yield {"code": code, "uids": uids}
    conn = get_db()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        ids = f"SELECT id FROM users WHERE username IN ({','.join('?'*len(POOL_USERS))})"
        conn.execute(f"DELETE FROM quick_login_pool WHERE user_id IN ({ids})", POOL_USERS)
        conn.execute(f"DELETE FROM quick_login_links WHERE user_id IN ({ids})", POOL_USERS)
        conn.execute(f"DELETE FROM user_refresh_tokens WHERE user_id IN ({ids})", POOL_USERS)
        conn.execute("DELETE FROM students WHERE student_code LIKE 'QRP-%'")
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?'*len(POOL_USERS))})", POOL_USERS)
        conn.commit()
    finally:
        conn.close()


def _who(client, code, dev):
    r = client.post("/api/v1/auth/qr-login", json={"code": code, "device_id": dev})
    return r.json()["user"]["username"] if r.status_code == 200 else r.status_code


def test_pool_each_device_gets_own_slot_and_keeps_it(client, pool):
    a, b, c = "device-a-" + "x" * 20, "device-b-" + "x" * 20, "device-c-" + "x" * 20
    assert _who(client, pool["code"], a) == "qrp_1"
    assert _who(client, pool["code"], b) == "qrp_2"
    assert _who(client, pool["code"], a) == "qrp_1"
    assert _who(client, pool["code"], b) == "qrp_2"
    # Hết suất trống: lấy lại suất nhận lâu nhất mà chưa quét mặt (qrp_1)
    conn = get_db()
    try:
        conn.execute("UPDATE students SET face_photo_url='/x.jpg' WHERE student_code='QRP-2'")
        conn.commit()
    finally:
        conn.close()
    assert _who(client, pool["code"], c) == "qrp_1"
    # Mọi suất đều đã có khuôn mặt → báo hết suất, không ghi đè
    conn = get_db()
    try:
        conn.execute("UPDATE students SET face_photo_url='/y.jpg' WHERE student_code='QRP-1'")
        conn.commit()
    finally:
        conn.close()
    r = client.post("/api/v1/auth/qr-login", json={"code": pool["code"], "device_id": "device-d-" + "x" * 20})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "QR_POOL_FULL"
    # Thiết bị đã có suất vẫn vào lại được
    assert _who(client, pool["code"], b) == "qrp_2"
