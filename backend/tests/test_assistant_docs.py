"""
tests/test_assistant_docs.py — Trợ lý đọc tài liệu từ thư mục: chung cho mọi trường, riêng từng trường.
Tài liệu của trường nào chỉ dùng cho thành viên đã duyệt của trường đó.
"""
import shutil
from pathlib import Path

import pytest

from app.core.security import create_access_token
from app.database import get_db
from app.services import assistant_docs as docs
from app.services import assistant_service as svc

ROOT = Path(__file__).parent / "_assistant_docs_tmp"
USERS = ("gv_docs_a", "hs_docs_none", "ht_docs_a")


def _hdr(uid, role, school_id, username):
    return {"Authorization": "Bearer " + create_access_token({
        "sub": str(uid), "user_id": uid, "school_id": school_id, "role": role, "username": username, "full_name": username,
    })}


@pytest.fixture(scope="module")
def files():
    shutil.rmtree(ROOT, ignore_errors=True)
    (ROOT / "chung").mkdir(parents=True)
    (ROOT / "truong_1").mkdir()
    (ROOT / "truong_999").mkdir()
    (ROOT / "chung" / "huong_dan_chung.md").write_text(
        "# Sử dụng thẻ thư viện điện tử\nMở mục thẻ thư viện điện tử, đưa mã vạch trước máy quét ở quầy thủ thư.\n",
        encoding="utf-8")
    (ROOT / "truong_1" / "so_tay_truong_1.txt").write_text(
        "Câu lạc bộ cờ vua sinh hoạt chiều thứ Năm tại phòng đa năng tầng 3.\n\n"
        "Học sinh nội trú về nhà cuối tuần phải nộp giấy xin phép về nhà cho quản sinh trước 16h thứ Sáu.\n",
        encoding="utf-8")
    (ROOT / "truong_999" / "bi_mat_truong_khac.txt").write_text(
        "Câu lạc bộ cờ vua của trường 999 sinh hoạt sáng Chủ nhật tại nhà văn hoá xã.\n", encoding="utf-8")
    conn = get_db()
    try:
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?' * len(USERS))})", USERS)
        ids = [conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, verified_status) "
            "VALUES (?,?,?,?,?,?,'ACTIVE',?)", (sch, u, "h", "s", u, r, v)).lastrowid
            for u, r, sch, v in (("gv_docs_a", "TEACHER", 1, "VERIFIED"), ("hs_docs_none", "STUDENT", None, "UNVERIFIED"),
                                 ("ht_docs_a", "HEADMASTER", 1, "VERIFIED"))]
        conn.commit()
    finally:
        conn.close()
    yield {"gv": _hdr(ids[0], "TEACHER", 1, "gv_docs_a"), "none": _hdr(ids[1], "STUDENT", None, "hs_docs_none"),
           "ht": _hdr(ids[2], "HEADMASTER", 1, "ht_docs_a")}
    conn = get_db()
    try:
        conn.execute(f"DELETE FROM users WHERE username IN ({','.join('?' * len(USERS))})", USERS)
        conn.commit()
    finally:
        conn.close()
    shutil.rmtree(ROOT, ignore_errors=True)
    (ROOT).mkdir(exist_ok=True)


@pytest.fixture
def no_ai(monkeypatch):
    monkeypatch.setattr(svc, "GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture
def fake_ai(monkeypatch):
    calls = []
    monkeypatch.setattr(svc, "GEMINI_API_KEY", "fake-key")
    monkeypatch.setattr(svc, "_call_gemini", lambda sp, h, q: calls.append(sp) or "ok")
    return calls


def test_member_gets_own_school_document(client, files, no_ai):
    ans = client.post("/api/v1/s/1/assistant/chat", json={"message": "Câu lạc bộ cờ vua sinh hoạt khi nào?"},
                      headers=files["gv"]).json()["answer"]
    assert "chiều thứ Năm" in ans
    assert "Chủ nhật" not in ans  # tài liệu của trường khác không bao giờ được dùng


def test_prompt_contains_only_own_and_common_docs(client, files, fake_ai):
    client.post("/api/v1/s/1/assistant/chat", json={"message": "Câu lạc bộ cờ vua sinh hoạt ở đâu?"}, headers=files["gv"])
    assert "phòng đa năng" in fake_ai[-1]
    assert "nhà văn hoá xã" not in fake_ai[-1]


def test_common_docs_for_everyone(client, files, no_ai):
    ans = client.post("/api/v1/s/1/assistant/chat", json={"message": "Cách sử dụng thẻ thư viện điện tử?"},
                      headers=files["gv"]).json()["answer"]
    assert "quầy thủ thư" in ans


def test_user_without_school_only_common_docs(client, files, no_ai, fake_ai):
    res = client.post("/api/v1/assistant/chat", json={"message": "Câu lạc bộ cờ vua sinh hoạt khi nào?"}, headers=files["none"])
    assert "phòng đa năng" not in fake_ai[-1] and "nhà văn hoá" not in fake_ai[-1]
    assert res.status_code == 200


def test_documents_change_without_restart(files):
    f = ROOT / "truong_1" / "moi.md"
    f.write_text("# Lịch tiêm chủng\nTiêm chủng vắc xin cúm vào sáng thứ Ba tuần sau tại phòng y tế.\n", encoding="utf-8")
    assert any("phòng y tế" in c["text"] for c in docs.search(1, "lịch tiêm chủng vắc xin cúm"))
    f.unlink()
    assert not docs.search(1, "lịch tiêm chủng vắc xin cúm")


def test_headmaster_lists_documents(client, files):
    res = client.get("/api/v1/s/1/assistant/documents", headers=files["ht"])
    names = {d["file"] for d in res.json()["documents"]}
    assert names == {"huong_dan_chung.md", "so_tay_truong_1.txt"}
    assert client.get("/api/v1/s/1/assistant/documents", headers=files["gv"]).status_code == 403
