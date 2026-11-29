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
from app.config import DB_PATH

log = logging.getLogger("stem.backup")

BACKUP_DIR = DB_PATH.parent / "backups"
MAX_BACKUPS = 14  # Giữ tối đa 14 bản sao lưu gần nhất


class DatabaseBackupService:
    @staticmethod
    def _ensure_backup_dir() -> Path:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        return BACKUP_DIR

    @classmethod
    def create_hot_backup(cls, compress: bool = True) -> Dict[str, Any]:
        """
        Thực hiện Hot Backup online an toàn bằng sqlite3.Connection.backup.
        Không chặn các kết nối ghi/đọc điểm danh đang diễn ra.
        """
        backup_dir = cls._ensure_backup_dir()
        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_backup_file = backup_dir / f"stem_backup_{now_str}.tmp.db"
        final_file = backup_dir / (f"stem_backup_{now_str}.db.gz" if compress else f"stem_backup_{now_str}.db")

        source_conn = None
        target_conn = None
        try:
            source_conn = sqlite3.connect(str(DB_PATH), timeout=15.0)
            target_conn = sqlite3.connect(str(temp_backup_file))
            
            # Hot online copy page-by-page
            with target_conn:
                source_conn.backup(target_conn, pages=100)
            target_conn.close()
            target_conn = None

            orig_size = os.path.getsize(temp_backup_file)

            if compress:
                with open(temp_backup_file, "rb") as f_in:
                    with gzip.open(final_file, "wb", compresslevel=6) as f_out:
                        shutil.copyfileobj(f_in, f_out)
                if temp_backup_file.exists():
                    temp_backup_file.unlink()
                final_size = os.path.getsize(final_file)
            else:
                temp_backup_file.rename(final_file)
                final_size = orig_size

            # Dọn dẹp các bản sao lưu cũ quá giới hạn retention
            pruned_count = cls.prune_old_backups(max_keep=MAX_BACKUPS)

            log.info(f"[BACKUP] Đã tạo hot backup thành công: {final_file.name} ({final_size / (1024*1024):.2f} MB)")
            return {
                "success": True,
                "filename": final_file.name,
                "path": str(final_file),
                "original_bytes": orig_size,
                "compressed_bytes": final_size,
                "compressed": compress,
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
            if p.suffix in (".gz", ".db") and not p.name.endswith(".tmp.db"):
                stat = p.stat()
                files.append({
                    "filename": p.name,
                    "path": str(p),
                    "size_bytes": stat.st_size,
                    "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    "is_compressed": p.suffix == ".gz",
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
