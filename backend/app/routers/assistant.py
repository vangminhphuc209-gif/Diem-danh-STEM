"""
app/routers/assistant.py — Trợ lý AI hỏi đáp trên web.

POST /api/v1/s/{school_id}/assistant/chat        — Hỏi (mọi tài khoản đã đăng nhập của trường)
GET  /api/v1/s/{school_id}/assistant/knowledge   — Xem nội dung trợ lý dùng để trả lời
PUT  /api/v1/s/{school_id}/assistant/knowledge   — BGH cập nhật giới thiệu / nội quy / hỏi đáp
GET  /api/v1/s/{school_id}/assistant/logs        — BGH xem nhật ký (lọc tin cần hỗ trợ)

GET  /api/v1/assistant/context                   — Trợ lý chạy chế độ nào cho người dùng này
POST /api/v1/assistant/chat                      — Trợ lý chung (người chưa là thành viên trường nào)

Nhiều trường: mọi endpoint theo trường đều kiểm tra thành viên TRỰC TIẾP trong CSDL
(đúng trường, đang hoạt động, đã được duyệt) — người đang chờ duyệt không xem được
thông tin của trường.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.deps import get_current_user, require_role, require_school_scope
from app.database import get_db
from app.services import assistant_docs
from app.services import assistant_service as svc

router = APIRouter(prefix="/api/v1/s/{school_id}/assistant", tags=["Assistant"])
platform_router = APIRouter(prefix="/api/v1/assistant", tags=["Assistant"])

EDIT_ROLES = {"HEADMASTER", "VICE_PRINCIPAL", "ADMIN", "PLATFORM_ADMIN"}


def _check_rate_limit(current: dict) -> None:
    if not svc.check_rate_limit(current.get("user_id") or current.get("id")):
        raise HTTPException(429, "Bạn hỏi hơi nhanh, vui lòng đợi vài phút rồi hỏi tiếp nhé.")


class ChatTurn(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=svc.MAX_QUESTION_CHARS)
    history: List[ChatTurn] = Field(default_factory=list, max_length=40)


class KnowledgeUpdate(BaseModel):
    intro_text: str = Field("", max_length=20000)
    rules_text: str = Field("", max_length=40000)
    faq_text: str = Field("", max_length=20000)


def _require_member(conn, school_id: int, current: dict) -> None:
    ok, reason = svc.check_membership(conn, school_id, current)
    if not ok:
        raise HTTPException(403, reason)


@router.post("/chat")
async def chat(school_id: int, req: ChatRequest, current: dict = Depends(get_current_user)):
    require_school_scope(school_id, current)
    _check_rate_limit(current)
    conn = get_db()
    try:
        _require_member(conn, school_id, current)
        return await svc.answer_question(
            conn, school_id, current, req.message, [t.model_dump() for t in req.history]
        )
    finally:
        conn.close()


@router.get("/knowledge")
async def get_knowledge(school_id: int, current: dict = Depends(get_current_user)):
    require_school_scope(school_id, current)
    conn = get_db()
    try:
        _require_member(conn, school_id, current)
        data = svc.get_knowledge(conn, school_id)
    finally:
        conn.close()
    data["can_edit"] = current.get("role") in EDIT_ROLES
    return data


@router.put("/knowledge")
async def update_knowledge(
    school_id: int,
    req: KnowledgeUpdate,
    current: dict = Depends(require_role("HEADMASTER")),
):
    require_school_scope(school_id, current)
    conn = get_db()
    try:
        _require_member(conn, school_id, current)
        svc.save_knowledge(conn, school_id, current.get("user_id") or current.get("id"),
                           req.intro_text, req.rules_text, req.faq_text)
    finally:
        conn.close()
    return {"status": "success", "message": "Đã cập nhật nội dung cho trợ lý AI."}


@router.get("/logs")
async def get_logs(
    school_id: int,
    flagged_only: bool = False,
    limit: int = Query(100, ge=1, le=500),
    current: dict = Depends(require_role("HEADMASTER")),
):
    require_school_scope(school_id, current)
    conn = get_db()
    try:
        _require_member(conn, school_id, current)
        sql = """SELECT l.id, l.role, l.question, l.answer, l.source, l.flagged, l.created_at,
                        u.full_name AS user_name
                 FROM assistant_logs l LEFT JOIN users u ON u.id=l.user_id
                 WHERE l.school_id=?"""
        params: list = [school_id]
        if flagged_only:
            sql += " AND l.flagged=1"
        sql += " ORDER BY l.id DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    return {"logs": [dict(r) for r in rows]}


@router.get("/documents")
async def list_documents(school_id: int, current: dict = Depends(require_role("HEADMASTER"))):
    """BGH xem trợ lý đang dùng những tài liệu nào (thư mục chung + thư mục riêng của trường)."""
    require_school_scope(school_id, current)
    conn = get_db()
    try:
        _require_member(conn, school_id, current)
    finally:
        conn.close()
    return {"folder": f"data/assistant_docs/truong_{school_id}", "documents": assistant_docs.list_documents(school_id)}


# ─── Trợ lý chung của nền tảng ───────────────────────────────────────────────
@platform_router.get("/context")
async def assistant_context(current: dict = Depends(get_current_user)):
    conn = get_db()
    try:
        return svc.assistant_mode(conn, current)
    finally:
        conn.close()


@platform_router.post("/chat")
async def platform_chat(req: ChatRequest, current: dict = Depends(get_current_user)):
    _check_rate_limit(current)
    conn = get_db()
    try:
        return await svc.answer_platform_question(conn, current, req.message, [t.model_dump() for t in req.history])
    finally:
        conn.close()
