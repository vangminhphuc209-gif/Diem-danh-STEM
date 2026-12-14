"""
tests/test_trends.py — Phân tích xu hướng vi phạm (thống kê, quyền truy cập, AI dự phòng).
"""
from datetime import date, timedelta

import pytest

from app.core.security import create_access_token
from app.database import get_db
from app.services import trend_analysis_service as svc

CODES = ("HS-TRD-001", "HS-TRD-002", "HS-TRD-003")


def _recent_weekday(weekday: int, weeks_ago: int) -> date:
    """Ngày có thứ = weekday (0 = Thứ Hai), cách đây `weeks_ago` tuần."""
    today = date.today()
    d = today - timedelta(days=(today.weekday() - weekday) % 7)
    return d - timedelta(weeks=weeks_ago)


def _log(conn, student_id, d: date, status="ON_TIME", uniform="OK", late_minutes=0, direction="IN"):
    conn.execute(
        """INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, direction, status,
                                        uniform_status, late_minutes)
           VALUES (?, 1, ?, ?, ?, ?, ?, ?)""",
        (student_id, f"{d.isoformat()} 07:10:00", d.isoformat(), direction, status, uniform, late_minutes),
    )


@pytest.fixture(scope="module")
def trend_setup():
    conn = get_db()
    try:
        conn.execute(f"DELETE FROM attendance_logs WHERE student_id IN (SELECT id FROM students WHERE student_code IN {CODES})")
        conn.execute("DELETE FROM parent_student_links WHERE student_id IN (SELECT id FROM students WHERE student_code IN (?,?,?))", CODES)
        conn.execute("DELETE FROM students WHERE student_code IN (?,?,?)", CODES)
        conn.execute("DELETE FROM classes WHERE name IN ('11T1-TRD', '11T2-TRD')")
        conn.execute("DELETE FROM users WHERE username IN ('gv_trend', 'gv_trend_other', 'ph_trend')")

        gv = conn.execute("INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) "
                          "VALUES (1,'gv_trend','h','s','Cô Xu Hướng','TEACHER','ACTIVE')").lastrowid
        gv2 = conn.execute("INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) "
                           "VALUES (1,'gv_trend_other','h','s','Thầy Khác','TEACHER','ACTIVE')").lastrowid
        ph = conn.execute("INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) "
                          "VALUES (1,'ph_trend','h','s','Phụ huynh A','PARENT','ACTIVE')").lastrowid
        c1 = conn.execute("INSERT INTO classes (school_id, name, homeroom_teacher_id, is_active) VALUES (1,'11T1-TRD',?,1)", (gv,)).lastrowid
        c2 = conn.execute("INSERT INTO classes (school_id, name, homeroom_teacher_id, is_active) VALUES (1,'11T2-TRD',?,1)", (gv2,)).lastrowid

        def student(code, name, cls):
            return conn.execute(
                "INSERT INTO students (school_id, class_id, student_code, full_name, is_active, is_deleted) VALUES (1,?,?,?,1,0)",
                (cls, code, name),
            ).lastrowid

        s_bad = student(CODES[0], "Học Sinh Hay Trễ", c1)
        s_good = student(CODES[1], "Học Sinh Ngoan", c1)
        s_other = student(CODES[2], "Học Sinh Lớp Khác", c2)
        conn.execute("INSERT INTO parent_student_links (parent_user_id, student_id, school_id, verified_status) VALUES (?,?,1,'VERIFIED')", (ph, s_bad))

        # s_bad: trễ vào Thứ Hai 4 tuần gần nhất, số phút tăng dần; 1 lần vi phạm đồng phục;
        #        1 ngày vắng có phép (không tính vi phạm)
        for i, mins in zip(range(3, -1, -1), (3, 6, 12, 20)):
            _log(conn, s_bad, _recent_weekday(0, i), status="LATE", late_minutes=mins)
        _log(conn, s_bad, _recent_weekday(2, 1), uniform="VIOLATION")
        _log(conn, s_bad, _recent_weekday(3, 1), status="EXCUSED")
        # s_good: luôn đúng giờ
        for i in range(4):
            _log(conn, s_good, _recent_weekday(1, i))
        # s_other: vi phạm nhiều nhưng thuộc lớp khác
        for i in range(4):
            _log(conn, s_other, _recent_weekday(4, i), status="LATE", late_minutes=10)
        conn.commit()
    finally:
        conn.close()

    def tok(uid, role, username):
        return {"Authorization": "Bearer " + create_access_token({
            "sub": str(uid), "user_id": uid, "school_id": 1, "role": role, "username": username, "full_name": username,
        })}

    return {
        "s_bad": s_bad, "s_good": s_good, "s_other": s_other,
        "gv": tok(gv, "TEACHER", "gv_trend"),
        "ph": tok(ph, "PARENT", "ph_trend"),
        "c2": c2,
    }


def test_student_trend_stats_and_patterns(client, trend_setup):
    res = client.get(f"/api/v1/s/1/trends/students/{trend_setup['s_bad']}?days=60", headers=trend_setup["gv"])
    assert res.status_code == 200, res.text
    data = res.json()
    c = data["stats"]["counts"]
    assert c["late"] == 4
    assert c["uniform_violation"] == 1
    assert c["excused"] == 1
    assert c["absent_unexcused"] == 0
    assert c["violation_days"] == 5
    assert data["stats"]["late_by_weekday"] == {"Thứ Hai": 4}
    codes = {p["code"] for p in data["patterns"]}
    assert "LATE_WEEKDAY_FOCUS" in codes
    assert "LATER_AND_LATER" in codes
    assert data["risk_level"] in ("MEDIUM", "HIGH")
    assert "ai_insight" not in data


def test_ai_insight_falls_back_without_key(client, trend_setup, monkeypatch):
    monkeypatch.setattr(svc, "GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = client.get(f"/api/v1/s/1/trends/students/{trend_setup['s_bad']}?ai=true", headers=trend_setup["gv"])
    assert res.status_code == 200
    ai = res.json()["ai_insight"]
    assert ai["source"] == "rule_based"
    assert ai["audience"] == "TEACHER"
    assert ai["recommendations"]
    assert ai["parent_message_draft"]


def test_ai_prompt_is_anonymized_and_parsed(client, trend_setup, monkeypatch):
    captured = {}

    def fake_gemini(prompt):
        captured["prompt"] = prompt
        return {"source": "gemini", "summary": "ok", "possible_causes": [], "recommendations": [], "parent_message_draft": ""}

    monkeypatch.setattr(svc, "GEMINI_API_KEY", "fake-key")
    monkeypatch.setattr(svc, "_call_gemini", fake_gemini)
    svc._cache.clear()
    res = client.get(f"/api/v1/s/1/trends/students/{trend_setup['s_bad']}?ai=true", headers=trend_setup["ph"])
    assert res.status_code == 200
    ai = res.json()["ai_insight"]
    assert ai["source"] == "gemini"
    assert ai["audience"] == "PARENT"
    assert "Học Sinh Hay Trễ" not in captured["prompt"]
    assert CODES[0] not in captured["prompt"]
    assert "phụ huynh" in captured["prompt"]


def test_parent_cannot_view_other_student(client, trend_setup):
    res = client.get(f"/api/v1/s/1/trends/students/{trend_setup['s_good']}", headers=trend_setup["ph"])
    assert res.status_code == 403


def test_repeat_violators_scoped_to_homeroom(client, trend_setup, auth_header):
    res = client.get("/api/v1/s/1/trends/repeat-violators?days=60&min_violation_days=3", headers=trend_setup["gv"])
    assert res.status_code == 200
    ids = [s["student_id"] for s in res.json()["students"]]
    assert trend_setup["s_bad"] in ids
    assert trend_setup["s_good"] not in ids
    assert trend_setup["s_other"] not in ids

    forbidden = client.get(f"/api/v1/s/1/trends/repeat-violators?class_id={trend_setup['c2']}", headers=trend_setup["gv"])
    assert forbidden.status_code == 403

    # Admin thấy toàn trường
    res_all = client.get("/api/v1/s/1/trends/repeat-violators?days=60&min_violation_days=3", headers=auth_header)
    all_ids = [s["student_id"] for s in res_all.json()["students"]]
    assert trend_setup["s_other"] in all_ids


def test_student_views_own_trends(client, trend_setup):
    conn = get_db()
    try:
        conn.execute("DELETE FROM users WHERE username='hs_trend'")
        uid = conn.execute("INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) "
                           "VALUES (1,'hs_trend','h','s','HS','STUDENT','ACTIVE')").lastrowid
        conn.execute("UPDATE students SET user_id=? WHERE id=?", (uid, trend_setup["s_bad"]))
        conn.commit()
    finally:
        conn.close()
    hdr = {"Authorization": "Bearer " + create_access_token({
        "sub": str(uid), "user_id": uid, "school_id": 1, "role": "STUDENT", "username": "hs_trend", "full_name": "HS",
    })}
    res = client.get("/api/v1/s/1/trends/me?ai=true", headers=hdr)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["student"]["id"] == trend_setup["s_bad"]
    assert data["ai_insight"]["audience"] == "STUDENT"
    assert client.get("/api/v1/s/1/trends/me", headers=trend_setup["gv"]).status_code == 403


def test_parent_cannot_list_repeat_violators(client, trend_setup):
    res = client.get("/api/v1/s/1/trends/repeat-violators", headers=trend_setup["ph"])
    assert res.status_code == 403
