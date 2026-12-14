# -*- coding: utf-8 -*-
"""Do dac thuc nghiem EduSAMS tren du lieu that trong du an (Bang 11).
Chay: backend\\venv\\Scripts\\python.exe docs\\thuc_nghiem\\bench_core.py
Ket qua: docs/thuc_nghiem/ket_qua_core.json
"""
import glob, json, os, re, sqlite3, statistics as st, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np, cv2

ROOT = Path(__file__).resolve().parents[2]
EDGE = ROOT / "edge"
sys.path.insert(0, str(EDGE))
OUT = {}

def pct(a, q):
    return float(np.percentile(np.array(a), q))

# ---------------------------------------------------------------- 1. FPS log
fps, ai = [], []
for f in glob.glob(str(EDGE / "data/logs/*.log")):
    for line in open(f, encoding="utf-8", errors="replace"):
        m = re.search(r"\[PERF\] 30s: vong lap ([\d.]+) fps \| AI ([\d.]+) kq/s", line)
        if m:
            fps.append(float(m.group(1))); ai.append(float(m.group(2)))
OUT["fps_log"] = dict(so_cua_so_30s=len(fps), tong_phut=round(len(fps) * 0.5, 1),
                      tong_khung_hinh=int(sum(x * 30 for x in fps)),
                      fps_tb=round(st.mean(fps), 2), fps_min=min(fps), fps_max=max(fps),
                      fps_p5=round(pct(fps, 5), 2), ai_kq_s_tb=round(st.mean(ai), 2),
                      ty_le_cua_so_dat_20fps=round(sum(x >= 20 for x in fps) / len(fps) * 100, 1))
print("FPS", OUT["fps_log"])

# ---------------------------------------------------------------- 2. Face
from config import YUNET_SCORE_THRESHOLD, YUNET_MODEL, SFACE_COSINE_THRESHOLD, FACE_TOP2_MARGIN, FACE_UNCERTAIN_MIN
SFACE = str(EDGE / "assets/models/face_recognition_sface_2021dec.onnx")
det = cv2.FaceDetectorYN.create(str(YUNET_MODEL), "", (640, 480), float(YUNET_SCORE_THRESHOLD), 0.3, 5000)
rec = cv2.FaceRecognizerSF.create(SFACE, "")

def embed_all(img):
    h, w = img.shape[:2]
    det.setInputSize((w, h))
    _, faces = det.detect(img)
    if faces is None:
        return []
    out = []
    for f in faces:
        al = rec.alignCrop(img, f)
        v = rec.feature(al).flatten()
        out.append((f, v / (np.linalg.norm(v) + 1e-9)))
    return out

ids, vecs, poses = [], [], []
fail_det = 0
for p in sorted(glob.glob(str(EDGE / "data/faces/*.jpg"))):
    sid = re.sub(r"_(left|right|tilt|tilt_up|tilt_down|up|down|\d+)$", "", Path(p).stem)
    img = cv2.imread(p)
    r = embed_all(img) if img is not None else []
    if not r:
        fail_det += 1; continue
    f, v = max(r, key=lambda x: x[0][2] * x[0][3])
    ids.append(sid); vecs.append(v); poses.append(Path(p).stem[len(sid):].strip("_") or "chinh_dien")
ids = np.array(ids); M = np.stack(vecs)
print("face imgs ok", len(ids), "fail", fail_det, "students", len(set(ids)))

def decide(sims, gal_ids):
    per = defaultdict(list)
    for s, i in zip(sims, gal_ids):
        per[i].append(float(s))
    best = {}
    for i, l in per.items():
        l.sort(reverse=True)
        b = l[0]
        if len(l) > 1 and l[1] > 0.44:
            b = min(1.0, b + 0.03 * (l[1] - 0.42))
        best[i] = b
    srt = sorted(best.items(), key=lambda x: -x[1])
    top, ts = srt[0]
    rs = srt[1][1] if len(srt) > 1 else -1
    margin = ts - rs if rs > -1 else 1
    if ts >= SFACE_COSINE_THRESHOLD and margin >= FACE_TOP2_MARGIN:
        return "ok", top
    if ts >= FACE_UNCERTAIN_MIN:
        return "uncertain", top
    return "stranger", None

# 2a. Genuine: leave-one-image-out (chi xet HS co >=2 anh)
cnt = defaultdict(int)
for i in ids: cnt[i] += 1
g = dict(dung=0, nham=0, bo_sot_uncertain=0, bo_sot_stranger=0)
bypose = defaultdict(lambda: defaultdict(int))
for k in range(len(ids)):
    if cnt[ids[k]] < 2: continue
    mask = np.arange(len(ids)) != k
    s, who = decide(M[mask] @ M[k], ids[mask])
    key = ("dung" if who == ids[k] else "nham") if s == "ok" else ("bo_sot_uncertain" if s == "uncertain" else "bo_sot_stranger")
    g[key] += 1; bypose[poses[k]][key] += 1; bypose[poses[k]]["tong"] += 1
g["tong"] = sum(g.values())
g["ty_le_dung_%"] = round(g["dung"] / g["tong"] * 100, 2)
# 2b. Impostor: leave-one-student-out (nguoi khong co trong CSDL)
imp = dict(gan_nham_ten=0, uncertain=0, dung_la_nguoi_la=0)
for k in range(len(ids)):
    mask = ids != ids[k]
    s, who = decide(M[mask] @ M[k], ids[mask])
    imp[{"ok": "gan_nham_ten", "uncertain": "uncertain", "stranger": "dung_la_nguoi_la"}[s]] += 1
imp["tong"] = sum(imp.values())
imp["FAR_%"] = round(imp["gan_nham_ten"] / imp["tong"] * 100, 2)
OUT["face_accuracy"] = dict(so_anh=len(ids), so_hs=len(set(ids)), anh_khong_phat_hien_mat=fail_det,
                            genuine_LOO=g, theo_goc={k: dict(v) for k, v in bypose.items()}, impostor_LOSO=imp)
print("FACE", OUT["face_accuracy"])

# 2c. Latency on real gate frames (1280x720 scene_*.jpg)
scenes = sorted(glob.glob(str(EDGE / "data/violations/*/scene_*.jpg")))
for p in scenes[:5]:
    embed_all(cv2.imread(p))  # warm-up
lat, nfaces = [], 0
for p in scenes:
    img = cv2.imread(p)
    t = time.perf_counter()
    r = embed_all(img)
    for f, v in r:
        decide(M @ v, ids)
    lat.append((time.perf_counter() - t) * 1000); nfaces += len(r)
OUT["latency"] = dict(so_khung=len(lat), do_phan_giai=f"{img.shape[1]}x{img.shape[0]}", so_mat=nfaces,
                      tb_ms=round(st.mean(lat), 1), p95_ms=round(pct(lat, 95), 1),
                      max_ms=round(max(lat), 1), min_ms=round(min(lat), 1),
                      ty_le_duoi_100ms=round(sum(x < 100 for x in lat) / len(lat) * 100, 1))
print("LAT", OUT["latency"])

# ---------------------------------------------------------------- 3. Async capture blocking
from smart_capture import SmartCaptureEngine as SmartCapture
import tempfile
tmp = Path(tempfile.mkdtemp())
sc = SmartCapture(base_dir=tmp)
blk, sync = [], []
for p in scenes[:120]:
    img = cv2.imread(p)
    t = time.perf_counter()
    sc.capture_best_shot(img, face_location=None, body_box=None,
                         label_info={"student_id": "BENCH", "name": "Bench"}, violation_type="TEST")
    blk.append((time.perf_counter() - t) * 1000)
    t = time.perf_counter()
    cv2.imwrite(str(tmp / "sync.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(str(tmp / "sync2.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    sync.append((time.perf_counter() - t) * 1000)
sc._writer_pool.shutdown(wait=True)
saved = len(list(tmp.rglob("*BENCH*.jpg")))
OUT["capture"] = dict(so_su_kien=len(blk), anh_da_ghi=saved,
                      chan_luong_camera_tb_ms=round(st.mean(blk), 2), p95_ms=round(pct(blk, 95), 2),
                      max_ms=round(max(blk), 2),
                      neu_ghi_dong_bo_tb_ms=round(st.mean(sync), 2))
print("CAPTURE", OUT["capture"])

# ---------------------------------------------------------------- 4. Occlusion
from occlusion_detector import CameraOcclusionDetector
import random
random.seed(1)
def cover(img, kind):
    h, w = img.shape[:2]
    o = img.copy()
    if kind == "tay_che":   # vat the toi sat ong kinh
        o[:] = (np.random.randint(10, 40, 3)).astype(np.uint8); o = cv2.GaussianBlur(o, (51, 51), 0)
    elif kind == "bang_dinh":  # mo dac
        o = cv2.GaussianBlur(img, (151, 151), 60)
    elif kind == "giay_trang":
        o[:] = (np.random.randint(200, 245, 3)).astype(np.uint8)
    elif kind == "che_80":
        o[:, : int(w * 0.85)] = 20
    return o
kinds = ["tay_che", "bang_dinh", "giay_trang", "che_80"]
tp, fn, alarm_t = 0, 0, []
for i in range(100):
    base = cv2.imread(scenes[(i * 7) % len(scenes)])
    occl = cover(base, kinds[i % 4])
    d = CameraOcclusionDetector()
    t0 = None; fired = False
    sim_t = 1000.0
    import occlusion_detector as od
    # 10 s binh thuong o 12 fps, sau do bi che 20 s
    for k in range(int(30 * 12)):
        sim_t += 1 / 12
        od.time.time = lambda: sim_t  # dong ho mo phong theo khung hinh
        fr = base if k < 120 else occl
        if k == 120: t0 = sim_t
        _, _, a = d.update(fr)
        if a and k >= 120 and not fired:
            fired = True; alarm_t.append(sim_t - t0)
    tp += fired; fn += (not fired)
# false alarm tren 640 khung that khong che (chuoi lien tuc)
d = CameraOcclusionDetector(); fa = 0; sim_t = 0
for p in scenes:
    sim_t += 1 / 12; od.time.time = lambda: sim_t
    fa += d.update(cv2.imread(p))[2]
od.time.time = time.time
OUT["occlusion"] = dict(so_luot=100, phat_hien=tp, bo_sot=fn, ty_le_=tp,
                        thoi_gian_canh_bao_tb_s=round(st.mean(alarm_t), 2) if alarm_t else None,
                        max_s=round(max(alarm_t), 2) if alarm_t else None,
                        bao_dong_gia_tren_khung_that=fa, so_khung_that=len(scenes))
print("OCCL", OUT["occlusion"])

# ---------------------------------------------------------------- 5. DB stats
c = sqlite3.connect(ROOT / "backend/data/stem_platform.db")
OUT["db"] = dict(
    attendance_tong=c.execute("select count(*) from attendance_logs").fetchone()[0],
    spoof_status=dict(c.execute("select spoof_status,count(*) from attendance_logs group by 1").fetchall()),
    uniform_status=dict(c.execute("select uniform_status,count(*) from attendance_logs group by 1").fetchall()),
    khoang_ngay=c.execute("select min(date_only),max(date_only) from attendance_logs").fetchone(),
    canh_bao_nguoi_la=c.execute("select count(*) from security_alerts").fetchone()[0],
    canh_bao_theo_loai=dict(c.execute("select alert_type,count(*) from security_alerts group by 1").fetchall()),
)
print("DB", OUT["db"])
json.dump(OUT, open(Path(__file__).with_name("ket_qua_core.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
