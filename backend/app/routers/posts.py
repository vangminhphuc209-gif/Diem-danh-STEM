"""
app/routers/posts.py — School Feed & Announcements API
Provides endpoints for creating, retrieving, liking, and deleting posts on the school feed.
"""
import logging
from typing import Optional, List, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, field_validator

from app.database import get_db
from app.core.deps import get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/v1/posts", tags=["Posts & Feed"])
log    = logging.getLogger("stem.posts")


class CreatePostRequest(BaseModel):
    content: Any
    school_id: Optional[int] = None
    is_urgent: Optional[bool] = False

    @field_validator("content", mode="before")
    @classmethod
    def validate_content(cls, v: Any) -> str:
        if isinstance(v, dict):
            return str(v.get("content", "") or "")
        return str(v or "")


def _format_time_ago(created_str: str) -> str:
    """Format timestamp into human-readable relative or date string."""
    try:
        dt = datetime.strptime(created_str, "%Y-%m-%d %H:%M:%S")
        diff = (datetime.now() - dt).total_seconds()
        if diff < 60:
            return "Vừa xong · Toàn trường"
        elif diff < 3600:
            minutes = max(1, int(diff // 60))
            return f"{minutes} phút trước · Toàn trường"
        elif diff < 86400:
            hours = int(diff // 3600)
            return f"{hours} giờ trước · Toàn trường"
        elif diff < 86400 * 7:
            days = int(diff // 86400)
            return f"{days} ngày trước · Toàn trường"
        else:
            return dt.strftime("%d/%m/%Y %H:%M") + " · Toàn trường"
    except Exception:
        return created_str + " · Toàn trường"


@router.get("")
async def get_posts(
    school_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current: Optional[dict] = Depends(get_current_user_optional)
):
    """Retrieve posts/announcements filtered by school, ordered newest first."""
    user_id = current.get("user_id") if current else None
    user_school_id = current.get("school_id") if current else None
    
    effective_school_id = school_id or user_school_id

    conn = get_db()
    try:
        if effective_school_id:
            sql = """
                SELECT p.*,
                       (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = p.id) AS real_likes_count,
                       CASE WHEN ? IS NOT NULL AND EXISTS(
                           SELECT 1 FROM post_likes pl WHERE pl.post_id = p.id AND pl.user_id = ?
                       ) THEN 1 ELSE 0 END AS user_liked
                FROM posts p
                WHERE p.school_id = ? OR p.school_id IS NULL
                ORDER BY p.id DESC
                LIMIT ? OFFSET ?
            """
            rows = conn.execute(sql, (user_id, user_id, effective_school_id, limit, offset)).fetchall()
        else:
            sql = """
                SELECT p.*,
                       (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = p.id) AS real_likes_count,
                       CASE WHEN ? IS NOT NULL AND EXISTS(
                           SELECT 1 FROM post_likes pl WHERE pl.post_id = p.id AND pl.user_id = ?
                       ) THEN 1 ELSE 0 END AS user_liked
                FROM posts p
                ORDER BY p.id DESC
                LIMIT ? OFFSET ?
            """
            rows = conn.execute(sql, (user_id, user_id, limit, offset)).fetchall()

        posts = []
        for r in rows:
            d = dict(r)
            author_name = d.get("author_name") or "Người dùng"
            posts.append({
                "id": d["id"],
                "schoolId": d.get("school_id"),
                "author": author_name,
                "authorId": d.get("author_id"),
                "roleTag": d.get("author_role") or "THÀNH VIÊN",
                "avatarText": author_name[:2].upper(),
                "timeText": _format_time_ago(d.get("created_at", "")),
                "content": d.get("content", ""),
                "likes": d.get("real_likes_count", 0),
                "liked": bool(d.get("user_liked", 0)),
                "commentsCount": d.get("comments_count", 0),
                "createdAt": d.get("created_at"),
            })

        return {"status": "success", "data": posts}
    finally:
        conn.close()


@router.post("")
async def create_post(req: CreatePostRequest, current: dict = Depends(get_current_user)):
    """Create a new post on the school feed. Restricted to authorized roles."""
    content = req.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Nội dung bài viết không được để trống.")

    if req.is_urgent and not content.startswith("🚨 [KHẨN CẤP]"):
        content = f"🚨 [KHẨN CẤP] {content}"

    role = current.get("role", "STUDENT")
    allowed_roles = {"TEACHER", "SCHOOL_ADMIN", "HEADMASTER", "ADMIN", "PLATFORM_ADMIN", "INSPECTOR"}
    if role not in allowed_roles:
        raise HTTPException(status_code=403, detail="Chỉ giáo viên hoặc ban quản trị mới có quyền đăng thông báo.")

    school_id = req.school_id or current.get("school_id")
    user_id = current.get("user_id")
    author_name = current.get("full_name") or current.get("username") or "Người dùng"
    author_role = role

    conn = get_db()
    try:
        cursor = conn.execute(
            """
            INSERT INTO posts (school_id, author_id, author_name, author_role, content, likes_count, comments_count)
            VALUES (?, ?, ?, ?, ?, 0, 0)
            """,
            (school_id, user_id, author_name, author_role, content)
        )
        post_id = cursor.lastrowid
        conn.commit()

        created_row = conn.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
        d = dict(created_row)

        created_post = {
            "id": d["id"],
            "schoolId": d.get("school_id"),
            "author": d.get("author_name"),
            "authorId": d.get("author_id"),
            "roleTag": d.get("author_role"),
            "avatarText": (d.get("author_name") or "ND")[:2].upper(),
            "timeText": "Vừa xong · Toàn trường",
            "content": d.get("content"),
            "likes": 0,
            "liked": False,
            "commentsCount": 0,
            "createdAt": d.get("created_at"),
        }

        log.info(f"[POSTS] Created post id={post_id} by user {user_id} ({author_name})")
        return {"status": "success", "data": created_post}
    finally:
        conn.close()


@router.post("/{post_id}/like")
async def toggle_like(post_id: int, current: dict = Depends(get_current_user)):
    """Toggle like for the current user on a post."""
    user_id = current.get("user_id")
    conn = get_db()
    try:
        post = conn.execute("SELECT id FROM posts WHERE id=?", (post_id,)).fetchone()
        if not post:
            raise HTTPException(status_code=404, detail="Bài viết không tồn tại.")

        existing = conn.execute(
            "SELECT id FROM post_likes WHERE post_id=? AND user_id=?",
            (post_id, user_id)
        ).fetchone()

        if existing:
            conn.execute("DELETE FROM post_likes WHERE post_id=? AND user_id=?", (post_id, user_id))
            liked = False
        else:
            conn.execute("INSERT INTO post_likes (post_id, user_id) VALUES (?, ?)", (post_id, user_id))
            liked = True

        conn.execute("""
            UPDATE posts
            SET likes_count = (SELECT COUNT(*) FROM post_likes WHERE post_id = posts.id)
            WHERE id = ?
        """, (post_id,))
        conn.commit()

        likes_count = conn.execute(
            "SELECT COUNT(*) FROM post_likes WHERE post_id=?", (post_id,)
        ).fetchone()[0]

        return {"status": "success", "liked": liked, "likes": likes_count}
    finally:
        conn.close()


@router.delete("/{post_id}")
async def delete_post(post_id: int, current: dict = Depends(get_current_user)):
    """Delete a post. Can only be done by the author or an admin."""
    user_id = current.get("user_id")
    role = current.get("role", "")
    conn = get_db()
    try:
        post = conn.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
        if not post:
            raise HTTPException(status_code=404, detail="Bài viết không tồn tại.")

        is_admin = role in ("ADMIN", "PLATFORM_ADMIN", "HEADMASTER")
        is_author = (post["author_id"] == user_id)

        if not (is_admin or is_author):
            raise HTTPException(status_code=403, detail="Bạn không có quyền xóa bài viết này.")

        conn.execute("DELETE FROM post_likes WHERE post_id=?", (post_id,))
        conn.execute("DELETE FROM posts WHERE id=?", (post_id,))
        conn.commit()

        log.info(f"[POSTS] Deleted post id={post_id} by user {user_id}")
        return {"status": "success", "message": "Đã xóa bài viết thành công."}
    finally:
        conn.close()
