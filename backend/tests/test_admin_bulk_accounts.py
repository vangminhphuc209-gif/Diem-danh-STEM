"""
tests/test_admin_bulk_accounts.py — Admin delete-all users & Grade 10 account table generation
"""
import uuid

from app.core.security import generate_salt, hash_password
from app.database import get_db


def _setup_isolated_school():
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO schools (school_code, name, status) VALUES (?, ?, 'ACTIVE')",
            (f"sch-{uuid.uuid4().hex[:6]}", "Trường Test Khối 10"),
        )
        school_id = cur.lastrowid

        cur_c10 = conn.execute(
            "INSERT INTO classes (school_id, name, grade_level, is_active) VALUES (?, '10A1', 10, 1)",
            (school_id,),
        )
        c10_id = cur_c10.lastrowid

        cur_c11 = conn.execute(
            "INSERT INTO classes (school_id, name, grade_level, is_active) VALUES (?, '11B1', 11, 1)",
            (school_id,),
        )
        c11_id = cur_c11.lastrowid

        salt = generate_salt()
        pw = hash_password("Password123!", salt)
        cur_hm = conn.execute(
            """INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status)
               VALUES (?, ?, ?, ?, 'Hiệu Trưởng Test', 'HEADMASTER', 'ACTIVE')""",
            (school_id, f"hm_{uuid.uuid4().hex[:6]}", pw, salt),
        )
        hm_id = cur_hm.lastrowid

        cur_tea = conn.execute(
            """INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status)
               VALUES (?, ?, ?, ?, 'Giáo Viên Test', 'TEACHER', 'ACTIVE')""",
            (school_id, f"tea_{uuid.uuid4().hex[:6]}", pw, salt),
        )
        tea_id = cur_tea.lastrowid

        s10_code = f"HS10-{uuid.uuid4().hex[:4].upper()}"
        s10_2_code = f"HS10-{uuid.uuid4().hex[:4].upper()}"
        s11_code = f"HS11-{uuid.uuid4().hex[:4].upper()}"

        conn.execute(
            """INSERT INTO students (school_id, class_id, student_code, full_name, qr_token, is_active, is_deleted)
               VALUES (?, ?, ?, 'Nguyễn Văn Lớp 10A', ?, 1, 0)""",
            (school_id, c10_id, s10_code, f"QR-{s10_code}"),
        )
        conn.execute(
            """INSERT INTO students (school_id, class_id, student_code, full_name, qr_token, is_active, is_deleted)
               VALUES (?, ?, ?, 'Trần Thị Lớp 10B', ?, 1, 0)""",
            (school_id, c10_id, s10_2_code, f"QR-{s10_2_code}"),
        )
        conn.execute(
            """INSERT INTO students (school_id, class_id, student_code, full_name, qr_token, is_active, is_deleted)
               VALUES (?, ?, ?, 'Lê Văn Lớp 11', ?, 1, 0)""",
            (school_id, c11_id, s11_code, f"QR-{s11_code}"),
        )
        conn.commit()
        return {
            "school_id": school_id,
            "hm_id": hm_id,
            "tea_id": tea_id,
            "s10_codes": [s10_code, s10_2_code],
            "s11_code": s11_code,
        }
    finally:
        conn.close()


def test_only_admin_can_delete_all_users_and_generate_grade10_accounts(client, auth_header):
    info = _setup_isolated_school()
    sid = info["school_id"]

    # Headmaster cannot call delete-all
    conn = get_db()
    hm_row = conn.execute("SELECT username FROM users WHERE id=?", (info["hm_id"],)).fetchone()
    conn.close()
    hm_login = client.post("/api/v1/auth/login", json={
        "school_id": sid,
        "username_or_phone": hm_row["username"],
        "password": "Password123!",
    })
    assert hm_login.status_code == 200
    hm_headers = {"Authorization": f"Bearer {hm_login.json()['access_token']}"}

    res_hm_del = client.post(f"/api/v1/s/{sid}/users/delete-all", json={"confirm": True}, headers=hm_headers)
    assert res_hm_del.status_code == 403

    # Admin deletes all non-admin users in that school
    res_del = client.post(f"/api/v1/s/{sid}/users/delete-all", json={"confirm": True}, headers=auth_header)
    assert res_del.status_code == 200, res_del.text
    assert res_del.json()["deleted_count"] == 2

    # Admin can still access /me
    res_me = client.get("/api/v1/auth/me", headers=auth_header)
    assert res_me.status_code == 200

    # Generate Grade 10 account table
    res_gen = client.post(
        f"/api/v1/s/{sid}/users/generate-grade-accounts",
        json={"grade_level": 10, "reset_existing_passwords": False},
        headers=auth_header,
    )
    assert res_gen.status_code == 200, res_gen.text
    data = res_gen.json()
    assert data["total_students"] == 2
    assert data["created_count"] == 2
    assert len(data["accounts"]) == 2
    codes_in_table = {a["student_code"] for a in data["accounts"]}
    assert codes_in_table == set(info["s10_codes"])
    assert info["s11_code"] not in codes_in_table

    # Verify generated credentials actually work for login
    first_acc = data["accounts"][0]
    creds = {"school_id": sid, "username_or_phone": first_acc["username"], "password": first_acc["password"]}
    # Lần đầu đăng nhập: chờ duyệt
    pending = client.post("/api/v1/auth/login", json=creds)
    assert pending.status_code == 403, pending.text
    assert pending.json()["detail"]["code"] == "PENDING_LOGIN_APPROVAL"
    approvals = client.get(f"/api/v1/s/{sid}/users/login-approvals", headers=auth_header)
    assert approvals.status_code == 200, approvals.text
    uid_pending = [p["user_id"] for p in approvals.json()["pending"] if p["username"] == first_acc["username"]]
    assert uid_pending, approvals.text
    ok = client.post(f"/api/v1/s/{sid}/users/login-approvals/approve", headers=auth_header, json={"user_ids": uid_pending})
    assert ok.status_code == 200, ok.text
    login_stu = client.post("/api/v1/auth/login", json=creds)
    assert login_stu.status_code == 200, login_stu.text
    assert login_stu.json()["user"]["role"] == "STUDENT"

    # Re-running without reset keeps existing passwords
    res_gen2 = client.post(
        f"/api/v1/s/{sid}/users/generate-grade-accounts",
        json={"grade_level": 10, "reset_existing_passwords": False},
        headers=auth_header,
    )
    assert res_gen2.status_code == 200
    assert res_gen2.json()["existing_count"] == 2
    assert res_gen2.json()["created_count"] == 0
