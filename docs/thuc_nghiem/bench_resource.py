# -*- coding: utf-8 -*-
"""Do CPU/RAM khi chay lien tuc pipeline AI (YuNet+SFace, YOLOv8n-pose, kiem tra dong phuc,
phat hien che khuat) tren 641 khung hinh that 1280x720 tu camera cong truong, gioi han 15 fps.
Chay: backend\\venv\\Scripts\\python.exe docs\\thuc_nghiem\\bench_resource.py [phut]
"""
import glob, json, sys, threading, time, statistics as st
from pathlib import Path
import cv2, numpy as np, psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "edge"))
MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 10
from config import YUNET_MODEL, YUNET_SCORE_THRESHOLD
from occlusion_detector import CameraOcclusionDetector
from pose_estimator import PoseEstimator
from uniform.uniform_color_analyzer import UniformColorAnalyzer

det = cv2.FaceDetectorYN.create(str(YUNET_MODEL), "", (1280, 720), float(YUNET_SCORE_THRESHOLD), 0.3, 5000)
rec = cv2.FaceRecognizerSF.create(str(ROOT / "edge/assets/models/face_recognition_sface_2021dec.onnx"), "")
gal = np.load(ROOT / "edge/data/faces_embeddings.npz", allow_pickle=True)["encodings"].astype(np.float32)
gal /= np.linalg.norm(gal, axis=1, keepdims=True)
occ = CameraOcclusionDetector()
pose = PoseEstimator()
uni = UniformColorAnalyzer(pose_estimator=pose)
scenes = sorted(glob.glob(str(ROOT / "edge/data/violations/*/scene_*.jpg")))

proc = psutil.Process()
cpu, ram, sys_cpu = [], [], []
stop = False
def sampler():
    proc.cpu_percent(None); psutil.cpu_percent(None)
    while not stop:
        time.sleep(1)
        cpu.append(proc.cpu_percent(None) / psutil.cpu_count())  # % tong CPU may
        sys_cpu.append(psutil.cpu_percent(None))
        ram.append(proc.memory_info().rss / 2**20)
threading.Thread(target=sampler, daemon=True).start()

t_end = time.time() + MIN * 60
n = 0; i = 0; t0 = time.time()
while time.time() < t_end:
    ts = time.perf_counter()
    fr = cv2.imread(scenes[i % len(scenes)]); i += 1
    occ.update(fr)
    det.setInputSize((fr.shape[1], fr.shape[0])); _, faces = det.detect(fr)
    if faces is not None:
        for f in faces:
            v = rec.feature(rec.alignCrop(fr, f)).flatten()
            _ = gal @ (v / np.linalg.norm(v))
            uni.check(fr, weekday=1)
    n += 1
    dt = time.perf_counter() - ts
    if dt < 1 / 15:
        time.sleep(1 / 15 - dt)
stop = True; time.sleep(1.2)
res = dict(thoi_gian_phut=MIN, so_khung=n, fps_dat_duoc=round(n / (time.time() - t0), 2),
           cpu_tien_trinh_tb_pct=round(st.mean(cpu), 1), cpu_tien_trinh_dinh_pct=round(max(cpu), 1),
           cpu_toan_may_tb_pct=round(st.mean(sys_cpu), 1),
           ram_tb_mb=round(st.mean(ram)), ram_dinh_mb=round(max(ram)),
           so_mau_1s=len(cpu), so_luong_core=psutil.cpu_count(),
           ram_may_gb=round(psutil.virtual_memory().total / 2**30, 1))
print(res)
json.dump(res, open(Path(__file__).with_name("ket_qua_resource.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
