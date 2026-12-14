"""
tests/test_assistant_advice.py — Trợ lý: hướng dẫn từng tính năng, giải pháp nề nếp,
và quyền xem dữ liệu học sinh (chỉ chính học sinh, phụ huynh đã xác minh, GVCN của lớp).
"""
from datetime import date, timedelta

import pytest

from app.core.security import create_access_token
from app.database import get_db
from app.services import assistant_service as svc

CODES = ("HS-ADV-001", "HS-ADV-002")
CLASSES = ("8Q1-ADV", "8Q2-ADV")
USERS = ("hs_adv", "ph_adv", "gvcn_adv", "gvbm_adv", "gt_adv", "ht_adv")
ROLES = ("STUDENT", "PARENT", "TEACHER", "TEACHER", "INSPECTOR", "HEADMASTER")
URL = "/api/v1/s/1/assistant/chat"
NAME_A = "Hoàng Văn Tùng"   # học sinh lớp 8Q1 (GVCN: gvcn_adv), con của ph_adv, tài khoản hs_adv
NAME_B = "Lò Thị Mai"       # học sinh lớp 8Q2 (không thuộc gvcn_adv)


def _hdr(uid, role, username):
    return {"Authorization": "Bearer " + create_access_token({
        "sub": str(uid), "user_id": uid, "school_id": 1, "role": role, "username": username, "full_name": username,
    })}


def _cleanup(conn):
    q = ",".join("?" * len(CODES))
    conn.execute(f"DELETE FROM attendance_logs WHERE student_id IN (SELECT id FROM students WHERE student_code IN ({q}))", CODES)
    conn.execute(f"DELETE FROM parent_student_links WHERE student_id IN (SELECT id FROM students WHERE student_code IN ({q}))", CODES)
    conn.execute(f"DELETE FROM students WHERE student_code IN ({q})", CODES)
    conn.execute("DELETE FROM classes WHERE name IN (?,?)", CLASSES)
    conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?' * len(USERS))})", USERS)


@pytest.fixture(scope="module")
def adv():
    conn = get_db()
    try:
        _cleanup(conn)
        ids = {u: conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, verified_status) "
            "VALUES (1,?,?,?,?,?,'ACTIVE','VERIFIED')", (u, "h", "s", u, r)).lastrowid for u, r in zip(USERS, ROLES)}
        c1 = conn.execute("INSERT INTO classes (school_id, name, homeroom_teacher_id, is_active) VALUES (1,?,?,1)",
                          (CLASSES[0], ids["gvcn_adv"])).lastrowid
        c2 = conn.execute("INSERT INTO classes (school_id, name, is_active) VALUES (1,?,1)", (CLASSES[1],)).lastrowid
        a = conn.execute("INSERT INTO students (school_id, class_id, student_code, full_name, user_id, is_active, is_deleted) "
                         "VALUES (1,?,?,?,?,1,0)", (c1, CODES[0], NAME_A, ids["hs_adv"])).lastrowid
        b = conn.execute("INSERT INTO students (school_id, class_id, student_code, full_name, is_active, is_deleted) "
                         "VALUES (1,?,?,?,1,0)", (c2, CODES[1], NAME_B)).lastrowid
        conn.execute("INSERT INTO parent_student_links (parent_user_id, student_id, school_id, verified_status) VALUES (?,?,1,'VERIFIED')",
                     (ids["ph_adv"], a))
        # Học sinh A đi trễ vài phút trong 6 ngày học gần đây
        d, n = date.today(), 0
        while n < 6:
            d -= timedelta(days=1)
            if d.weekday() < 5:
                conn.execute("INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, direction, status) "
                             "VALUES (?,1,?,?,'IN','LATE')", (a, f"{d.isoformat()} 07:05:00", d.isoformat()))
                n += 1
        conn.commit()
    finally:
        conn.close()
    yield {k: _hdr(ids[k], r, k) for k, r in zip(USERS, ROLES)}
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
        calls.append({"system": system_prompt, "question": question})
        return "Gợi ý cho [HS_1]."

    monkeypatch.setattr(svc, "GEMINI_API_KEY", "fake-key")
    monkeypatch.setattr(svc, "_call_gemini", fake)
    return calls


def ask(client, hdr, msg, history=None):
    res = client.post(URL, json={"message": msg, "history": history or []}, headers=hdr)
    assert res.status_code == 200, res.text
    return res.json()["answer"]


# ── Hướng dẫn từng tính năng ──────────────────────────────────────────────────
def test_face_scan_guide(client, adv, no_ai):
    ans = ask(client, adv["hs_adv"], "hãy hướng dẫn tôi cách quét mặt")
    assert "Cập Nhật Khuôn Mặt" in ans and "Chụp Góc Này" in ans


@pytest.mark.parametrize("q,expect", [
    ("Xem thông báo ở đâu?", "chuông"),
    ("Làm sao xem biểu đồ nề nếp của tôi?", "Nề Nếp Của Tôi"),
    ("Hướng dẫn tôi dùng trợ lý AI", "Hỏi trợ lý AI"),
])
def test_feature_guides(client, adv, no_ai, q, expect):
    assert expect in ask(client, adv["hs_adv"], q)


# ── Giải pháp nề nếp: lời khuyên chung, không dựa vào dữ liệu học sinh ──────
def test_student_gets_general_advice_without_data(client, adv, no_ai):
    ans = ask(client, adv["hs_adv"], "tôi hay đi học muộn có thể đưa ra giải pháp cho tôi không")
    assert "báo thức" in ans
    assert "trễ 6" not in ans and NAME_A not in ans and "07:05" not in ans


def test_parent_gets_parent_style_advice(client, adv, no_ai):
    ans = ask(client, adv["ph_adv"], "Con tôi hay đi muộn, tôi nên làm gì?")
    assert "Quý phụ huynh" in ans and "trễ 6" not in ans


def test_teacher_gets_teacher_style_advice(client, adv, no_ai):
    ans = ask(client, adv["gvcn_adv"], "Học sinh hay đi muộn thì nên có biện pháp gì?")
    assert "Trò chuyện riêng" in ans and NAME_A not in ans


def test_uniform_topic_advice(client, adv, no_ai):
    ans = ask(client, adv["hs_adv"], "Mình hay quên đồng phục, có cách nào khắc phục không?")
    assert "đồng phục" in ans and "báo thức" not in ans


def test_advice_prompt_has_no_student_data(client, adv, fake_ai):
    ask(client, adv["hs_adv"], "Mình hay đi học muộn, có giải pháp nào không?")
    sent = fake_ai[-1]["system"]
    assert "GỢI Ý THAM KHẢO" in sent and "báo thức" in sent
    assert "07:05" not in sent and "[HOC_SINH]:" not in sent


# ── GVCN vẫn tra cứu được tình hình học sinh lớp mình (không phải câu xin lời khuyên) ──
def test_homeroom_teacher_can_ask_about_own_student(client, adv, no_ai):
    ans = ask(client, adv["gvcn_adv"], f"Tình hình đi học của em {NAME_A} thế nào?")
    assert "07:05" in ans or "trễ" in ans


def test_homeroom_teacher_class_overview(client, adv, fake_ai):
    ask(client, adv["gvcn_adv"], "Lớp tôi có em nào đi muộn nhiều không?")
    sent = fake_ai[-1]["system"]
    assert "[HS_1]" in sent and NAME_A not in sent


def test_homeroom_teacher_prompt_is_anonymized(client, adv, fake_ai):
    ask(client, adv["gvcn_adv"], f"Em {NAME_A} ({CODES[0]}) đi học thế nào?")
    sent = fake_ai[-1]
    assert "[HS_1]" in sent["question"]
    assert NAME_A not in sent["question"] and CODES[0] not in sent["question"]
    assert NAME_A not in sent["system"]


# ── Không lộ thông tin cho người không có quyền ──────────────────────────────
@pytest.mark.parametrize("who,name", [
    ("gvcn_adv", NAME_B),     # GVCN hỏi học sinh lớp khác
    ("gvbm_adv", NAME_A),     # giáo viên không chủ nhiệm
    ("gt_adv", NAME_A),       # giám thị
    ("ht_adv", NAME_A),       # hiệu trưởng
    ("hs_adv", NAME_B),       # học sinh hỏi về bạn khác
    ("ph_adv", NAME_B),       # phụ huynh hỏi về con nhà khác
])
def test_others_cannot_get_student_data(client, adv, fake_ai, who, name):
    before = len(fake_ai)
    ans = ask(client, adv[who], f"Em {name} hay đi muộn không, cho tôi giải pháp")
    assert ans == svc.NOT_ALLOWED_MSG
    assert len(fake_ai) == before  # không gửi gì cho AI


def test_non_homeroom_teacher_prompt_has_no_student_data(client, adv, fake_ai):
    ask(client, adv["gvbm_adv"], "Lớp tôi có em nào hay đi muộn không?")
    assert NAME_A not in fake_ai[-1]["system"] and "[HS_1]" not in fake_ai[-1]["system"]


def test_code_lookup_by_other_teacher_refused(client, adv, no_ai):
    assert ask(client, adv["gvbm_adv"], f"Học sinh {CODES[0]} đi học thế nào?") == svc.NOT_ALLOWED_MSG
