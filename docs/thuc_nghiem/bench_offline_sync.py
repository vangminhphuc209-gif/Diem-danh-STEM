# -*- coding: utf-8 -*-
"""Kiem thu luu dem ngoai tuyen + dong bo bu cua edge/server_bridge.py (ma nguon that).
Kich ban: may chu tat -> tram ghi N su kien diem danh (kem anh minh chung that) -> may chu bat lai
sau K phut -> do thoi gian day bu va doi chieu so ban ghi may chu nhan duoc.
Hang doi va thu muc anh duoc tro sang thu muc tam: KHONG dong vao du lieu that.
Chay: backend\\venv\\Scripts\\python.exe docs\\thuc_nghiem\\bench_offline_sync.py [N] [phut_ngat]
"""
import base64, glob, json, sqlite3, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "edge"))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 120
OFF_MIN = float(sys.argv[2]) if len(sys.argv) > 2 else 2
PORT = 18765

import server_bridge as sb
tmp = Path(tempfile.mkdtemp(prefix="edusams_sync_"))
sb.OFFLINE_DB_PATH = str(tmp / "queue.db"); sb.OFFLINE_PROOFS_DIR = str(tmp / "proofs"); sb.DATA_DIR = str(tmp)

received = {}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(404); self.end_headers()
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path.endswith("/attendance/sync"):
            d = json.loads(body)
            received[d["timestamp"]] = len(d.get("proof_image_base64") or "")
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(b"{}")

br = sb.ServerBridge(api_url=f"http://127.0.0.1:{PORT}", school_id=10, camera_id=1,
                     secret_key="bench", faces_dir=str(tmp / "faces"))
portraits = sorted(glob.glob(str(ROOT / "edge/data/violations/*/portrait_*.jpg")))
t_ev = time.time()
for i in range(N):
    b64 = base64.b64encode(open(portraits[i % len(portraits)], "rb").read()).decode()
    br.sync_attendance(f"HS{i:04d}", proof_image_base64=b64)
    time.sleep(0.05)
time.sleep(6)
def qcount():
    c = sqlite3.connect(sb.OFFLINE_DB_PATH); n = c.execute("select count(*) from edge_pending_sync").fetchone()[0]; c.close(); return n
queued = qcount()
proofs = len(list((tmp / "proofs").glob("*.jpg")))
print(f"Da ghi {N} su kien khi mat mang -> hang doi {queued}, anh tam {proofs}")
time.sleep(max(0, OFF_MIN * 60 - (time.time() - t_ev)))
srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
t_on = time.time(); t_done = None
while time.time() - t_on < 600:
    if qcount() == 0 and len(received) >= queued:
        t_done = time.time(); break
    time.sleep(0.5)
res = dict(so_su_kien=N, phut_ngat_mang=OFF_MIN, ban_ghi_luu_dem=queued, anh_minh_chung_luu_dem=proofs,
           ban_ghi_may_chu_nhan=len(received), ban_ghi_co_anh=sum(1 for v in received.values() if v > 0),
           con_trong_hang_doi=qcount(), anh_tam_con_lai=len(list((tmp / "proofs").glob("*.jpg"))),
           thoi_gian_day_bu_s=round(t_done - t_on, 1) if t_done else None,
           ty_le_dong_bo_pct=round(len(received) / N * 100, 2))
print(res)
br.is_running = False
json.dump(res, open(Path(__file__).with_name("ket_qua_offline_sync.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
