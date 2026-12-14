"""
snapshot_db.py - Chup ban sao nhat quan (hot backup) cua file SQLite, khong can dung backend.

  python snapshot_db.py snapshot <src.db> <dest.db>   # sao luu an toan, ghi tmp roi doi ten
  python snapshot_db.py check <file.db>               # kiem tra file con nguyen ven

Thoat voi ma 0 neu thanh cong, 1 neu loi (thong bao loi in ra stderr).
"""
import os
import sqlite3
import sys


def integrity_ok(path: str) -> bool:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=15.0)
    try:
        return conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
    finally:
        conn.close()


def snapshot(src: str, dest: str) -> None:
    if not os.path.exists(src):
        raise FileNotFoundError(src)
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    tmp = dest + ".tmp"
    _remove(tmp, tmp + "-wal", tmp + "-shm")
    source = sqlite3.connect(src, timeout=15.0)
    target = sqlite3.connect(tmp)
    try:
        with target:
            source.backup(target, pages=200)
        # Ban chup la 1 file duy nhat (khong WAL) -> copy qua mang an toan, khong de lai -wal/-shm
        target.execute("PRAGMA journal_mode=DELETE")
    finally:
        target.close()
        source.close()
    if not integrity_ok(tmp):
        _remove(tmp)
        raise RuntimeError(f"Ban chup {tmp} khong qua quick_check")
    os.replace(tmp, dest)  # doi ten nguyen tu: ben doc khong bao gio thay file do dang
    _remove(tmp + "-wal", tmp + "-shm")


def _remove(*paths: str) -> None:
    for p in paths:
        try:
            os.remove(p)
        except FileNotFoundError:
            pass


def main() -> int:
    try:
        if len(sys.argv) == 4 and sys.argv[1] == "snapshot":
            snapshot(sys.argv[2], sys.argv[3])
        elif len(sys.argv) == 3 and sys.argv[1] == "check":
            if not integrity_ok(sys.argv[2]):
                print("quick_check failed", file=sys.stderr)
                return 1
        else:
            print(__doc__, file=sys.stderr)
            return 2
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
