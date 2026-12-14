"""
tests/test_student_login_approval.py — Học sinh đăng nhập lần đầu phải được GVCN / BGH / Admin duyệt.
"""
import pytest

from app.database import get_db
from app.core.security import generate_salt, hash_password, create_access_token

PW = "HocSinh@2026"
USERS = ("ap_stu_1", "ap_stu_2", "ap_stu_3", "ap_old_stu", "ap_gvcn", "ap_gv_khac")


def _tok(uid, role):
    return create_access_token({"sub": str(uid), "user_id": uid, "school_id": 1, "role": role,
                                "username": f"u{uid}", "full_name": "T"})


@pytest.fixture(scope="module")
def ap():
    conn = get_db()
    salt = generate_salt(); h = hash_password(PW, salt)
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(f"DELETE FROM students WHERE student_code LIKE 'AP-%'")
        conn.execute(f"DELETE FROM classes WHERE name IN ('AP-10A1','AP-10A2')")
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?'*len(USERS))})", USERS)

        def user(name, role, approved=None, last_login=None):
            return conn.execute("""INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status,
                                   verified_status, login_approved, last_login_at)
                                   VALUES (1,?,?,?,?,?, 'ACTIVE', 'VERIFIED', ?, ?)""",
                                (name, h, salt, name, role, approved, last_login)).lastrowid
        gvcn, gvk = user("ap_gvcn", "TEACHER", 1), user("ap_gv_khac", "TEACHER", 1)
        c1 = conn.execute("INSERT INTO classes (school_id, name, grade_level, homeroom_teacher_id, is_active) VALUES (1,'AP-10A1',10,?,1)", (gvcn,)).lastrowid
        c2 = conn.execute("INSERT INTO classes (school_id, name, grade_level, homeroom_teacher_id, is_active) VALUES (1,'AP-10A2',10,?,1)", (gvk,)).lastrowid
        s1, s2, s3 = user("ap_stu_1", "STUDENT"), user("ap_stu_2", "STUDENT"), user("ap_stu_3", "STUDENT")
        old = user("ap_old_stu", "STUDENT", 1, "2026-11-01 07:00:00")
        for uid, cid, code in ((s1, c1, "AP-1"), (s2, c1, "AP-2"), (s3, c2, "AP-3"), (old, c1, "AP-OLD")):
            conn.execute("INSERT INTO students (user_id, school_id, class_id, student_code, full_name, qr_token, is_active, is_deleted) VALUES (?,1,?,?,?,?,1,0)",
                         (uid, cid, code, code, f"QR-{code}"))
        conn.commit()
    finally:
        conn.close()
    yield dict(gvcn=gvcn, gvk=gvk, c1=c1, c2=c2, s1=s1, s2=s2, s3=s3, old=old)
    conn = get_db()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("DELETE FROM user_refresh_tokens WHERE user_id IN (SELECT id FROM users WHERE username LIKE 'ap_%')")
        conn.execute("DELETE FROM students WHERE student_code LIKE 'AP-%'")
        conn.execute("DELETE FROM classes WHERE name IN ('AP-10A1','AP-10A2')")
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?'*len(USERS))})", USERS)
        conn.commit()
    finally:
        conn.close()


def login(client, username):
    return client.post("/api/v1/auth/login", json={"username_or_phone": username, "password": PW})


def H(t):
    return {"Authorization": f"Bearer {t}"}


def test_new_student_blocked_until_approved(client, ap):
    r = login(client, "ap_stu_1")
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "PENDING_LOGIN_APPROVAL"
    assert "access_token" not in r.text


def test_student_who_logged_in_before_is_not_blocked(client, ap):
    assert login(client, "ap_old_stu").status_code == 200


def test_wrong_password_still_401_not_pending(client, ap):
    r = client.post("/api/v1/auth/login", json={"username_or_phone": "ap_stu_2", "password": "Sai@12345"})
    assert r.status_code == 401


def test_homeroom_teacher_sees_only_own_class(client, ap):
    r = client.get("/api/v1/s/1/users/login-approvals", headers=H(_tok(ap["gvcn"], "TEACHER")))
    assert r.status_code == 200
    ids = {p["user_id"] for p in r.json()["pending"]}
    assert ids == {ap["s1"], ap["s2"]}
    # em đã thử đăng nhập (ap_stu_1) được xếp lên đầu
    assert r.json()["pending"][0]["user_id"] == ap["s1"]


def test_students_and_parents_cannot_approve(client, ap):
    assert client.get("/api/v1/s/1/users/login-approvals", headers=H(_tok(ap["old"], "STUDENT"))).status_code == 403
    assert client.post("/api/v1/s/1/users/login-approvals/approve", headers=H(_tok(ap["old"], "STUDENT")),
                       json={"user_ids": [ap["s1"]]}).status_code == 403


def test_teacher_cannot_approve_other_class(client, ap):
    gv = H(_tok(ap["gvcn"], "TEACHER"))
    assert client.post("/api/v1/s/1/users/login-approvals/approve", headers=gv, json={"user_ids": [ap["s3"]]}).status_code == 403
    assert client.post("/api/v1/s/1/users/login-approvals/approve-class", headers=gv, json={"class_id": ap["c2"]}).status_code == 403


def test_teacher_approves_student_then_login_works(client, ap):
    gv = H(_tok(ap["gvcn"], "TEACHER"))
    r = client.post("/api/v1/s/1/users/login-approvals/approve", headers=gv, json={"user_ids": [ap["s1"], ap["s3"]]})
    assert r.status_code == 200
    assert r.json()["approved_ids"] == [ap["s1"]] and r.json()["skipped_ids"] == [ap["s3"]]
    assert login(client, "ap_stu_1").status_code == 200
    assert login(client, "ap_stu_3").status_code == 403


def test_headmaster_approves_whole_class(client, ap, auth_header):
    r = client.post("/api/v1/s/1/users/login-approvals/approve-class", headers=auth_header, json={"class_id": ap["c2"]})
    assert r.status_code == 200 and r.json()["approved_count"] == 1
    assert login(client, "ap_stu_3").status_code == 200
    remaining = client.get("/api/v1/s/1/users/login-approvals", headers=auth_header).json()["pending"]
    assert ap["s3"] not in {p["user_id"] for p in remaining}


def test_approved_list_and_stats(client, ap, auth_header):
    # GVCN chỉ thấy lớp mình
    gv = H(_tok(ap["gvcn"], "TEACHER"))
    r = client.get("/api/v1/s/1/users/login-approvals/approved", headers=gv)
    assert r.status_code == 200, r.text
    d = r.json()
    assert {x["class_name"] for x in d["stats"]} == {"AP-10A1"}
    names = {x["user_id"]: x for x in d["approved"]}
    assert ap["s1"] in names and ap["old"] in names and ap["s3"] not in names
    assert names[ap["s1"]]["approved_via"] == "MANUAL"
    assert names[ap["old"]]["approved_via"] == "BEFORE_FEATURE"
    st = d["stats"][0]
    assert (st["students"], st["accounts"], st["approved"], st["pending"]) == (3, 3, 2, 1)
    assert client.get(f"/api/v1/s/1/users/login-approvals/approved?class_id={ap['c2']}", headers=gv).status_code == 403
    # Học sinh không xem được
    assert client.get("/api/v1/s/1/users/login-approvals/approved", headers=H(_tok(ap["old"], "STUDENT"))).status_code == 403
    # Admin lọc theo lớp
    r = client.get(f"/api/v1/s/1/users/login-approvals/approved?class_id={ap['c2']}", headers=auth_header)
    assert r.status_code == 200 and [x["user_id"] for x in r.json()["approved"]] == [ap["s3"]]
