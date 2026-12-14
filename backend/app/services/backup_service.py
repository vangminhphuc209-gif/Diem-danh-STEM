"""
app/services/backup_service.py — Dịch vụ Sao Lưu & Bảo Trì Cơ Sở Dữ Liệu Tự Động
Hỗ trợ Hot Backup (sao lưu nóng thời gian thực không cần ngắt hệ thống) với SQLite,
nén Gzip tiết kiệm 80% dung lượng đĩa và tự động xoay vòng lưu trữ (retention).
"""
import os
import gzip
import shutil
import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
from app.config import DB_PATH, ENCRYPT_BACKUPS
from app.core.crypto import ensure_private_dir, harden_permissions, write_private_file, read_maybe_encrypted_file

log = logging.getLogger("stem.backup")

BACKUP_DIR = DB_PATH.parent / "backups"
MAX_BACKUPS = 14  # Giữ tối đa 14 bản sao lưu gần nhất


class DatabaseBackupService:
    @staticmethod
    def _ensure_backup_dir() -> Path:
        return ensure_private_dir(BACKUP_DIR)

    @classmethod
    def create_hot_backup(cls, compress: bool = True, encrypt: bool | None = None) -> Dict[str, Any]:
        """
        Thực hiện Hot Backup online an toàn bằng sqlite3.Connection.backup.
        Không chặn các kết nối ghi/đọc điểm danh đang diễn ra.
        Tự động mã hóa AES-256-GCM trên ổ cứng VPS và đặt quyền truy cập 0600.
        """
        if encrypt is None:
            encrypt = ENCRYPT_BACKUPS
        backup_dir = cls._ensure_backup_dir()
        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_backup_file = backup_dir / f"stem_backup_{now_str}.tmp.db"
        base_ext = ".db.gz" if compress else ".db"
        if encrypt:
            base_ext += ".enc"
        final_file = backup_dir / f"stem_backup_{now_str}{base_ext}"

        source_conn = None
        target_conn = None
        try:
            source_conn = sqlite3.connect(str(DB_PATH), timeout=15.0)
            target_conn = sqlite3.connect(str(temp_backup_file))
            harden_permissions(temp_backup_file, is_dir=False)

            # Hot online copy page-by-page
            with target_conn:
                source_conn.backup(target_conn, pages=100)
            target_conn.close()
            target_conn = None

            orig_size = os.path.getsize(temp_backup_file)

            if compress:
                raw_payload = gzip.compress(temp_backup_file.read_bytes(), compresslevel=6)
            else:
                raw_payload = temp_backup_file.read_bytes()

            if temp_backup_file.exists():
                temp_backup_file.unlink()

            write_private_file(final_file, raw_payload, encrypt=bool(encrypt))
            final_size = os.path.getsize(final_file)

            # Dọn dẹp các bản sao lưu cũ quá giới hạn retention
            pruned_count = cls.prune_old_backups(max_keep=MAX_BACKUPS)

            log.info(
                f"[BACKUP] Đã tạo hot backup thành công: {final_file.name} "
                f"({final_size / (1024*1024):.2f} MB, encrypted={bool(encrypt)})"
            )
            return {
                "success": True,
                "filename": final_file.name,
                "path": str(final_file),
                "original_bytes": orig_size,
                "compressed_bytes": final_size,
                "compressed": compress,
                "encrypted": bool(encrypt),
                "created_at": datetime.now().isoformat(),
                "pruned_old_backups": pruned_count
            }
        except Exception as e:
            log.error(f"[BACKUP] Lỗi tạo hot backup: {e}", exc_info=True)
            if temp_backup_file.exists():
                try:
                    temp_backup_file.unlink()
                except Exception:
                    pass
            return {
                "success": False,
                "error": str(e),
                "created_at": datetime.now().isoformat()
            }
        finally:
            if target_conn:
                try:
                    target_conn.close()
                except Exception:
                    pass
            if source_conn:
                try:
                    source_conn.close()
                except Exception:
                    pass

    @classmethod
    def list_backups(cls) -> List[Dict[str, Any]]:
        """Liệt kê danh sách tất cả các bản sao lưu hiện có trong thư mục backups."""
        backup_dir = cls._ensure_backup_dir()
        files = []
        for p in backup_dir.glob("stem_backup_*"):
            if p.suffix in (".gz", ".db", ".enc") and not p.name.endswith(".tmp.db"):
                stat = p.stat()
                files.append({
                    "filename": p.name,
                    "path": str(p),
                    "size_bytes": stat.st_size,
                    "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    "is_compressed": ".gz" in p.suffixes,
                    "is_encrypted": p.suffix == ".enc",
                    "created_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
                })
        # Mới nhất xếp trước
        files.sort(key=lambda x: x["created_at"], reverse=True)
        return files

    @classmethod
    def prune_old_backups(cls, max_keep: int = MAX_BACKUPS) -> int:
        """Xoay vòng dọn dẹp các bản sao lưu cũ vượt quá số lượng tối đa."""
        backups = cls.list_backups()
        if len(backups) <= max_keep:
            return 0

        to_delete = backups[max_keep:]
        deleted = 0
        for b in to_delete:
            try:
                p = Path(b["path"])
                if p.exists():
                    p.unlink()
                    deleted += 1
            except Exception as e:
                log.warning(f"[BACKUP] Không thể xóa bản sao lưu cũ {b['filename']}: {e}")
        return deleted

    @classmethod
    def read_decrypted_backup(cls, backup_path: Path) -> bytes:
        """Giải mã (nếu có .enc) và giải nén (nếu có .gz) bản sao lưu thành raw SQLite DB bytes."""
        raw = read_maybe_encrypted_file(backup_path)
        if ".gz" in backup_path.suffixes:
            return gzip.decompress(raw)
        return raw

    @classmethod
    def checkpoint_wal(cls) -> Dict[str, Any]:
        """
        Thực hiện PRAGMA wal_checkpoint(TRUNCATE) để dồn trang từ WAL về DB chính
        và thu gọn tệp -wal về 0 bytes, giải phóng bộ nhớ.
        """
        try:
            conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
            res = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            conn.close()
            busy, log_pages, checkpointed_pages = res[0], res[1], res[2]
            return {
                "success": True,
                "busy": busy,
                "log_pages": log_pages,
                "checkpointed_pages": checkpointed_pages,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
