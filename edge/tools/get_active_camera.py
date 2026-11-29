# -*- coding: utf-8 -*-
import os
import sys
import sqlite3

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "..", "..", "backend", "data", "stem_platform.db")
    if not os.path.isfile(db_path):
        print("1182 NONE Camera_1")
        return

    try:
        conn = sqlite3.connect(db_path)
        cam_idx = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
        row = conn.execute(
            """SELECT id, secret_key, name FROM camera_stations 
               WHERE school_id=10 AND (status!='DISABLED' OR status IS NULL)
               ORDER BY CASE WHEN camera_num=? THEN 0 WHEN id=? THEN 1 ELSE 2 END, id ASC 
               LIMIT 1""",
            (cam_idx, cam_idx)
        ).fetchone()
        conn.close()
        if row:
            cid = row[0]
            sec = row[1] or "NONE"
            name = (row[2] or "Camera").replace(" ", "_")
            print(f"{cid} {sec} {name}")
        else:
            print("1189 AubR3WzLOEOtzPN_lhQb8--NPKsmGoAc Camera_1")
    except Exception:
        print("1182 NONE Camera_1")

if __name__ == "__main__":
    main()
