# -*- coding: utf-8 -*-
"""Muc 06: chon ngau nhien 120 anh vi pham dong phuc (seed 2026) va tao trang anh ghep de cham.
Chay tu thu muc goc du an: backend\\venv\\Scripts\\python.exe docs\\thuc_nghiem\\muc06\\tao_mau.py <thu_muc_xuat>
"""
import csv, glob, random, sys
from pathlib import Path
import cv2, numpy as np

out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
fs = [Path(p).as_posix() for p in sorted(glob.glob("edge/data/violations/*/scene_*.jpg"))
      if "LOI_SAI" in p or "Trang_phuc_FAIL" in p]
print("tong anh vi pham dong phuc:", len(fs))
random.seed(2026)
sample = sorted(random.sample(fs, 120))

def req(p):
    n = p.split("LOI_", 1)[1]
    if "SAI_QUAN" in n:
        return "QUAN TOI/DEN"
    r = []
    if "ao_trang" in n: r.append("AO TRANG")
    if "co_do" in n: r.append("AO CO DO")
    if "doan_xanh" in n: r.append("AO DOAN XANH")
    if "+_quan" in n: r.append("QUAN TOI")
    return " + ".join(r) or "?"

with open(Path(__file__).with_name("mau_120.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["stt", "file", "may_bao_thieu"])
    for i, p in enumerate(sample):
        w.writerow([i, p, req(p)])

for s in range(10):
    tiles = []
    for i in range(s * 12, s * 12 + 12):
        im = cv2.resize(cv2.imdecode(np.fromfile(sample[i], np.uint8), 1), (640, 360))
        cv2.rectangle(im, (0, 0), (640, 34), (0, 0, 0), -1)
        cv2.putText(im, f"#{i} thieu: {req(sample[i])}", (6, 25), 0, 0.8, (0, 255, 255), 2)
        tiles.append(im)
    sheet = np.vstack([np.hstack(tiles[r * 3:r * 3 + 3]) for r in range(4)])
    cv2.imwrite(str(out_dir / f"m6_{s}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
print("ok")
