"""
tests/test_backend_streaming_regressions.py — Gate 2 regression tests for backend & streaming probes.
"""
import uuid
from datetime import date, timedelta

from app.core.security import create_access_token
from app.database import get_db


def _cleanup_school(school_id: int) -> None:
    conn = get_db()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("DELETE FROM attendance_logs WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM discipline_scores WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM parent_student_links WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM security_alerts WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM students WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM classes WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM users WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM schools WHERE id=?", (school_id,))
        conn.commit()
    finally:
        conn.close()


def test_honor_handles_null_current_points_without_500(client):
    """Regression: NULL current_points in students must not raise TypeError in streak_leaders sort."""
    school_id = 9301
    uid = uuid.uuid4().hex[:6]
    _cleanup_school(school_id)
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO schools (id, school_code, name, status) VALUES (?, ?, 'Honor Null Pts', 'ACTIVE')",
            (school_id, f"honor-null-{uid}"),
        )
        cid = conn.execute(
            "INSERT INTO classes (school_id, name, grade_level, is_active) VALUES (?, '10N1', 10, 1)",
            (school_id,),
        ).lastrowid
        conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, current_points, is_active, is_deleted) "
            "VALUES (?, ?, 'HN-1', 'Null Points Student', NULL, 1, 0)",
            (school_id, cid),
        )
        conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, current_points, is_active, is_deleted) "
            "VALUES (?, ?, 'HN-2', 'Normal Student', 95, 1, 0)",
            (school_id, cid),
        )
        conn.commit()
    finally:
        conn.close()

    try:
        res = client.get(f"/api/v1/s/{school_id}/honor")
        assert res.status_code == 200, res.text
        data = res.json()["data"]
        assert len(data["streak_leaders"]) == 2
    finally:
        _cleanup_school(school_id)


def test_honor_class_rankings_zero_avg_points_and_soft_deleted_students(client):
    """
    Regression:
    1) Class with 0.0 average current_points must report score 0.0 (not fallback to 100).
    2) Soft-deleted students (is_deleted=1) must not affect class_rankings student_count or avg score.
    """
    school_id = 9302
    uid = uuid.uuid4().hex[:6]
    _cleanup_school(school_id)
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO schools (id, school_code, name, status) VALUES (?, ?, 'Honor Zero & SoftDel', 'ACTIVE')",
            (school_id, f"honor-zero-{uid}"),
        )
        c_zero = conn.execute(
            "INSERT INTO classes (school_id, name, grade_level, is_active) VALUES (?, '10Z1', 10, 1)",
            (school_id,),
        ).lastrowid
        c_del = conn.execute(
            "INSERT INTO classes (school_id, name, grade_level, is_active) VALUES (?, '10D1', 10, 1)",
            (school_id,),
        ).lastrowid

        conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, current_points, is_active, is_deleted) "
            "VALUES (?, ?, 'HZ-1', 'Zero Pts', 0, 1, 0)",
            (school_id, c_zero),
        )
        conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, current_points, is_active, is_deleted) "
            "VALUES (?, ?, 'HD-1', 'Active 100', 100, 1, 0)",
            (school_id, c_del),
        )
        conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, current_points, is_active, is_deleted) "
            "VALUES (?, ?, 'HD-2', 'Soft Deleted 0', 0, 1, 1)",
            (school_id, c_del),
        )
        conn.commit()
    finally:
        conn.close()

    try:
        res = client.get(f"/api/v1/s/{school_id}/honor")
        assert res.status_code == 200, res.text
        by_class = {c["class_name"]: c for c in res.json()["data"]["class_rankings"]}
        assert by_class["10Z1"]["score"] == 0.0, f"Expected 0.0 for zero-point class, got {by_class['10Z1']}"
        assert by_class["10D1"]["student_count"] == 1, f"Soft-deleted student leaked into count: {by_class['10D1']}"
        assert by_class["10D1"]["score"] == 100.0, f"Soft-deleted student skewed score: {by_class['10D1']}"
    finally:
        _cleanup_school(school_id)


def test_honor_streak_leaders_not_truncated_at_100_students(client):
    """Regression: Schools with >100 students must still surface the true top streak leaders."""
    school_id = 9303
    uid = uuid.uuid4().hex[:6]
    _cleanup_school(school_id)
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO schools (id, school_code, name, status) VALUES (?, ?, 'Honor >100', 'ACTIVE')",
            (school_id, f"honor-120-{uid}"),
        )
        cid = conn.execute(
            "INSERT INTO classes (school_id, name, grade_level, is_active) VALUES (?, '10L1', 10, 1)",
            (school_id,),
        ).lastrowid

        sids = []
        for i in range(120):
            sids.append(
                conn.execute(
                    "INSERT INTO students (school_id, class_id, student_code, full_name, current_points, is_active, is_deleted) "
                    "VALUES (?, ?, ?, ?, 100, 1, 0)",
                    (school_id, cid, f"HL-{i:03d}", f"Student {i}"),
                ).lastrowid
            )

        today = date.today()
        logs = [
            (sids[115], school_id, f"{(today - timedelta(days=d)).isoformat()} 07:00:00",
             (today - timedelta(days=d)).isoformat(), "ON_TIME", "OK", "PASSED")
            for d in range(10)
        ]
        conn.executemany(
            "INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, status, uniform_status, spoof_status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            logs,
        )
        conn.commit()
    finally:
        conn.close()

    try:
        res = client.get(f"/api/v1/s/{school_id}/honor")
        assert res.status_code == 200, res.text
        leaders = res.json()["data"]["streak_leaders"]
        codes = [x["student_code"] for x in leaders]
        assert "HL-115" in codes, f"10-day streak student #115 was omitted from streak_leaders: {leaders}"
    finally:
        _cleanup_school(school_id)


def test_notifications_resolves_user_id_from_sub_claim(client):
    """Regression: JWT with `sub` (without redundant `user_id`) must still resolve STUDENT notifications."""
    school_id = 9304
    uid = uuid.uuid4().hex[:6]
    _cleanup_school(school_id)
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO schools (id, school_code, name, status) VALUES (?, ?, 'Notif Sub Claim', 'ACTIVE')",
            (school_id, f"notif-sub-{uid}"),
        )
        u_id = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, login_approved) "
            "VALUES (?, ?, 'h', 's', 'Sub Student', 'STUDENT', 'ACTIVE', 1)",
            (school_id, f"sub_stu_{uid}"),
        ).lastrowid
        stu_id = conn.execute(
            "INSERT INTO students (user_id, school_id, student_code, full_name, is_active, is_deleted) "
            "VALUES (?, ?, ?, 'Sub Student', 1, 0)",
            (u_id, school_id, f"SUB-{uid}"),
        ).lastrowid
        today_str = date.today().isoformat()
        conn.execute(
            "INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, status, uniform_status) "
            "VALUES (?, ?, ?, ?, 'LATE', 'VIOLATION')",
            (stu_id, school_id, f"{today_str} 07:35:00", today_str),
        )
        conn.commit()
    finally:
        conn.close()

    try:
        tok = create_access_token({"sub": str(u_id), "school_id": school_id, "role": "STUDENT"})
        res = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {tok}"})
        assert res.status_code == 200, res.text
        items = res.json()["data"]
        assert len(items) >= 1, "Expected STUDENT notification when JWT carries `sub` without `user_id`"
    finally:
        _cleanup_school(school_id)
