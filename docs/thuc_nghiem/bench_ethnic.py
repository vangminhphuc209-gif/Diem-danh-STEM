# -*- coding: utf-8 -*-
"""Do do chinh xac mo hinh trang phuc dan toc (uniform_model_v2.tflite) - muc 07 Bang 11.
- Tap kiem tra tach rieng (val) cua uniform_dataset_v2: anh goc KHONG dung de huan luyen.
- Tap toan bo anh goc uniform_picdemo (co lan anh da huan luyen -> chi tham khao).
Quy tac giong edge/uniform_checker.py: conf < 0.55 hoac nhan 'other' -> UNCLEAR (chuyen doi soat),
nhan 'trang_phuc_dan_toc' -> OK.
Chay: backend\\venv\\Scripts\\python.exe docs\\thuc_nghiem\\bench_ethnic.py
"""
import glob, json, time, statistics as st
from pathlib import Path
import cv2, numpy as np
from ai_edge_litert.interpreter import Interpreter

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "edge/data/uniform_model_v2.tflite"
LABELS = json.load(open(ROOT / "edge/data/uniform_labels_v2.json", encoding="utf-8"))
it = Interpreter(model_path=str(MODEL)); it.allocate_tensors()
inp, out = it.get_input_details()[0]["index"], it.get_output_details()[0]["index"]

def predict(img_bgr, rgb):
    x = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB) if rgb else img_bgr
    x = cv2.resize(x, (224, 224)).astype(np.float32)[None] / 255.0
    it.set_tensor(inp, x); it.invoke()
    o = it.get_tensor(out)[0]
    k = int(np.argmax(o)); c = float(o[k]); lab = LABELS[k]
    status = "UNCLEAR" if (c < 0.55 or lab == "other") else "OK"
    return lab, c, status

def evaluate(items, rgb):
    r = dict(dan_toc_tong=0, dan_toc_OK=0, dan_toc_chuyen_doi_soat=0,
             khac_tong=0, khac_chuyen_doi_soat=0, khac_bi_cho_OK_nham=0)
    lat = []
    for p, truth in items:
        img = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
        if img is None: continue
        t = time.perf_counter(); lab, c, s = predict(img, rgb); lat.append((time.perf_counter() - t) * 1000)
        if truth == "trang_phuc_dan_toc":
            r["dan_toc_tong"] += 1; r["dan_toc_OK" if s == "OK" else "dan_toc_chuyen_doi_soat"] += 1
        else:
            r["khac_tong"] += 1; r["khac_chuyen_doi_soat" if s == "UNCLEAR" else "khac_bi_cho_OK_nham"] += 1
    n = r["dan_toc_tong"] + r["khac_tong"]
    dung = r["dan_toc_OK"] + r["khac_chuyen_doi_soat"]
    r.update(tong=n, phan_loai_dung=dung, do_chinh_xac_pct=round(dung / n * 100, 2),
             ty_le_chuyen_doi_soat_pct=round((r["dan_toc_chuyen_doi_soat"] + r["khac_chuyen_doi_soat"]) / n * 100, 2),
             do_tre_tb_ms=round(st.mean(lat), 2))
    return r

D = ROOT / "backend/data"
val = [(p, Path(p).parent.name) for p in glob.glob(str(D / "uniform_dataset_v2/val/*/*"))]
allorig = []
for p in glob.glob(str(D / "uniform_picdemo/**/*"), recursive=True):
    if Path(p).is_file():
        allorig.append((p, "trang_phuc_dan_toc" if "trang_phuc_dan_toc" in Path(p).parts else "other"))
res = {
    "val_tach_rieng_BGR_nhu_ma_trien_khai": evaluate(val, rgb=False),
    "val_tach_rieng_RGB_nhu_luc_huan_luyen": evaluate(val, rgb=True),
    "toan_bo_anh_goc_BGR_co_lan_anh_huan_luyen": evaluate(allorig, rgb=False),
    "toan_bo_anh_goc_RGB_co_lan_anh_huan_luyen": evaluate(allorig, rgb=True),
}
for k, v in res.items(): print(k, v)
json.dump(res, open(Path(__file__).with_name("ket_qua_ethnic.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
