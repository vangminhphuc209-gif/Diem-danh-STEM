"""
tests/test_assistant_multischool.py — Trợ lý AI khi nhiều trường cùng dùng nền tảng.
Mỗi trường chỉ thấy nội quy/giới thiệu của trường mình; người đang chờ duyệt
hoặc chưa có trường chỉ được trợ lý chung (không có thông tin trường nào).
"""
import pytest

from app.core.security import create_access_token
from app.database import get_db
from app.services import assistant_service as svc

CODE_B = "thpt-test-b-ast"
USERS = ("gv_b_ast", "ph_b_pending_ast", "hs_noschool_ast", "gv_a_ast")
INTRO_A = "Trường A thành lập năm 1975, chuyên Toán."
INTRO_B = "Trường B có khu nội trú 500 chỗ, nằm ven suối."


def _hdr(uid, role, school_id, username):
    return {"Authorization": "Bearer " + create_access_token({
        "sub": str(uid), "user_id": uid, "school_id": school_id, "role": role, "username": username, "full_name": username,
    })}


def _cleanup(conn):
    conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?' * len(USERS))})", USERS)
    row = conn.execute("SELECT id FROM schools WHERE school_code=?", (CODE_B,)).fetchone()
    if row:
        conn.execute("DELETE FROM school_knowledge WHERE school_id=?", (row["id"],))
        conn.execute("DELETE FROM assistant_logs WHERE school_id=?", (row["id"],))
        conn.execute("DELETE FROM users WHERE school_id=?", (row["id"],))
        conn.execute("DELETE FROM schools WHERE id=?", (row["id"],))


@pytest.fixture(scope="module")
def ms():
    conn = get_db()
    try:
        _cleanup(conn)
        b = conn.execute(
            "INSERT INTO schools (school_code, name, province_city, status, rules_config) VALUES (?,?,?,?,?)",
            (CODE_B, "Trường THPT Thử Nghiệm B", "Lai Châu", "ACTIVE",
             '{"morning_enabled": true, "morning_name": "Ca sáng B", "morning_on_time": "06:50"}'),
        ).lastrowid

        def user(username, role, school_id, verified="VERIFIED"):
            return conn.execute(
                "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, verified_status) "
                "VALUES (?,?,?,?,?,?,'ACTIVE',?)",
                (school_id, username, "h", "s", username, role, verified),
            ).lastrowid

        gv_b = user("gv_b_ast", "TEACHER", b)
        ph_pending = user("ph_b_pending_ast", "PARENT", b, "PENDING_REVIEW")
        hs_none = user("hs_noschool_ast", "STUDENT", None, "UNVERIFIED")
        gv_a = user("gv_a_ast", "TEACHER", 1)
        svc.save_knowledge(conn, 1, None, INTRO_A, "Nội quy A: cấm điện thoại.", "")
        svc.save_knowledge(conn, b, None, INTRO_B, "Nội quy B: mặc áo dân tộc thứ Hai.", "")
        conn.commit()
    finally:
        conn.close()
    yield {
        "b": b,
        "gv_b": _hdr(gv_b, "TEACHER", b, "gv_b_ast"),
        "ph_pending": _hdr(ph_pending, "PARENT", b, "ph_b_pending_ast"),
        "hs_none": _hdr(hs_none, "STUDENT", None, "hs_noschool_ast"),
        "gv_a": _hdr(gv_a, "TEACHER", 1, "gv_a_ast"),
    }
    conn = get_db()
    try:
        _cleanup(conn)
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def no_ai(monkeypatch):
    monkeypatch.setattr(svc, "GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture
def fake_ai(monkeypatch):
    calls = []

    def fake(system_prompt, history, question):
        calls.append(system_prompt)
        return "ok"

    monkeypatch.setattr(svc, "GEMINI_API_KEY", "fake-key")
    monkeypatch.setattr(svc, "_call_gemini", fake)
    return calls


def test_each_school_gets_only_its_own_info(client, ms, no_ai):
    ans_b = client.post(f"/api/v1/s/{ms['b']}/assistant/chat", json={"message": "Giới thiệu về trường"}, headers=ms["gv_b"]).json()["answer"]
    assert "ven suối" in ans_b and "1975" not in ans_b
    ans_a = client.post("/api/v1/s/1/assistant/chat", json={"message": "Giới thiệu về trường"}, headers=ms["gv_a"]).json()["answer"]
    assert "1975" in ans_a and "ven suối" not in ans_a
    sched_b = client.post(f"/api/v1/s/{ms['b']}/assistant/chat", json={"message": "Giờ vào lớp là mấy giờ?"}, headers=ms["gv_b"]).json()["answer"]
    assert "06:50" in sched_b


def test_cannot_ask_another_schools_assistant(client, ms, no_ai):
    assert client.post(f"/api/v1/s/{ms['b']}/assistant/chat", json={"message": "Nội quy?"}, headers=ms["gv_a"]).status_code == 403
    assert client.get(f"/api/v1/s/{ms['b']}/assistant/knowledge", headers=ms["gv_a"]).status_code == 403


def test_pending_member_cannot_see_school_info(client, ms, no_ai):
    # Token có school_id của trường B nhưng CSDL còn PENDING_REVIEW → bị chặn
    res = client.post(f"/api/v1/s/{ms['b']}/assistant/chat", json={"message": "Giới thiệu về trường"}, headers=ms["ph_pending"])
    assert res.status_code == 403
    assert "chờ" in res.json()["detail"]
    assert client.get(f"/api/v1/s/{ms['b']}/assistant/knowledge", headers=ms["ph_pending"]).status_code == 403

    ctx = client.get("/api/v1/assistant/context", headers=ms["ph_pending"]).json()
    assert ctx["mode"] == "platform"
    assert ctx["pending_school_name"] == "Trường THPT Thử Nghiệm B"

    ans = client.post("/api/v1/assistant/chat", json={"message": "Giới thiệu về trường B và nội quy"}, headers=ms["ph_pending"]).json()["answer"]
    assert "ven suối" not in ans and "áo dân tộc" not in ans
    assert "chờ" in ans


def test_member_context_is_school_mode(client, ms):
    ctx = client.get("/api/v1/assistant/context", headers=ms["gv_b"]).json()
    assert ctx == {"mode": "school", "school_id": ms["b"], "school_name": "Trường THPT Thử Nghiệm B"}


def test_no_school_user_gets_platform_guide_only(client, ms, no_ai):
    ctx = client.get("/api/v1/assistant/context", headers=ms["hs_none"]).json()
    assert ctx["mode"] == "platform"
    ans = client.post("/api/v1/assistant/chat", json={"message": "Làm sao tham gia trường?"}, headers=ms["hs_none"]).json()["answer"]
    assert "Gửi yêu cầu tham gia trường" in ans
    assert "1975" not in ans and "ven suối" not in ans


def test_platform_prompt_has_no_school_data(client, ms, fake_ai):
    client.post("/api/v1/assistant/chat", json={"message": "Nội quy trường A là gì?"}, headers=ms["hs_none"])
    assert "1975" not in fake_ai[-1] and "ven suối" not in fake_ai[-1] and "cấm điện thoại" not in fake_ai[-1]


def test_school_prompt_names_school_and_excludes_others(client, ms, fake_ai):
    client.post(f"/api/v1/s/{ms['b']}/assistant/chat", json={"message": "Trường A có nội quy gì?"}, headers=ms["gv_b"])
    prompt = fake_ai[-1]
    assert "Trường THPT Thử Nghiệm B" in prompt
    assert "ven suối" in prompt
    assert "1975" not in prompt and "cấm điện thoại" not in prompt


def test_suspended_school_blocks_assistant(client, ms, no_ai):
    conn = get_db()
    try:
        conn.execute("UPDATE schools SET status='SUSPENDED' WHERE id=?", (ms["b"],))
        conn.commit()
        res = client.post(f"/api/v1/s/{ms['b']}/assistant/chat", json={"message": "Nội quy?"}, headers=ms["gv_b"])
        assert res.status_code == 403
    finally:
        conn.execute("UPDATE schools SET status='ACTIVE' WHERE id=?", (ms["b"],))
        conn.commit()
        conn.close()
