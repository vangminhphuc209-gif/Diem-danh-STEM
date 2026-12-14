"""
app/core/crypto.py — Authenticated Encryption at Rest (AES-256-GCM) & OS File Hardening

Bảo vệ dữ liệu nhạy cảm của người dùng lưu trữ trên ổ cứng VPS (ảnh CCCD/giấy tờ tùy thân,
bản sao lưu cơ sở dữ liệu...) bằng thuật toán AES-256-GCM (chuẩn NIST SP 800-38D):
  - Khóa mã hóa 256-bit được dẫn xuất qua HKDF-SHA256 từ DATA_ENCRYPTION_KEY
    (hoặc fallback sang JWT_SECRET nếu chưa cấu hình khóa riêng).
  - Tệp mã hóa có header định danh `STEMENC1` + 12-byte random nonce + ciphertext + 16-byte GCM tag.
  - Tương thích ngược hoàn toàn: các tệp cũ chưa có header `STEMENC1` vẫn đọc bình thường.
  - Phân quyền hệ điều hành chặt chẽ trên Linux VPS: thư mục `0700`, tệp nhạy cảm `0600`.
"""
from __future__ import annotations

import os
import stat
import logging
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import DATA_ENCRYPTION_KEY, JWT_SECRET

log = logging.getLogger("stem.crypto")

MAGIC_HEADER = b"STEMENC1"
NONCE_SIZE = 12
_HKDF_SALT = b"edusams-vps-at-rest-v1"
_HKDF_INFO = b"edusams-aes256gcm-storage"


def _derive_aes256_key() -> bytes:
    """Derive a deterministic 32-byte AES-256 key from configured secret material."""
    raw_secret = (DATA_ENCRYPTION_KEY or JWT_SECRET or "").encode("utf-8")
    if not raw_secret:
        raise RuntimeError("Missing secret key material for at-rest encryption.")
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=_HKDF_SALT,
        info=_HKDF_INFO,
    )
    return hkdf.derive(raw_secret)


def is_encrypted_bytes(data: bytes) -> bool:
    """Check whether a byte buffer carries the STEMENC1 encrypted header."""
    return isinstance(data, (bytes, bytearray)) and len(data) > len(MAGIC_HEADER) + NONCE_SIZE + 16 and bytes(data[:len(MAGIC_HEADER)]) == MAGIC_HEADER


def encrypt_bytes(plaintext: bytes, aad: bytes = b"") -> bytes:
    """Encrypt arbitrary bytes with AES-256-GCM and prepend MAGIC_HEADER + 12-byte nonce."""
    if not isinstance(plaintext, (bytes, bytearray)):
        raise TypeError("plaintext must be bytes")
    key = _derive_aes256_key()
    nonce = os.urandom(NONCE_SIZE)
    ct = AESGCM(key).encrypt(nonce, bytes(plaintext), aad or None)
    return MAGIC_HEADER + nonce + ct


def decrypt_bytes(payload: bytes, aad: bytes = b"") -> bytes:
    """
    Decrypt AES-256-GCM payload if it starts with MAGIC_HEADER.
    Transparently returns original bytes for legacy unencrypted files.
    """
    if not is_encrypted_bytes(payload):
        return bytes(payload)
    raw = bytes(payload)
    header_len = len(MAGIC_HEADER)
    nonce = raw[header_len:header_len + NONCE_SIZE]
    ct = raw[header_len + NONCE_SIZE:]
    key = _derive_aes256_key()
    return AESGCM(key).decrypt(nonce, ct, aad or None)


def harden_permissions(path: Path, is_dir: bool = False) -> None:
    """
    Enforce least-privilege POSIX permissions on Linux VPS:
      - Directories: 0o700 (drwx------)
      - Files:       0o600 (-rw-------)
    Safe no-op on filesystems that do not support POSIX chmod.
    """
    try:
        if os.name != "nt":
            mode = (stat.S_IRWXU) if is_dir else (stat.S_IRUSR | stat.S_IWUSR)
            os.chmod(path, mode)
    except Exception as exc:
        log.debug(f"[CRYPTO] Could not chmod {path}: {exc}")


def ensure_private_dir(directory: Path) -> Path:
    """Create directory if needed and apply 0o700 permissions on POSIX VPS."""
    directory.mkdir(parents=True, exist_ok=True)
    harden_permissions(directory, is_dir=True)
    return directory


def write_private_file(path: Path, content: bytes, encrypt: bool = False, aad: bytes = b"") -> None:
    """
    Atomically write sensitive file via temporary sibling and enforce 0o600 permissions.
    Optionally encrypts content at rest with AES-256-GCM.
    """
    ensure_private_dir(path.parent)
    out_bytes = encrypt_bytes(content, aad=aad) if encrypt else bytes(content)
    tmp_path = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    try:
        with open(tmp_path, "wb") as f:
            f.write(out_bytes)
        harden_permissions(tmp_path, is_dir=False)
        os.replace(tmp_path, path)
        harden_permissions(path, is_dir=False)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def read_maybe_encrypted_file(path: Path, aad: bytes = b"") -> bytes:
    """Read file from disk and transparently decrypt if encrypted with STEMENC1."""
    raw = path.read_bytes()
    return decrypt_bytes(raw, aad=aad)
