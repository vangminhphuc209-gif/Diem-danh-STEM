"""
tests/test_vps_upload_security.py — Kiểm thử toàn diện nâng cấp bảo mật tải tệp & vận hành VPS:
  1. Tự động xóa siêu dữ liệu EXIF (GPS/thiết bị) & cắt bỏ mã độc nối đuôi (polyglot) trên ảnh tải lên.
  2. Chặn tệp âm thanh/video RIFF (.wav/.avi) giả mạo ảnh WEBP.
  3. Chặn tài liệu giả mạo chữ ký (%PDF-), ZIP Bomb và XML Entity Bomb (XXE) trong .docx.
  4. Mã hóa AES-256-GCM trên đĩa (STEMENC1) đối với ảnh CCCD (idcard_*) và bản sao lưu nóng DB (.db.gz.enc).
  5. Chính sách Default-Deny trên /uploads/*, chặn định dạng thực thi (.html/.svg/.js), cô lập đa trường
     cho báo cáo CSV (/uploads/reports/*), ảnh khuôn mặt phẳng (/uploads/faces/{code}.jpg) và bảng tin (/api/v1/posts).
  6. Quyền được lãng quên (Right to Erasure): xóa sạch cả bản ghi mẫu lẫn tệp ảnh vật lý trên đĩa.
  7. Bảo mật VPS Reverse Proxy: cờ Secure cho cookie qua X-Forwarded-Proto: https, CSP/COOP headers,
     chặn vượt ngưỡng Content-Length (413), chống SSRF vào Cloud Metadata (169.254.169.254) / dịch vụ nội bộ,
     và chống CSV Formula Injection.
"""
import base64
import io
import uuid
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from app.config import UPLOAD_DIR
from app.core.crypto import MAGIC_HEADER, is_encrypted_bytes
from app.core.security import create_access_token, decode_and_validate_image_b64, generate_salt, hash_password
from app.database import get_db
from app.services.backup_service import DatabaseBackupService
from app.services.report_service import sanitize_csv_cell, sanitize_csv_row
from app.services.rule_parser_service import extract_text_from_file_bytes
from edge.net_discovery import validate_safe_camera_url


def _make_jpeg_with_exif_and_polyglot() -> str:
    """Tạo ảnh JPEG thật có gắn thẻ EXIF giả lập tọa độ GPS/camera + nối đuôi chuỗi <script>."""
    img = Image.new("RGB", (32, 32), color=(40, 120, 200))
    exif = img.getexif()
    # Tag 0x010F = Make, 0x0110 = Model, 0x010E = ImageDescription (chứa chuỗi nhạy cảm giả lập GPS)
    exif[0x010F] = "SECRET_PHONE_SERIAL_998877"
    exif[0x010E] = "GPS_HOME_21.028511_105.804817"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    polyglot_bytes = buf.getvalue() + b"<script>alert('XSS_POLYGLOT')</script>"
    assert b"SECRET_PHONE_SERIAL_998877" in polyglot_bytes
    assert b"GPS_HOME_21.028511" in polyglot_bytes
    assert b"<script>" in polyglot_bytes
    return "data:image/jpeg;base64," + base64.b64encode(polyglot_bytes).decode("ascii")


def _token_for(uid: int, role: str, school_id: int = 1, **extra) -> str:
    return create_access_token({
        "sub": str(uid),
        "user_id": uid,
        "school_id": school_id,
        "role": role,
        "username": f"u_{uid}",
        "full_name": f"User {uid}",
        **extra,
    })


def test_exif_gps_and_polyglot_stripped_on_upload(client):
    dirty_b64 = _make_jpeg_with_exif_and_polyglot()
    clean_bytes, ext = decode_and_validate_image_b64(dirty_b64)
    assert ext == "jpg"
    assert clean_bytes.startswith(b"\xff\xd8\xff")
    assert b"SECRET_PHONE_SERIAL_998877" not in clean_bytes
    assert b"GPS_HOME_21.028511" not in clean_bytes
    assert b"<script>" not in clean_bytes


def test_riff_wav_masquerading_as_webp_rejected(client, auth_header):
    fake_wav = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00"
    b64 = "data:image/webp;base64," + base64.b64encode(fake_wav).decode("ascii")
    res = client.post("/api/v1/auth/me/avatar", json={"image_b64": b64}, headers=auth_header)
    assert res.status_code == 422


def test_document_upload_blocks_xxe_zipbomb_and_fake_pdf():
    # 1. Tệp giả danh .pdf nhưng không có magic header %PDF-
    with pytest.raises(ValueError, match="PDF"):
        extract_text_from_file_bytes(b"<html>not a pdf</html>", "rules.pdf")

    # 2. Tệp .txt chứa mã nhị phân NUL byte
    with pytest.raises(ValueError, match="nhị phân"):
        extract_text_from_file_bytes(b"MZ\x90\x00\x03\x00binary_exe", "rules.txt")

    # 3. Tệp .docx chứa thực thể XXE / XML Entity Bomb (Billion Laughs)
    xxe_buf = io.BytesIO()
    with zipfile.ZipFile(xxe_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><w:document>&xxe;</w:document>',
        )
    with pytest.raises(ValueError, match="XXE"):
        extract_text_from_file_bytes(xxe_buf.getvalue(), "evil_xxe.docx")

    # 4. Tệp .docx có tỷ lệ nén bất thường (>100:1 và >1MB — ZIP Bomb)
    bomb_buf = io.BytesIO()
    with zipfile.ZipFile(bomb_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", "<w:document>" + ("A" * (2 * 1024 * 1024)) + "</w:document>")
    with pytest.raises(ValueError, match="ZIP Bomb"):
        extract_text_from_file_bytes(bomb_buf.getvalue(), "zip_bomb.docx")


def test_id_card_encrypted_at_rest_and_cross_school_staff_blocked(client):
    uid_suffix = uuid.uuid4().hex[:6]
    conn = get_db()
    salt = generate_salt()
    pw = hash_password("SecurePass@2026", salt)
    stu_uid = tea_s1_uid = tea_s2_uid = None
    created_file: Path | None = None
    try:
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (1, 'sch-sec-1', 'Trường 1', 'ACTIVE')")
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (2, 'sch-sec-2', 'Trường 2', 'ACTIVE')")
        stu_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (1, ?, ?, ?, 'HS CCCD', 'STUDENT', 'ACTIVE')",
            (f"stu_cccd_{uid_suffix}", pw, salt),
        ).lastrowid
        tea_s1_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (1, ?, ?, ?, 'GV Trường 1', 'TEACHER', 'ACTIVE')",
            (f"tea1_cccd_{uid_suffix}", pw, salt),
        ).lastrowid
        tea_s2_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (2, ?, ?, ?, 'GV Trường 2', 'TEACHER', 'ACTIVE')",
            (f"tea2_cccd_{uid_suffix}", pw, salt),
        ).lastrowid
        conn.commit()

        stu_tok = _token_for(stu_uid, "STUDENT", school_id=1)
        tea1_tok = _token_for(tea_s1_uid, "TEACHER", school_id=1)
        tea2_tok = _token_for(tea_s2_uid, "TEACHER", school_id=2)

        jpeg_b64 = _make_jpeg_with_exif_and_polyglot()
        res = client.post(
            "/api/v1/auth/verify/submit-id-card",
            json={"school_id": 1, "doc_type": "CCCD", "doc_data_url": jpeg_b64},
            headers={"Authorization": f"Bearer {stu_tok}"},
        )
        assert res.status_code == 200, res.text

        u_row = conn.execute("SELECT verification_doc_url FROM users WHERE id=?", (stu_uid,)).fetchone()
        doc_url = u_row["verification_doc_url"]
        assert doc_url.startswith("/uploads/idcard_")
        created_file = UPLOAD_DIR / doc_url.removeprefix("/uploads/")
        assert created_file.is_file()

        # Kiểm tra dữ liệu trên đĩa VPS đã được mã hóa AES-256-GCM (không phải JPEG thô!)
        disk_bytes = created_file.read_bytes()
        assert is_encrypted_bytes(disk_bytes)
        assert disk_bytes.startswith(MAGIC_HEADER)
        assert not disk_bytes.startswith(b"\xff\xd8\xff")

        # Chủ sở hữu và GV cùng trường xem được ảnh giải mã hợp lệ + đã sạch EXIF GPS
        r_owner = client.get(doc_url, headers={"Authorization": f"Bearer {stu_tok}"})
        assert r_owner.status_code == 200
        assert r_owner.content.startswith(b"\xff\xd8\xff")
        assert b"GPS_HOME_21.028511" not in r_owner.content
        assert "sandbox" in r_owner.headers.get("content-security-policy", "")

        r_same_school_staff = client.get(doc_url, headers={"Authorization": f"Bearer {tea1_tok}"})
        assert r_same_school_staff.status_code == 200

        # Giáo viên trường khác bị chặn tuyệt đối (403)
        r_other_school_staff = client.get(doc_url, headers={"Authorization": f"Bearer {tea2_tok}"})
        assert r_other_school_staff.status_code == 403
    finally:
        if created_file and created_file.exists():
            created_file.unlink(missing_ok=True)
        for uid in (stu_uid, tea_s1_uid, tea_s2_uid):
            if uid:
                conn.execute("DELETE FROM users WHERE id=?", (uid,))
        conn.commit()
        conn.close()


def test_encrypted_hot_database_backup_roundtrip():
    result = DatabaseBackupService.create_hot_backup(compress=True, encrypt=True)
    assert result["success"] is True
    assert result["encrypted"] is True
    backup_path = Path(result["path"])
    try:
        assert backup_path.name.endswith(".db.gz.enc")
        raw_on_disk = backup_path.read_bytes()
        assert is_encrypted_bytes(raw_on_disk)
        assert b"SQLite format 3" not in raw_on_disk

        restored_sqlite = DatabaseBackupService.read_decrypted_backup(backup_path)
        assert restored_sqlite.startswith(b"SQLite format 3\x00")
    finally:
        backup_path.unlink(missing_ok=True)


def test_default_deny_uploads_reports_and_cross_school_flat_face(client):
    uid_suffix = uuid.uuid4().hex[:6]
    code_s1 = f"SECFACE{uid_suffix.upper()}"
    conn = get_db()
    salt = generate_salt()
    pw = hash_password("SecurePass@2026", salt)

    evil_html = UPLOAD_DIR / f"evil_{uid_suffix}.html"
    unclassified = UPLOAD_DIR / f"secret_notes_{uid_suffix}.txt"
    rep_s1 = UPLOAD_DIR / "reports" / f"attendance_1_2026-12-01_2026-12-13_{uid_suffix}.csv"
    flat_face = UPLOAD_DIR / "faces" / f"{code_s1}.jpg"

    stu_uid = tea1_uid = tea2_uid = stu_row_id = cam2_id = None
    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        (UPLOAD_DIR / "reports").mkdir(parents=True, exist_ok=True)
        (UPLOAD_DIR / "faces").mkdir(parents=True, exist_ok=True)

        evil_html.write_text("<script>alert(1)</script>", encoding="utf-8")
        unclassified.write_text("internal data", encoding="utf-8")
        rep_s1.write_text("col1,col2\n1,2\n", encoding="utf-8")
        flat_face.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 64 + b"\xff\xd9")

        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (1, 'sch-sec-1', 'Trường 1', 'ACTIVE')")
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (2, 'sch-sec-2', 'Trường 2', 'ACTIVE')")
        stu_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (1, ?, ?, ?, 'HS 1', 'STUDENT', 'ACTIVE')",
            (f"stu_dd_{uid_suffix}", pw, salt),
        ).lastrowid
        tea1_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (1, ?, ?, ?, 'GV 1', 'TEACHER', 'ACTIVE')",
            (f"tea1_dd_{uid_suffix}", pw, salt),
        ).lastrowid
        tea2_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (2, ?, ?, ?, 'GV 2', 'TEACHER', 'ACTIVE')",
            (f"tea2_dd_{uid_suffix}", pw, salt),
        ).lastrowid
        stu_row_id = conn.execute(
            "INSERT INTO students (user_id, school_id, student_code, full_name, qr_token, is_active, is_deleted) VALUES (?, 1, ?, 'HS 1', ?, 1, 0)",
            (stu_uid, code_s1, f"QR-{code_s1}"),
        ).lastrowid
        cam2_id = conn.execute(
            "INSERT INTO camera_stations (school_id, name, secret_key) VALUES (2, 'Cam Trường 2', ?)",
            (f"CAM2-KEY-{uid_suffix}",),
        ).lastrowid
        conn.commit()

        h_stu = {"Authorization": f"Bearer {_token_for(stu_uid, 'STUDENT', school_id=1)}"}
        h_tea1 = {"Authorization": f"Bearer {_token_for(tea1_uid, 'TEACHER', school_id=1)}"}
        h_tea2 = {"Authorization": f"Bearer {_token_for(tea2_uid, 'TEACHER', school_id=2)}"}
        h_admin = {"Authorization": f"Bearer {_token_for(999999, 'ADMIN', school_id=1)}"}

        # 1. Tệp .html bị chặn tuyệt đối kể cả với Super Admin
        assert client.get(f"/uploads/{evil_html.name}", headers=h_admin).status_code == 403

        # 2. Tệp chưa phân loại bị chặn mặc định (401 chưa login, 403 với GV/HS)
        assert client.get(f"/uploads/{unclassified.name}").status_code == 401
        assert client.get(f"/uploads/{unclassified.name}", headers=h_tea1).status_code == 403

        # 3. Báo cáo CSV chỉ cho phép cán bộ CÙNG TRƯỜNG
        assert client.get(f"/uploads/reports/{rep_s1.name}", headers=h_stu).status_code == 403
        assert client.get(f"/uploads/reports/{rep_s1.name}", headers=h_tea2).status_code == 403
        assert client.get(f"/uploads/reports/{rep_s1.name}", headers=h_tea1).status_code == 200

        # 4. Ảnh khuôn mặt phẳng /uploads/faces/{code}.jpg chặn GV trường 2 và Camera trường 2
        assert client.get(f"/uploads/faces/{code_s1}.jpg", headers=h_tea1).status_code == 200
        assert client.get(f"/uploads/faces/{code_s1}.jpg", headers=h_tea2).status_code == 403
        assert client.get(
            f"/uploads/faces/{code_s1}.jpg",
            params={"school_id": 2, "camera_id": cam2_id, "secret_key": f"CAM2-KEY-{uid_suffix}"},
        ).status_code == 403
    finally:
        for f in (evil_html, unclassified, rep_s1, flat_face):
            f.unlink(missing_ok=True)
        if cam2_id:
            conn.execute("DELETE FROM camera_stations WHERE id=?", (cam2_id,))
        if stu_row_id:
            conn.execute("DELETE FROM students WHERE id=?", (stu_row_id,))
        for uid in (stu_uid, tea1_uid, tea2_uid):
            if uid:
                conn.execute("DELETE FROM users WHERE id=?", (uid,))
        conn.commit()
        conn.close()


def test_posts_require_auth_and_enforce_school_isolation(client):
    uid_suffix = uuid.uuid4().hex[:6]
    conn = get_db()
    salt = generate_salt()
    pw = hash_password("SecurePass@2026", salt)
    tea1_uid = tea2_uid = post_id = None
    try:
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (1, 'sch-sec-1', 'Trường 1', 'ACTIVE')")
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (2, 'sch-sec-2', 'Trường 2', 'ACTIVE')")
        tea1_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (1, ?, ?, ?, 'GV 1', 'TEACHER', 'ACTIVE')",
            (f"tea1_post_{uid_suffix}", pw, salt),
        ).lastrowid
        tea2_uid = conn.execute(
            "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status) VALUES (2, ?, ?, ?, 'GV 2', 'TEACHER', 'ACTIVE')",
            (f"tea2_post_{uid_suffix}", pw, salt),
        ).lastrowid
        conn.commit()

        h_tea1 = {"Authorization": f"Bearer {_token_for(tea1_uid, 'TEACHER', school_id=1)}"}
        h_tea2 = {"Authorization": f"Bearer {_token_for(tea2_uid, 'TEACHER', school_id=2)}"}

        # Chưa đăng nhập không được đọc bảng tin nội bộ trường
        assert client.get("/api/v1/posts?school_id=1").status_code == 401

        # GV trường 1 đăng thông báo
        r_create = client.post("/api/v1/posts", json={"school_id": 1, "content": "Thông báo nội bộ trường 1"}, headers=h_tea1)
        assert r_create.status_code == 200
        post_id = r_create.json()["data"]["id"]

        # GV trường 2 không được đọc bảng tin trường 1 hoặc bình luận chéo trường
        assert client.get("/api/v1/posts?school_id=1", headers=h_tea2).status_code == 403
        assert client.post(f"/api/v1/posts/{post_id}/comments", json={"content": "Cross-school comment"}, headers=h_tea2).status_code == 403
    finally:
        if post_id:
            conn.execute("DELETE FROM post_comments WHERE post_id=?", (post_id,))
            conn.execute("DELETE FROM posts WHERE id=?", (post_id,))
        for uid in (tea1_uid, tea2_uid):
            if uid:
                conn.execute("DELETE FROM users WHERE id=?", (uid,))
        conn.commit()
        conn.close()


def test_biometric_erasure_deletes_physical_files_and_samples(client):
    uid_suffix = uuid.uuid4().hex[:6]
    code = f"ERASE{uid_suffix.upper()}"
    conn = get_db()
    stu_id = None
    scoped_dir = UPLOAD_DIR / "faces" / "1" / code
    flat_file = UPLOAD_DIR / "faces" / f"{code}.jpg"
    try:
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (1, 'sch-sec-1', 'Trường 1', 'ACTIVE')")
        stu_id = conn.execute(
            "INSERT INTO students (school_id, student_code, full_name, qr_token, face_photo_url, face_approved, is_active, is_deleted) VALUES (1, ?, 'HS Xóa Sinh Trắc', ?, ?, 'APPROVED', 1, 0)",
            (code, f"QR-{code}", f"/uploads/faces/1/{code}/sample_0_center.jpg"),
        ).lastrowid
        conn.execute(
            "INSERT INTO student_face_samples (student_id, school_id, sample_index, angle_type, image_url) VALUES (?, 1, 0, 'CENTER', ?)",
            (stu_id, f"/uploads/faces/1/{code}/sample_0_center.jpg"),
        )
        conn.commit()

        scoped_dir.mkdir(parents=True, exist_ok=True)
        sample_file = scoped_dir / "sample_0_center.jpg"
        sample_file.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 32 + b"\xff\xd9")
        flat_file.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 32 + b"\xff\xd9")

        hm_headers = {"Authorization": f"Bearer {_token_for(888881, 'HEADMASTER', school_id=1)}"}
        res = client.delete(f"/api/v1/s/1/compliance/biometric/{stu_id}", headers=hm_headers)
        assert res.status_code == 200, res.text
        assert res.json()["removed_files"] >= 2
        assert not sample_file.exists()
        assert not flat_file.exists()

        rem = conn.execute("SELECT COUNT(*) FROM student_face_samples WHERE student_id=?", (stu_id,)).fetchone()[0]
        assert rem == 0
    finally:
        if flat_file.exists():
            flat_file.unlink(missing_ok=True)
        if scoped_dir.exists():
            for p in scoped_dir.glob("*"):
                p.unlink(missing_ok=True)
            scoped_dir.rmdir()
        if stu_id:
            conn.execute("DELETE FROM biometric_consent_records WHERE student_id=?", (stu_id,))
            conn.execute("DELETE FROM student_face_samples WHERE student_id=?", (stu_id,))
            conn.execute("DELETE FROM students WHERE id=?", (stu_id,))
            conn.commit()
        conn.close()


def test_proxy_https_secure_cookie_csp_and_oversized_body_guard(client, auth_header):
    from types import SimpleNamespace
    from app.core.rate_limit import is_https_request

    # 1a. Kiểm tra logic nhận diện Reverse Proxy tin cậy (Nginx 127.0.0.1 / Docker 172.18.x.x) vs giả mạo từ IP ngoài
    trusted_nginx_req = SimpleNamespace(
        url=SimpleNamespace(scheme="http"),
        client=SimpleNamespace(host="172.18.0.2"),
        headers={"x-forwarded-proto": "https"},
    )
    assert is_https_request(trusted_nginx_req) is True

    spoofed_external_req = SimpleNamespace(
        url=SimpleNamespace(scheme="http"),
        client=SimpleNamespace(host="203.0.113.55"),
        headers={"x-forwarded-proto": "https"},
    )
    assert is_https_request(spoofed_external_req) is False

    # 1b. Khi đi qua HTTPS proxy (ví dụ Cloudflare cf-visitor), cookie /uploads phải bật cờ Secure + HSTS + CSP + COOP
    client.cookies.clear()
    r = client.get(
        "/api/v1/auth/me",
        headers={**auth_header, "cf-visitor": '{"scheme":"https"}', "X-Forwarded-Proto": "https"},
    )
    assert r.status_code == 200
    set_cookie = r.headers.get("set-cookie", "")
    assert "Secure" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "max-age=" in r.headers.get("strict-transport-security", "")
    assert "frame-ancestors 'none'" in r.headers.get("content-security-policy", "")
    assert r.headers.get("cross-origin-opener-policy") == "same-origin"
    client.cookies.clear()

    # 2. Request khai báo Content-Length vượt ngưỡng 25MB bị chặn ngay ở middleware với HTTP 413
    r_huge = client.post(
        "/api/v1/auth/login",
        content=b"{}",
        headers={"Content-Type": "application/json", "Content-Length": str(30 * 1024 * 1024)},
    )
    assert r_huge.status_code == 413


def test_ssrf_camera_url_blocking_and_csv_formula_sanitization():
    # 1. SSRF: chặn Cloud Metadata, Loopback, Internal Containers & Database/SSH ports
    for dangerous_url in (
        "rtsp://169.254.169.254:80/latest/meta-data/",
        "http://169.254.169.254/latest/meta-data/iam/",
        "rtsp://127.0.0.1:554/live",
        "http://localhost:8000/health",
        "rtsp://postgres:5432/db",
        "rtsp://redis:6379/0",
        "rtsp://192.168.1.10:22/ssh",
        "file:///etc/passwd",
    ):
        with pytest.raises(ValueError):
            validate_safe_camera_url(dangerous_url)

    # IP Camera hợp lệ trong mạng LAN trường học vẫn hoạt động bình thường
    validate_safe_camera_url("rtsp://admin:Pass2026@192.168.1.50:554/Streaming/Channels/101")
    validate_safe_camera_url("0")

    # 2. CSV Formula Injection: khóa công thức độc hại nhưng giữ nguyên số âm hợp lệ
    assert sanitize_csv_cell("=cmd|' /C calc'!A0") == "'=cmd|' /C calc'!A0"
    assert sanitize_csv_cell("+HYPERLINK(\"http://evil.tld\")") == "'+HYPERLINK(\"http://evil.tld\")"
    assert sanitize_csv_cell("@SUM(1+1)") == "'@SUM(1+1)"
    assert sanitize_csv_cell("-5") == "-5"
    assert sanitize_csv_row(["HS01", "=1+1", -2]) == ["HS01", "'=1+1", -2]
