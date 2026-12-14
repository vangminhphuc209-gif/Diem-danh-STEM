"""
tests/test_bgh_roles_emulation.py — 3 nâng cấp phân quyền Ban Giám Hiệu (changelog v5.2):
  1. Hiệu trưởng / Phó HT không được sửa, duyệt ảnh khuôn mặt học sinh.
  2. Phó Hiệu trưởng kế thừa quyền BGH nhưng không xóa trạm camera, không phân quyền cấp cao.
  3. Giám thị chấm điểm thi đua tuần → Hiệu trưởng ký duyệt → mới công bố.
"""
import pytest
from app.database import get_db
from app.core.security import create_access_token

YEAR, WEEK = 2026, 10


def _tok(uid, role, username):
    t = create_access_token({"user_id": uid, "username": username, "role": role, "school_id": 1})
    return {"Authorization": f"Bearer {t}"}


@pytest.fixture(scope="module")
def bgh():
    conn = get_db()
    names = ("bgh_ht", "bgh_pht", "bgh_gt", "bgh_gv", "bgh_hs", "bgh_gv2")
    try:
        conn.execute("DELETE FROM discipline_scores WHERE school_id=1 AND year=?", (YEAR,))
        conn.execute("DELETE FROM students WHERE student_code='HS-BGH-001'")
        conn.execute("DELETE FROM classes WHERE name='10BGH-TEST'")
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?' * len(names))})", names)
        ids = {}
        for uname, role in zip(names, ("HEADMASTER", "VICE_PRINCIPAL", "INSPECTOR", "TEACHER", "STUDENT", "TEACHER")):
            ids[uname] = conn.execute(
                "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) "
                "VALUES (1, ?, 'h', 's', ?, ?, 'ACTIVE')", (uname, f"Test {uname}", role)
            ).lastrowid
        cls = conn.execute(
            "INSERT INTO classes (school_id, name, grade_level, homeroom_teacher_id, academic_year, is_active) "
            "VALUES (1, '10BGH-TEST', 10, ?, '2025-2026', 1)", (ids["bgh_gv"],)
        ).lastrowid
        stu = conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, user_id, is_active, is_deleted) "
            "VALUES (1, ?, 'HS-BGH-001', 'Học sinh BGH', ?, 1, 0)", (cls, ids["bgh_hs"])
        ).lastrowid
        cam = conn.execute(
            "INSERT INTO camera_stations (school_id, name, location, secret_key) VALUES (1, 'Cam BGH test', 'Cổng', 'bgh-test-secret')"
        ).lastrowid
        conn.commit()
        yield {
            "class_id": cls, "student_id": stu, "camera_id": cam, "ids": ids,
            "ht": _tok(ids["bgh_ht"], "HEADMASTER", "bgh_ht"),
            "pht": _tok(ids["bgh_pht"], "VICE_PRINCIPAL", "bgh_pht"),
            "gt": _tok(ids["bgh_gt"], "INSPECTOR", "bgh_gt"),
            "gv": _tok(ids["bgh_gv"], "TEACHER", "bgh_gv"),
            "hs": _tok(ids["bgh_hs"], "STUDENT", "bgh_hs"),
        }
    finally:
        conn.execute("DELETE FROM discipline_scores WHERE school_id=1 AND year=?", (YEAR,))
        conn.execute("DELETE FROM camera_stations WHERE name='Cam BGH test'")
        conn.execute("DELETE FROM students WHERE student_code='HS-BGH-001'")
        conn.execute("DELETE FROM classes WHERE name='10BGH-TEST'")
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?' * len(names))})", names)
        conn.commit()
        conn.close()


# ── 1. Ảnh khuôn mặt ──────────────────────────────────────────────

@pytest.mark.parametrize("who", ["ht", "pht", "gt"])
def test_bgh_and_inspector_cannot_approve_or_write_face(client, bgh, who):
    sid = bgh["student_id"]
    r = client.put(f"/api/v1/s/1/students/{sid}/face-approval", json={"status": "APPROVED"}, headers=bgh[who])
    assert r.status_code == 403
    r = client.post(f"/api/v1/s/1/students/{sid}/avatar", json={"image_b64": "x"}, headers=bgh[who])
    assert r.status_code == 403
    r = client.post("/api/v1/auth/biometric/upload-samples",
                    json={"school_id": 1, "student_id": sid, "samples": []}, headers=bgh[who])
    assert r.status_code in (403, 422)


def test_homeroom_teacher_can_still_approve_face(client, bgh):
    r = client.put(f"/api/v1/s/1/students/{bgh['student_id']}/face-approval",
                   json={"status": "APPROVED"}, headers=bgh["gv"])
    assert r.status_code == 200


def test_vice_principal_cannot_erase_biometric(client, bgh):
    r = client.delete(f"/api/v1/s/1/compliance/biometric/{bgh['student_id']}", headers=bgh["pht"])
    assert r.status_code == 403


# ── 2. Phó Hiệu trưởng ────────────────────────────────────────────

def test_vice_principal_inherits_bgh_read_access(client, bgh):
    assert client.get("/api/v1/s/1/cameras", headers=bgh["pht"]).status_code == 200
    assert client.get("/api/v1/s/1/users", headers=bgh["pht"]).status_code == 200


def test_vice_principal_cannot_delete_camera_or_rotate_codes(client, bgh):
    r = client.delete(f"/api/v1/s/1/cameras/{bgh['camera_id']}", headers=bgh["pht"])
    assert r.status_code == 403
    assert "Hiệu trưởng" in r.json()["detail"]
    assert client.put("/api/v1/schools/1/config/codes", headers=bgh["pht"]).status_code == 403


def test_vice_principal_cannot_change_roles(client, bgh):
    gv2 = bgh["ids"]["bgh_gv2"]
    # Sửa thông tin cấp dưới: được
    r = client.put(f"/api/v1/s/1/users/{gv2}", json={"full_name": "Thầy Sửa Tên"}, headers=bgh["pht"])
    assert r.status_code == 200, r.text
    # Đổi vai trò: không được
    r = client.put(f"/api/v1/s/1/users/{gv2}", json={"role": "INSPECTOR"}, headers=bgh["pht"])
    assert r.status_code == 403
    # Không được sửa tài khoản Hiệu trưởng
    r = client.put(f"/api/v1/s/1/users/{bgh['ids']['bgh_ht']}", json={"full_name": "X Y"}, headers=bgh["pht"])
    assert r.status_code == 403


def test_headmaster_can_appoint_vice_principal_but_not_headmaster(client, bgh):
    gv2 = bgh["ids"]["bgh_gv2"]
    r = client.put(f"/api/v1/s/1/users/{gv2}", json={"role": "HEADMASTER"}, headers=bgh["ht"])
    assert r.status_code == 403
    r = client.put(f"/api/v1/s/1/users/{gv2}", json={"role": "VICE_PRINCIPAL"}, headers=bgh["ht"])
    assert r.status_code == 200, r.text
    r = client.put(f"/api/v1/s/1/users/{gv2}", json={"role": "TEACHER"}, headers=bgh["ht"])
    assert r.status_code == 200, r.text


# ── 3. Điểm thi đua ───────────────────────────────────────────────

def _put_score(client, bgh, who, total_parts=(90, 5, 3, 2)):
    a, u, d, b = total_parts
    return client.put(
        f"/api/v1/s/1/emulation/weeks/{YEAR}/{WEEK}/classes/{bgh['class_id']}",
        json={"attendance_score": a, "uniform_score": u, "discipline_score": d, "bonus_points": b,
              "inspector_notes": "Tuần ổn"},
        headers=bgh[who],
    )


def _my_class(resp, class_id):
    return next((c for c in resp.json()["classes"] if c["class_id"] == class_id), None)


def test_emulation_full_flow(client, bgh):
    base = f"/api/v1/s/1/emulation/weeks/{YEAR}/{WEEK}"
    cid = bgh["class_id"]

    # Chỉ Giám thị chấm
    assert _put_score(client, bgh, "gv").status_code == 403
    assert _put_score(client, bgh, "ht").status_code == 403
    r = _put_score(client, bgh, "gt")
    assert r.status_code == 200, r.text
    assert r.json()["score"]["total_points"] == 100
    assert r.json()["score"]["headmaster_approval"] == "PENDING"

    # Chưa duyệt → giáo viên / học sinh chưa thấy; Giám thị thấy kèm gợi ý
    assert _my_class(client.get(base, headers=bgh["gv"]), cid) is None
    assert client.get(f"/api/v1/s/1/classes/{cid}/scores", headers=bgh["hs"]).json() == []
    item = _my_class(client.get(base, headers=bgh["gt"]), cid)
    assert item["score"]["headmaster_approval"] == "PENDING" and "goi_y" in item

    # Phó HT không ký duyệt được
    assert client.post(f"{base}/approve", json={}, headers=bgh["pht"]).status_code == 403
    # Hiệu trưởng trả lại (bắt buộc lý do) → Giám thị sửa → chờ duyệt lại
    assert client.post(f"{base}/return", json={"note": ""}, headers=bgh["ht"]).status_code == 422
    r = client.post(f"{base}/return", json={"note": "Xem lại điểm cộng", "class_ids": [cid]}, headers=bgh["ht"])
    assert r.status_code == 200
    assert _put_score(client, bgh, "gt", (90, 5, 3, 0)).json()["score"]["headmaster_approval"] == "PENDING"

    # Hiệu trưởng ký duyệt
    r = client.post(f"{base}/approve", json={"class_ids": [cid]}, headers=bgh["ht"])
    assert r.status_code == 200 and r.json()["approved"] == 1

    # Đã công bố cho giáo viên / học sinh
    item = _my_class(client.get(base, headers=bgh["gv"]), cid)
    assert item and item["score"]["total_points"] == 98 and "goi_y" not in item
    scores = client.get(f"/api/v1/s/1/classes/{cid}/scores", headers=bgh["hs"]).json()
    assert len(scores) == 1 and scores[0]["approved_by"] == bgh["ids"]["bgh_ht"]

    # Đã khóa: Giám thị không sửa được nữa
    assert _put_score(client, bgh, "gt").status_code == 409
    # Không còn gì chờ duyệt
    assert client.post(f"{base}/approve", json={}, headers=bgh["ht"]).status_code == 409


def test_emulation_invalid_week(client, bgh):
    r = client.get(f"/api/v1/s/1/emulation/weeks/{YEAR}/60", headers=bgh["gt"])
    assert r.status_code == 422


# ── Mã mời: xem không làm đổi mã ─────────────────────────────────

def test_viewing_invite_codes_does_not_rotate(client, bgh):
    r1 = client.get("/api/v1/schools/1/config/codes", headers=bgh["ht"])
    r2 = client.get("/api/v1/schools/1/config/codes", headers=bgh["ht"])
    assert r1.status_code == 200 and r1.json() == r2.json()
    assert r1.json()["invite_codes"]["teacher"]
    # Phó HT / Giám thị không xem được mã mời
    assert client.get("/api/v1/schools/1/config/codes", headers=bgh["pht"]).status_code == 403
    assert client.get("/api/v1/schools/1/config/codes", headers=bgh["gt"]).status_code == 403
