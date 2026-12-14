"""
app/core/security.py — Password hashing (PBKDF2-HMAC-SHA256) + JWT (PyJWT / RFC 7519)
Standard cryptographic implementations with timing attack defense and claim type validation.
"""
import base64
import hashlib
import hmac
import io
import secrets
import time
import os
import jwt
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageFile, ImageOps

from app.config import (
    JWT_SECRET,
    JWT_ALGORITHM,
    JWT_EXPIRE_HOURS,
    PBKDF2_ITERATIONS,
    PBKDF2_LEGACY_ITERATIONS,
    PBKDF2_HASH,
    JWT_REFRESH_EXPIRE_DAYS,
    MAX_UPLOAD_MB,
)

# Chặn tấn công Decompression Bomb / Pixel Flood làm tràn RAM VPS (tối đa 25 Megapixels)
MAX_IMAGE_PIXELS = 25_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
ImageFile.LOAD_TRUNCATED_IMAGES = True


# ─────────────────────────────────────────────────
# PASSWORD HASHING (NIST PBKDF2-HMAC-SHA256)
# ─────────────────────────────────────────────────
def generate_salt(n_bytes: int = 16) -> str:
    return secrets.token_hex(n_bytes)


def _pbkdf2_hex(password: str, salt: str, iterations: int) -> str:
    dk = hashlib.pbkdf2_hmac(
        PBKDF2_HASH,
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    return dk.hex()


def hash_password(password: str, salt: str) -> str:
    """Return versioned PBKDF2-HMAC-SHA256 digest (600,000 iterations)."""
    digest = _pbkdf2_hex(password, salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${digest}"


def verify_password(password: str, salt: str, stored_hash: str) -> bool:
    """Verify password against both versioned and legacy PBKDF2 hashes."""
    if not stored_hash or not salt:
        return False
    if stored_hash.startswith("pbkdf2_sha256$"):
        parts = stored_hash.split("$", 2)
        if len(parts) != 3:
            return False
        try:
            iterations = int(parts[1])
        except ValueError:
            return False
        expected = parts[2]
        return hmac.compare_digest(_pbkdf2_hex(password, salt, iterations), expected)
    # Legacy unversioned hex digest (100,000 iterations)
    return hmac.compare_digest(_pbkdf2_hex(password, salt, PBKDF2_LEGACY_ITERATIONS), stored_hash)


def constant_time_equals(a: str | None, b: str | None) -> bool:
    """Compare two secrets in constant time to prevent timing attacks."""
    if a is None or b is None:
        return False
    return hmac.compare_digest(str(a).encode("utf-8"), str(b).encode("utf-8"))


def validate_password_strength(password: str) -> None:
    """Enforce minimum password policy: >= 8 chars, at least 1 letter and 1 digit."""
    if not password or len(password) < 8:
        raise ValueError("Mật khẩu phải có ít nhất 8 ký tự.")
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ValueError("Mật khẩu phải chứa ít nhất 1 chữ cái và 1 chữ số.")


def sanitize_image_bytes(raw_bytes: bytes, ext: str) -> tuple[bytes, str]:
    """
    Xác thực cấu trúc ảnh thực sự bằng Pillow, chặn Decompression Bomb (>25MP),
    xoay đúng chiều ảnh điện thoại (exif_transpose) và tái mã hóa sạch 100% siêu dữ liệu
    nhạy cảm (tọa độ GPS nhà riêng EXIF, số sê-ri thiết bị, XMP, ICC, dữ liệu nối đuôi polyglot).
    """
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ("JPEG", "PNG", "WEBP"):
                raise ValueError("Định dạng ảnh không hợp lệ (chỉ nhận JPEG, PNG, WEBP).")
            w, h = img.size
            if w <= 0 or h <= 0 or (w * h) > MAX_IMAGE_PIXELS:
                raise ValueError("Kích thước điểm ảnh không hợp lệ hoặc vượt ngưỡng an toàn (25MP).")

            # Giữ đúng chiều ảnh chụp từ điện thoại trước khi xóa sạch EXIF
            transposed = ImageOps.exif_transpose(img)
            clean_buf = io.BytesIO()

            if fmt == "JPEG":
                rgb = transposed.convert("RGB") if transposed.mode not in ("RGB", "L") else transposed
                rgb.save(clean_buf, format="JPEG", quality=92, optimize=True)
                return clean_buf.getvalue(), "jpg"
            if fmt == "PNG":
                clean_img = Image.new(transposed.mode, transposed.size)
                clean_img.putdata(list(transposed.getdata()))
                if transposed.mode == "P" and transposed.getpalette():
                    clean_img.putpalette(transposed.getpalette())
                clean_img.save(clean_buf, format="PNG", optimize=True)
                return clean_buf.getvalue(), "png"
            # WEBP
            clean_webp = transposed.convert("RGBA" if "A" in transposed.mode else "RGB")
            clean_webp.save(clean_buf, format="WEBP", quality=90)
            return clean_buf.getvalue(), "webp"
    except Image.DecompressionBombError as exc:
        raise ValueError("Ảnh có độ phân giải quá lớn (nghi vấn Decompression Bomb).") from exc
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Tệp tải lên không phải là ảnh hợp lệ hoặc đã bị hỏng.") from exc


def decode_and_validate_image_b64(
    data_b64: str,
    max_mb: float = MAX_UPLOAD_MB,
    strip_metadata: bool = True,
) -> tuple[bytes, str]:
    """
    Decode base64 image payload, enforce size limit, validate JPEG/PNG/WEBP magic bytes,
    and strip EXIF GPS/device metadata + polyglot payloads by re-encoding clean pixels.
    Returns (clean_bytes, extension). Raises ValueError on invalid input or size overflow.
    """
    if not data_b64 or not isinstance(data_b64, str):
        raise ValueError("Thiếu dữ liệu ảnh.")
    raw_b64 = data_b64.split(",", 1)[1] if "," in data_b64 else data_b64
    max_bytes = int(max_mb * 1024 * 1024)
    # Quick pre-check before decoding huge base64 strings
    if len(raw_b64) > (max_bytes * 4 // 3) + 1024:
        raise ValueError(f"Ảnh vượt quá kích thước cho phép ({max_mb}MB).")
    try:
        raw_bytes = base64.b64decode(raw_b64, validate=True)
    except Exception:
        # Fallback without strict validate in case of whitespace/padding
        try:
            raw_bytes = base64.b64decode(raw_b64 + "==")
        except Exception as exc:
            raise ValueError("Dữ liệu ảnh base64 không hợp lệ.") from exc
    if len(raw_bytes) > max_bytes:
        raise ValueError(f"Ảnh vượt quá kích thước cho phép ({max_mb}MB).")

    ext = None
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        ext = "jpg"
    elif raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = "png"
    elif len(raw_bytes) >= 12 and raw_bytes.startswith(b"RIFF") and raw_bytes[8:12] == b"WEBP":
        ext = "webp"
    if not ext:
        raise ValueError("Định dạng ảnh không được hỗ trợ (chỉ nhận JPEG, PNG, WEBP).")

    if strip_metadata:
        return sanitize_image_bytes(raw_bytes, ext)
    return raw_bytes, ext


async def read_upload_file_limited(
    upload_file: UploadFile,
    max_bytes: int,
    chunk_size: int = 65536,
) -> bytes:
    """
    Đọc luồng UploadFile theo từng khối nhỏ (64KB) và ngắt ngay lập tức với HTTP 413
    nếu vượt quá max_bytes, bảo vệ VPS không bị tràn RAM (OOM) khi nhận tệp khổng lồ.
    """
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload_file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Dung lượng tệp vượt quá giới hạn an toàn ({max_bytes // (1024 * 1024)}MB).",
            )
        chunks.append(chunk)
    return b"".join(chunks)


# ─────────────────────────────────────────────────
# JWT (PyJWT — RFC 7519 compliant)
# ─────────────────────────────────────────────────
def create_access_token(payload: dict) -> str:
    now = int(time.time())
    claims = {
        **payload,
        "iat": now,
        "exp": now + JWT_EXPIRE_HOURS * 3600,
        "type": "access",
    }
    return jwt.encode(claims, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """
    Returns decoded payload dict or None if invalid/expired.
    Validates that token type is access (prevents refresh token reuse).
    """
    try:
        claims = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "iat"]},
        )
        if claims.get("type") not in ("access", None):
            return None
        return claims
    except (jwt.PyJWTError, Exception):
        return None


# ─────────────────────────────────────────────────
# REFRESH TOKEN (JTI-based, revocable)
# ─────────────────────────────────────────────────
def create_refresh_token(user_id: int) -> tuple[str, str]:
    """Return (refresh_token_str, jti). Store jti in DB to allow revocation."""
    jti = secrets.token_urlsafe(32)
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "user_id": user_id,
        "jti": jti,
        "type": "refresh",
        "iat": now,
        "exp": now + JWT_REFRESH_EXPIRE_DAYS * 86400,
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token, jti


def decode_refresh_token(token: str) -> dict | None:
    """Decode refresh token — enforces type=='refresh'."""
    try:
        claims = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "iat"]},
        )
        if claims.get("type") != "refresh":
            return None
        return claims
    except (jwt.PyJWTError, Exception):
        return None


def create_access_token_with_jti(payload: dict) -> tuple[str, str]:
    """Create access token with unique jti for tracking and blacklist support."""
    jti = secrets.token_urlsafe(16)
    now = int(time.time())
    exp = now + JWT_EXPIRE_HOURS * 3600
    claims = {
        **payload,
        "iat": now,
        "exp": exp,
        "jti": jti,
        "type": "access",
    }
    token = jwt.encode(claims, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token, jti

