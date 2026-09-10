"""
app/routers/students.py — Student management & Apple FaceID Guided Enrollment
Scoped to /api/v1/s/{school_id}/students/
"""
import os, re, base64, shutil, secrets, logging
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional, List

from app.database import get_db
from app.config import UPLOAD_DIR, MAX_UPLOAD_MB
from app.core.deps import get_current_user, require_role
from app.core.code_generator import generate_role_code

router = APIRouter(prefix="/api/v1/s/{school_id}/students", tags=["Students"])
log    = logging.getLogger("stem.students")


class CreateStudent(BaseModel):
    full_name:    str
    student_code: Optional[str] = None   # Auto-generated if omitted
    dob:          Optional[str] = None
    gender:       Optional[str] = None
    class_id:     Optional[int] = None
    parent_phone: Optional[str] = None
    parent_name:  Optional[str] = None

class FaceEnrollPayload(BaseModel):
    front_image_b64: str                # Required: Frontal face image (DataURL or raw base64)
    left_image_b64:  Optional[str] = None  # Angle 1: Left turn
    right_image_b64: Optional[str] = None  # Angle 2: Right turn
    tilt_image_b64:  Optional[str] = None  # Angle 3: Tilt up / smile

class UpdateFaceApproval(BaseModel):
    status: str   # APPROVED | REJECTED
    note:   Optional[str] = None


def _check_scope(school_id: int, current: dict):
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


def _save_b64_image(b64_str: str, target_path: Path):
    if not b64_str:
        return

    resolved_root = UPLOAD_DIR.resolve()
    resolved_target = target_path.resolve()
    if not resolved_target.is_relative_to(resolved_root):
        raise HTTPException(400, "Đường dẫn tệp không an toàn.")

    if "," in b64_str:
        b64_str = b64_str.split(",", 1)[1]
    try:
        data = base64.b64decode(b64_str)
    except Exception:
        raise HTTPException(422, "Dữ liệu ảnh base64 không hợp lệ.")

    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Ảnh vượt quá kích thước cho phép ({MAX_UPLOAD_MB}MB).")

    # Magic byte check: JPEG, PNG, WEBP
    if not (data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"RIFF")):
        raise HTTPException(422, "Định dạng ảnh không được hỗ trợ (chỉ nhận JPEG, PNG, WEBP).")

    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "wb") as f:
        f.write(data)


@router.get("")
async def list_students(
    school_id: int,
    class_id:  Optional[int] = Query(None),
    q:         Optional[str]  = Query(None),
    current:   dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER", "ADMIN"))
):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        sql    = "SELECT s.*, c.name as class_name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.school_id=? AND s.is_active=1 AND s.is_deleted=0"
        params = [school_id]
        if class_id:
            sql += " AND s.class_id=?"
            params.append(class_id)
        if q:
            sql += " AND (s.full_name LIKE ? OR s.student_code LIKE ?)"
            like = f"%{q}%"
            params += [like, like]
        if current.get("role") == "TEACHER":
            sql += " AND c.homeroom_teacher_id=(SELECT id FROM users WHERE school_id=? AND username=?)"
            params += [school_id, current["username"]]
        sql += " ORDER BY s.student_code ASC, s.full_name ASC"
        rows = conn.execute(sql, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d.pop("face_embedding_blob", None)
            result.append(d)
        return result
    finally:
        conn.close()


@router.get("/by-code/{student_code}")
async def get_student_by_code(school_id: int, student_code: str, current: dict = Depends(get_current_user)):
    """Lookup entire student profile, QR card, face photo, and attendance history by Student Code."""
    _check_scope(school_id, current)
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT s.*, c.name as class_name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.student_code=? AND s.school_id=? AND s.is_deleted=0",
            (student_code, school_id)
        ).fetchone()
        if not row:
            raise HTTPException(404, f"Không tìm thấy học sinh có mã '{student_code}'.")
        d = dict(row)
        d.pop("face_embedding_blob", None)
        
        # Fetch recent 10 attendance records
        att_rows = conn.execute(
            """SELECT timestamp, date_only, check_type, status, uniform_status, spoof_status, proof_image_url 
               FROM attendance_logs WHERE student_id=? ORDER BY timestamp DESC LIMIT 10""",
            (d["id"],)
        ).fetchall()
        d["recent_attendance"] = [dict(a) for a in att_rows]

        return d
    finally:
        conn.close()


@router.get("/{student_id}")
async def get_student(school_id: int, student_id: int, current: dict = Depends(get_current_user)):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT s.*, c.name as class_name FROM students s LEFT JOIN classes c ON s.class_id=c.id WHERE s.id=? AND s.school_id=? AND s.is_deleted=0",
            (student_id, school_id)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy học sinh.")
        d = dict(row)
        d.pop("face_embedding_blob", None)
        return d
    finally:
        conn.close()


@router.post("")
async def create_student(school_id: int, req: CreateStudent, current: dict = Depends(require_role("TEACHER", "HEADMASTER", "ADMIN"))):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        # Auto-generate student code if not provided (e.g. HS01-0001)
        if not req.student_code or not req.student_code.strip():
            student_code = generate_role_code(conn, school_id, "STUDENT")
        else:
            student_code = req.student_code.strip().upper()

        dup = conn.execute("SELECT id FROM students WHERE school_id=? AND student_code=?", (school_id, student_code)).fetchone()
        if dup:
            raise HTTPException(409, f"Mã học sinh '{student_code}' đã tồn tại trong trường.")

        qr_token = f"QR-{student_code}-{secrets.token_hex(4).upper()}"
        conn.execute("""
            INSERT INTO students (school_id, class_id, student_code, full_name, dob, gender,
                                  parent_phone, parent_name, qr_token, current_points, is_active)
            VALUES (?,?,?,?,?,?,?,?,?,100,1)
        """, (
            school_id, req.class_id, student_code, req.full_name.strip(), req.dob, req.gender,
            req.parent_phone, req.parent_name, qr_token
        ))
        conn.commit()
        student_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        return {
            "status": "success",
            "message": f"Đã cấp mã học sinh '{student_code}' cho {req.full_name}.",
            "student_id": student_id,
            "student_code": student_code,
            "qr_token": qr_token
        }
    finally:
        conn.close()


@router.post("/{student_id}/face-enroll")
async def enroll_student_faceid(
    school_id: int,
    student_id: int,
    payload: FaceEnrollPayload,
    current: dict = Depends(get_current_user)
):
    """
    Apple FaceID-style Guided Autocapture:
    Saves multi-angle pictures under the student's unique Student Code (<student_code>.jpg)
    Stores both on Backend and Edge camera directories for instant recognition.
    """
    _check_scope(school_id, current)
    conn = get_db()
    try:
        student = conn.execute("SELECT * FROM students WHERE id=? AND school_id=?", (student_id, school_id)).fetchone()
        if not student:
            raise HTTPException(404, "Không tìm thấy học sinh.")
        
        student_code = re.sub(r"[^a-zA-Z0-9_-]", "", student["student_code"])
        if not student_code:
            raise HTTPException(400, "Mã học sinh không hợp lệ.")
        
        # 1. Save Primary Frontal Face image as <student_code>.jpg
        face_filename = f"{student_code}.jpg"
        backend_face_path = UPLOAD_DIR / "faces" / face_filename
        _save_b64_image(payload.front_image_b64, backend_face_path)

        # 2. Copy to Edge / PC / Raspberry Pi faces directory for instant recognition!
        edge_face_dir = Path("/home/minhphuc/Diem-danh-STEM/edge/data/faces")
        edge_face_dir.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(str(backend_face_path), str(edge_face_dir / face_filename))
        except Exception as e:
            log.warning(f"Could not copy face photo to edge dir: {e}")

        # 3. Save and copy multi-angle frames (left, right, tilt) for deep multi-angle recognition
        if payload.left_image_b64:
            left_backend = UPLOAD_DIR / "faces" / f"{student_code}_left.jpg"
            _save_b64_image(payload.left_image_b64, left_backend)
            try:
                shutil.copy2(str(left_backend), str(edge_face_dir / f"{student_code}_left.jpg"))
            except Exception as e:
                log.warning(f"Could not copy left face to edge dir: {e}")

        if payload.right_image_b64:
            right_backend = UPLOAD_DIR / "faces" / f"{student_code}_right.jpg"
            _save_b64_image(payload.right_image_b64, right_backend)
            try:
                shutil.copy2(str(right_backend), str(edge_face_dir / f"{student_code}_right.jpg"))
            except Exception as e:
                log.warning(f"Could not copy right face to edge dir: {e}")

        if payload.tilt_image_b64:
            tilt_backend = UPLOAD_DIR / "faces" / f"{student_code}_tilt.jpg"
            _save_b64_image(payload.tilt_image_b64, tilt_backend)
            try:
                shutil.copy2(str(tilt_backend), str(edge_face_dir / f"{student_code}_tilt.jpg"))
            except Exception as e:
                log.warning(f"Could not copy tilt face to edge dir: {e}")

        # Xóa cache vector đặc trưng cũ trên Edge để trạm camera tự động nạp lại embeddings đa góc mới nhất
        cache_npz = edge_face_dir.parent / "faces_embeddings.npz"
        if cache_npz.exists():
            try:
                cache_npz.unlink()
            except Exception:
                pass
        edge_face_dir.touch(exist_ok=True)

        face_url = f"/uploads/faces/{face_filename}"
        conn.execute(
            "UPDATE students SET face_photo_url=?, face_approved='APPROVED', updated_at=datetime('now','localtime') WHERE id=?",
            (face_url, student_id)
        )
        conn.commit()

        return {
            "status": "success",
            "message": f"FaceID của học sinh '{student['full_name']}' ({student_code}) đã thu thập và lưu trữ thành công!",
            "student_code": student_code,
            "face_photo_url": face_url,
            "face_approved": "APPROVED",
            "files_saved": [
                f"/uploads/faces/{face_filename}",
                f"edge/data/faces/{face_filename}"
            ]
        }
    finally:
        conn.close()


@router.put("/{student_id}/face-approval")
async def update_face_approval(
    school_id: int,
    student_id: int,
    req: UpdateFaceApproval,
    current: dict = Depends(require_role("TEACHER", "HEADMASTER", "ADMIN"))
):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        conn.execute(
            "UPDATE students SET face_approved=?, updated_at=datetime('now','localtime') WHERE id=? AND school_id=?",
            (req.status, student_id, school_id)
        )
        conn.commit()
        return {"status": "success", "message": f"Đã cập nhật trạng thái ảnh: {req.status}"}
    finally:
        conn.close()


@router.delete("/{student_id}")
async def delete_student(
    school_id: int,
    student_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Xóa mềm học sinh (soft delete) — học sinh không còn hiển thị nhưng dữ liệu vẫn được lưu."""
    _check_scope(school_id, current)
    conn = get_db()
    try:
        student = conn.execute(
            "SELECT id, full_name FROM students WHERE id=? AND school_id=? AND is_deleted=0",
            (student_id, school_id)
        ).fetchone()
        if not student:
            raise HTTPException(404, "Không tìm thấy học sinh.")

        conn.execute(
            "UPDATE students SET is_deleted=1, deleted_at=datetime('now','localtime') WHERE id=?",
            (student_id,)
        )
        conn.commit()
        log.info(f"[STUDENTS] Soft-deleted student #{student_id} ({student['full_name']}) at school #{school_id}")
        return {"status": "success", "message": f"Đã xóa học sinh '{student['full_name']}' khỏi hệ thống."}
    finally:
        conn.close()
