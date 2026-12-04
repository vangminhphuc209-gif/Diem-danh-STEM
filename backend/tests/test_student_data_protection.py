"""
tests/test_student_data_protection.py — Bảo vệ dữ liệu cá nhân & sinh trắc học của học sinh.

Kiểm tra:
  - Ảnh khuôn mặt / ảnh bằng chứng trong /uploads không xem được khi chưa đăng nhập,
    học sinh chỉ xem ảnh của mình, phụ huynh chỉ xem ảnh của con, cán bộ trường xem được,
    trạm camera xem được bằng secret_key.
  - Cookie HttpOnly access_token được đặt để thẻ <img> hoạt động.
  - Học sinh / phụ huynh không đọc được hồ sơ học sinh khác, không lấy được embeddings.
  - Phụ huynh không ghi đè được ảnh khuôn mặt của học sinh.
  - session-init sinh trắc học yêu cầu đăng nhập.
  - Reset mật khẩu yêu cầu mật khẩu mạnh.
"""
import shutil
import pytest

from app.config import UPLOAD_DIR
from app.database import get_db
from app.core.security import generate_salt, hash_password, create_access_token

CODE_A, CODE_B = "TESTSEC01", "TESTSEC02"
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 400


def _tok(uid, role, school_id=1, **extra):
    return create_access_token({"sub": str(uid), "user_id": uid, "school_id": school_id,
                                "role": role, "username": f"u{uid}", "full_name": "T", **extra})


@pytest.fixture(scope="module")
def sec():
    conn = get_db()
    salt = generate_salt(); pw = hash_password("Secure@2026", salt)
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("DELETE FROM parent_student_links WHERE student_id IN (SELECT id FROM students WHERE student_code IN (?,?))", (CODE_A, CODE_B))
        conn.execute("DELETE FROM students WHERE student_code IN (?,?)", (CODE_A, CODE_B))
        conn.execute("DELETE FROM users WHERE username IN ('sec_stu_a','sec_stu_b','sec_parent','sec_teacher','sec_other_teacher')")
        conn.execute("DELETE FROM camera_stations WHERE secret_key='SEC-CAM-KEY-TEST'")
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, province_city, status) VALUES (2, 'sec-school-2', 'Trường khác', 'HN', 'ACTIVE')")

        def user(username, role, school=1):
            return conn.execute("INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (?,?,?,?,?,?, 'ACTIVE')",
                                (school, username, pw, salt, username, role)).lastrowid
        ua, ub = user("sec_stu_a", "STUDENT"), user("sec_stu_b", "STUDENT")
        up, ut = user("sec_parent", "PARENT"), user("sec_teacher", "TEACHER")
        uo = user("sec_other_teacher", "TEACHER", school=2)
        sa = conn.execute("INSERT INTO students (user_id, school_id, student_code, full_name, qr_token, is_active, is_deleted) VALUES (?,1,?,?,?,1,0)",
                          (ua, CODE_A, "HS A", "QR-SECA")).lastrowid
        sb = conn.execute("INSERT INTO students (user_id, school_id, student_code, full_name, qr_token, is_active, is_deleted) VALUES (?,1,?,?,?,1,0)",
                          (ub, CODE_B, "HS B", "QR-SECB")).lastrowid
        conn.execute("INSERT INTO parent_student_links (parent_user_id, student_id, school_id, relation_name, verified_status) VALUES (?,?,1,'Mẹ','VERIFIED')", (up, sa))
        cam = conn.execute("INSERT INTO camera_stations (school_id, name, secret_key) VALUES (1, 'Cam test', 'SEC-CAM-KEY-TEST')").lastrowid
        conn.commit()
    finally:
        conn.close()

    faces = UPLOAD_DIR / "faces"
    files = [faces / f"{CODE_A}.jpg", faces / f"{CODE_B}.jpg", faces / "1" / CODE_A / "sample_0_center.jpg",
             UPLOAD_DIR / "proofs" / f"attendance_1_{sa}_2026-12-04_1.jpg",
             UPLOAD_DIR / "proofs" / f"attendance_1_{sb}_2026-12-04_1.jpg"]
    for f in files:
        f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(JPEG)

    yield dict(ua=ua, ub=ub, up=up, ut=ut, uo=uo, sa=sa, sb=sb, cam=cam,
               t_a=_tok(ua, "STUDENT", student_code=CODE_A), t_b=_tok(ub, "STUDENT", student_code=CODE_B),
               t_p=_tok(up, "PARENT"), t_t=_tok(ut, "TEACHER"), t_o=_tok(uo, "TEACHER", school_id=2))

    for f in files:
        f.unlink(missing_ok=True)
    shutil.rmtree(faces / "1" / CODE_A, ignore_errors=True)
    conn = get_db()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("DELETE FROM student_face_samples WHERE student_id IN (?,?)", (sa, sb))
        conn.execute("DELETE FROM parent_student_links WHERE student_id IN (?,?)", (sa, sb))
        conn.execute("DELETE FROM students WHERE id IN (?,?)", (sa, sb))
        conn.execute("DELETE FROM users WHERE id IN (?,?,?,?,?)", (ua, ub, up, ut, uo))
        conn.execute("DELETE FROM camera_stations WHERE id=?", (cam,))
        conn.commit()
    finally:
        conn.close()


def H(t):
    return {"Authorization": f"Bearer {t}"}


# ── Ảnh trong /uploads ────────────────────────────────────────────────
def test_face_photo_requires_login(client, sec):
    assert client.get(f"/uploads/faces/{CODE_A}.jpg").status_code == 401
    assert client.get(f"/uploads/faces/1/{CODE_A}/sample_0_center.jpg").status_code == 401
    assert client.get(f"/uploads/proofs/attendance_1_{sec['sa']}_2026-12-04_1.jpg").status_code == 401


def test_student_sees_only_own_face(client, sec):
    assert client.get(f"/uploads/faces/{CODE_A}.jpg", headers=H(sec["t_a"])).status_code == 200
    assert client.get(f"/uploads/faces/1/{CODE_A}/sample_0_center.jpg", headers=H(sec["t_a"])).status_code == 200
    assert client.get(f"/uploads/faces/{CODE_B}.jpg", headers=H(sec["t_a"])).status_code == 403
    assert client.get(f"/uploads/proofs/attendance_1_{sec['sa']}_2026-12-04_1.jpg", headers=H(sec["t_a"])).status_code == 200
    assert client.get(f"/uploads/proofs/attendance_1_{sec['sb']}_2026-12-04_1.jpg", headers=H(sec["t_a"])).status_code == 403


def test_parent_sees_only_linked_child(client, sec):
    assert client.get(f"/uploads/faces/{CODE_A}.jpg", headers=H(sec["t_p"])).status_code == 200
    assert client.get(f"/uploads/faces/{CODE_B}.jpg", headers=H(sec["t_p"])).status_code == 403


def test_staff_same_school_only(client, sec):
    assert client.get(f"/uploads/faces/{CODE_B}.jpg", headers=H(sec["t_t"])).status_code == 200
    assert client.get(f"/uploads/faces/1/{CODE_A}/sample_0_center.jpg", headers=H(sec["t_o"])).status_code == 403
    assert client.get(f"/uploads/proofs/attendance_1_{sec['sa']}_2026-12-04_1.jpg", headers=H(sec["t_o"])).status_code == 403


def test_camera_station_secret(client, sec):
    ok = client.get(f"/uploads/faces/{CODE_A}.jpg", params={"school_id": 1, "camera_id": sec["cam"], "secret_key": "SEC-CAM-KEY-TEST"})
    assert ok.status_code == 200
    bad = client.get(f"/uploads/faces/{CODE_A}.jpg", params={"school_id": 1, "camera_id": sec["cam"], "secret_key": "WRONG"})
    assert bad.status_code == 401
    # Secret đúng nhưng không được dùng để xem ảnh bằng chứng
    assert client.get(f"/uploads/proofs/attendance_1_{sec['sa']}_2026-12-04_1.jpg",
                      params={"school_id": 1, "camera_id": sec["cam"], "secret_key": "SEC-CAM-KEY-TEST"}).status_code == 401


def test_httponly_cookie_lets_img_tags_load(client, sec):
    client.cookies.clear()
    r = client.get("/api/v1/auth/me", headers=H(sec["t_a"]))
    assert r.status_code == 200
    set_cookie = r.headers.get("set-cookie", "")
    assert "access_token=" in set_cookie and "HttpOnly" in set_cookie and "Path=/uploads" in set_cookie
    # Thẻ <img> không gửi header Authorization — chỉ có cookie
    assert client.get(f"/uploads/faces/{CODE_A}.jpg").status_code == 200
    assert client.get(f"/uploads/faces/{CODE_B}.jpg").status_code == 403
    client.cookies.clear()


def test_path_traversal_still_blocked(client, sec):
    assert client.get("/uploads/../app/config.py", headers=H(sec["t_t"])).status_code == 404


# ── Hồ sơ học sinh qua API ────────────────────────────────────────────
def test_student_cannot_read_other_student_profile(client, sec):
    assert client.get(f"/api/v1/s/1/students/{sec['sa']}", headers=H(sec["t_a"])).status_code == 200
    r = client.get(f"/api/v1/s/1/students/{sec['sb']}", headers=H(sec["t_a"]))
    assert r.status_code == 403
    assert "QR-SECB" not in r.text
    assert client.get(f"/api/v1/s/1/students/by-code/{CODE_B}", headers=H(sec["t_a"])).status_code == 403
    assert client.get(f"/api/v1/s/1/students/by-code/{CODE_A}", headers=H(sec["t_a"])).status_code == 200


def test_parent_reads_only_linked_child_profile(client, sec):
    assert client.get(f"/api/v1/s/1/students/{sec['sa']}", headers=H(sec["t_p"])).status_code == 200
    assert client.get(f"/api/v1/s/1/students/{sec['sb']}", headers=H(sec["t_p"])).status_code == 403


def test_teacher_reads_any_profile_in_school(client, sec):
    assert client.get(f"/api/v1/s/1/students/{sec['sb']}", headers=H(sec["t_t"])).status_code == 200


def test_embeddings_staff_only(client, sec):
    assert client.get("/api/v1/s/1/students/embeddings", headers=H(sec["t_a"])).status_code == 403
    assert client.get("/api/v1/s/1/students/embeddings", headers=H(sec["t_p"])).status_code == 403


def test_parent_cannot_overwrite_student_face(client, sec):
    img = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP8="
    r = client.post(f"/api/v1/s/1/students/{sec['sb']}/avatar", headers=H(sec["t_p"]), json={"image_b64": img})
    assert r.status_code == 403
    r = client.post(f"/api/v1/s/1/students/{sec['sb']}/face-enroll", headers=H(sec["t_p"]), json={"front_image_b64": img})
    assert r.status_code == 403
    r = client.post(f"/api/v1/s/1/students/{sec['sb']}/avatar", headers=H(sec["t_a"]), json={"image_b64": img})
    assert r.status_code == 403


def test_parent_cannot_upload_biometric_samples(client, sec):
    body = {"school_id": 1, "student_id": sec["sb"], "student_code": CODE_B,
            "samples": [{"sample_index": 0, "angle_type": "CENTER", "image_base64": "data:image/jpeg;base64,/9j/4AAQ"}]}
    assert client.post("/api/v1/auth/biometric/upload-samples", headers=H(sec["t_p"]), json=body).status_code == 403


def test_biometric_session_init_requires_login(client, sec):
    body = {"school_id": 1, "student_id": sec["sb"]}
    assert client.post("/api/v1/auth/biometric/session-init", json=body).status_code == 401
    r = client.post("/api/v1/auth/biometric/session-init", headers=H(sec["t_o"]), json=body)
    assert r.status_code == 403  # cán bộ trường khác


# ── Reset mật khẩu ───────────────────────────────────────────────────
def test_reset_password_requires_strong_password(client, sec, auth_header):
    url = f"/api/v1/s/1/users/{sec['ub']}/reset-password"
    assert client.post(url, headers=auth_header, json={"new_password": "123456"}).status_code == 400
    assert client.post(url, headers=auth_header, json={"new_password": "abcdefgh"}).status_code == 400
    assert client.post(url, headers=auth_header, json={"new_password": "Stem@abc12345"}).status_code == 200
