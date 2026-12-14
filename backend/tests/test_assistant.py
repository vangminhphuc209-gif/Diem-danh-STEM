"""
tests/test_assistant.py — Trợ lý AI: hỏi đáp chung, quyền xem dữ liệu con, ẩn danh, tin nhạy cảm.
"""
from datetime import date

import pytest

from app.core.security import create_access_token
from app.database import get_db
from app.services import assistant_service as svc

CODES = ("HS-AST-001", "HS-AST-002")
USERS = ("ph_ast_ok", "ph_ast_pending", "hs_ast", "gv_ast", "hm_ast")


def _hdr(uid, role, username):
    return {"Authorization": "Bearer " + create_access_token({
        "sub": str(uid), "user_id": uid, "school_id": 1, "role": role, "username": username, "full_name": username,
    })}


@pytest.fixture(scope="module")
def ast():
    conn = get_db()
    try:
        conn.execute("DELETE FROM attendance_logs WHERE student_id IN (SELECT id FROM students WHERE student_code IN (?,?))", CODES)
        conn.execute("DELETE FROM parent_student_links WHERE student_id IN (SELECT id FROM students WHERE student_code IN (?,?))", CODES)
        conn.execute("DELETE FROM students WHERE student_code IN (?,?)", CODES)
        conn.execute("DELETE FROM classes WHERE name IN ('9Z1-AST','9Z2-AST')")
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?' * len(USERS))})", USERS)

        def user(username, role):
            return conn.execute(
                "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (1,?,?,?,?,?,'ACTIVE')",
                (username, "h", "s", username, role),
            ).lastrowid

        ids = {u: user(u, r) for u, r in zip(USERS, ("PARENT", "PARENT", "STUDENT", "TEACHER", "HEADMASTER"))}
        c1 = conn.execute("INSERT INTO classes (school_id, name, is_active) VALUES (1,'9Z1-AST',1)").lastrowid
        c2 = conn.execute("INSERT INTO classes (school_id, name, is_active) VALUES (1,'9Z2-AST',1)").lastrowid
        child = conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, user_id, is_active, is_deleted) VALUES (1,?,?,?,?,1,0)",
            (c1, CODES[0], "Phạm Minh Khoa", ids["hs_ast"]),
        ).lastrowid
        other = conn.execute(
            "INSERT INTO students (school_id, class_id, student_code, full_name, is_active, is_deleted) VALUES (1,?,?,?,1,0)",
            (c2, CODES[1], "Vũ Thị Lan"),
        ).lastrowid
        conn.execute("INSERT INTO parent_student_links (parent_user_id, student_id, school_id, verified_status) VALUES (?,?,1,'VERIFIED')",
                     (ids["ph_ast_ok"], child))
        conn.execute("INSERT INTO parent_student_links (parent_user_id, student_id, school_id, verified_status) VALUES (?,?,1,'PENDING')",
                     (ids["ph_ast_pending"], other))
        today = date.today().isoformat()
        conn.execute("INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, direction, status) VALUES (?,1,?,?,'IN','LATE')",
                     (child, f"{today} 07:22:00", today))
        conn.execute("INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, direction, status) VALUES (?,1,?,?,'IN','ON_TIME')",
                     (other, f"{today} 06:41:00", today))
        conn.commit()
    finally:
        conn.close()
    return {
        "child": child, "other": other,
        "ph_ok": _hdr(ids["ph_ast_ok"], "PARENT", "ph_ast_ok"),
        "ph_pending": _hdr(ids["ph_ast_pending"], "PARENT", "ph_ast_pending"),
        "hs": _hdr(ids["hs_ast"], "STUDENT", "hs_ast"),
        "gv": _hdr(ids["gv_ast"], "TEACHER", "gv_ast"),
        "hm": _hdr(ids["hm_ast"], "HEADMASTER", "hm_ast"),
    }


@pytest.fixture
def fake_ai(monkeypatch):
    calls = []

    def fake(system_prompt, history, question):
        calls.append({"system": system_prompt, "history": history, "question": question})
        return "Hôm nay [CON_1] vào lúc 07:22 (đi trễ)."

    monkeypatch.setattr(svc, "GEMINI_API_KEY", "fake-key")
    monkeypatch.setattr(svc, "_call_gemini", fake)
    return calls


@pytest.fixture
def no_ai(monkeypatch):
    monkeypatch.setattr(svc, "GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


URL = "/api/v1/s/1/assistant"


def test_knowledge_edit_only_by_headmaster(client, ast, no_ai):
    payload = {"intro_text": "Trường thành lập năm 1990, có 30 lớp.", "rules_text": "Học sinh mặc đồng phục thứ Hai.", "faq_text": ""}
    assert client.put(f"{URL}/knowledge", json=payload, headers=ast["gv"]).status_code == 403
    assert client.put(f"{URL}/knowledge", json=payload, headers=ast["hm"]).status_code == 200
    k = client.get(f"{URL}/knowledge", headers=ast["gv"]).json()
    assert "1990" in k["intro_text"]
    assert k["can_edit"] is False
    assert client.get(f"{URL}/knowledge", headers=ast["hm"]).json()["can_edit"] is True


def test_anyone_logged_in_can_ask_about_rules(client, ast, no_ai):
    res = client.post(f"{URL}/chat", json={"message": "Nội quy đồng phục thế nào?"}, headers=ast["gv"])
    assert res.status_code == 200
    assert "đồng phục thứ Hai" in res.json()["answer"]
    assert client.post(f"{URL}/chat", json={"message": "xin chào"}).status_code == 401


def test_verified_parent_gets_only_own_child_anonymized(client, ast, fake_ai):
    res = client.post(f"{URL}/chat", json={
        "message": "Hôm nay Khoa đi học lúc mấy giờ?",
        "history": [{"role": "user", "content": "Chào"}, {"role": "assistant", "content": "Xin chào"}],
    }, headers=ast["ph_ok"])
    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "gemini"
    assert data["answer"] == "Hôm nay Phạm Minh Khoa vào lúc 07:22 (đi trễ)."
    sent = fake_ai[-1]
    assert "Phạm Minh Khoa" not in sent["system"] and "Khoa" not in sent["question"]
    assert "[CON_1]" in sent["system"] and "07:22" in sent["system"]
    # Dữ liệu học sinh khác không bao giờ được đưa cho AI
    assert "06:41" not in sent["system"] and "9Z2-AST" not in sent["system"]
    assert len(sent["history"]) == 2

    # Nhắc tới học sinh khác (không phải con mình) → từ chối, không gọi AI
    n = len(fake_ai)
    res = client.post(f"{URL}/chat", json={"message": "Còn bạn Vũ Thị Lan thì sao?"}, headers=ast["ph_ok"])
    assert res.json()["answer"] == svc.NOT_ALLOWED_MSG and len(fake_ai) == n


def test_unverified_parent_gets_no_child_data(client, ast, fake_ai):
    client.post(f"{URL}/chat", json={"message": "Con tôi hôm nay thế nào?"}, headers=ast["ph_pending"])
    sent = fake_ai[-1]
    assert "06:41" not in sent["system"]
    assert "CHƯA có con nào được xác minh" in sent["system"]


def test_unverified_parent_fallback_message(client, ast, no_ai):
    res = client.post(f"{URL}/chat", json={"message": "Hôm nay con tôi có đi học không?"}, headers=ast["ph_pending"])
    ans = res.json()["answer"]
    assert "chưa có con nào được nhà trường xác minh" in ans
    assert "06:41" not in ans


def test_fallback_refuses_other_students(client, ast, no_ai):
    res = client.post(f"{URL}/chat", json={"message": "Cho tôi xem điểm danh của học sinh khác trong lớp"}, headers=ast["ph_ok"])
    ans = res.json()["answer"]
    assert "bảo vệ thông tin cá nhân" in ans
    assert "06:41" not in ans and "07:22" not in ans


def test_student_sees_only_self(client, ast, fake_ai):
    client.post(f"{URL}/chat", json={"message": "Hôm nay mình có bị trễ không?"}, headers=ast["hs"])
    sent = fake_ai[-1]
    assert "[HOC_SINH]" in sent["system"] and "07:22" in sent["system"]
    assert "06:41" not in sent["system"]


def test_teacher_gets_no_student_data(client, ast, fake_ai):
    # Giáo viên không chủ nhiệm lớp của em → từ chối, không gọi AI
    n = len(fake_ai)
    res = client.post(f"{URL}/chat", json={"message": "Cho tôi xem điểm danh của Vũ Thị Lan"}, headers=ast["gv"])
    assert res.json()["answer"] == svc.NOT_ALLOWED_MSG and len(fake_ai) == n
    client.post(f"{URL}/chat", json={"message": "Lớp tôi hôm nay thế nào?"}, headers=ast["gv"])
    sent = fake_ai[-1]
    assert "06:41" not in sent["system"] and "07:22" not in sent["system"]


def test_howto_guide_fallback_by_role(client, ast, no_ai):
    ans = client.post(f"{URL}/chat", json={"message": "Làm sao để liên kết với con?"}, headers=ast["ph_pending"]).json()["answer"]
    assert "PH-" in ans and "Liên Kết Con" in ans
    ans = client.post(f"{URL}/chat", json={"message": "Chốt vắng ở đâu, làm sao?"}, headers=ast["gv"]).json()["answer"]
    assert "Chốt Vắng Hôm Nay" in ans
    ans = client.post(f"{URL}/chat", json={"message": "Làm sao để xin nghỉ phép?"}, headers=ast["ph_ok"]).json()["answer"]
    assert "Nộp Đơn Xin Nghỉ Cho Con" in ans
    # Học sinh không nhận hướng dẫn chức năng của Ban giám hiệu
    ans = client.post(f"{URL}/chat", json={"message": "Hướng dẫn cấu hình trạm camera"}, headers=ast["hs"]).json()["answer"]
    assert "Thêm Trạm Camera" not in ans


def test_prompt_contains_role_guide(client, ast, fake_ai):
    client.post(f"{URL}/chat", json={"message": "Trang web dùng thế nào?"}, headers=ast["ph_ok"])
    system = fake_ai[-1]["system"]
    assert "HƯỚNG DẪN SỬ DỤNG TRANG WEB" in system
    assert "Liên Kết Con" in system
    assert "Thêm Trạm Camera" not in system
    client.post(f"{URL}/chat", json={"message": "Cấu hình giờ ở đâu?"}, headers=ast["hm"])
    assert "Thêm Trạm Camera" in fake_ai[-1]["system"]


def test_sensitive_message_is_flagged_and_logged(client, ast, no_ai):
    res = client.post(f"{URL}/chat", json={"message": "Em bị bắt nạt ở lớp, em sợ lắm"}, headers=ast["hs"])
    data = res.json()
    assert data["flagged"] is True
    assert "111" in data["answer"]
    logs = client.get(f"{URL}/logs?flagged_only=true", headers=ast["hm"])
    assert logs.status_code == 200
    assert any("bắt nạt" in l["question"] for l in logs.json()["logs"])
    assert client.get(f"{URL}/logs", headers=ast["gv"]).status_code == 403
