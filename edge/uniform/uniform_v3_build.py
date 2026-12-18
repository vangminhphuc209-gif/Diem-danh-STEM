"""
uniform_v3_build.py — Tao bo du lieu v3 cho mo hinh "trang phuc dan toc / ao thuong".

Van de cua v2: anh dan toc deu la anh studio (phong nau, ca nguoi), anh "other" rat it (10 anh goc)
-> mo hinh hoc "anh studio" thay vi hoc trang phuc, va gan nhu thay gi cung bao "dan toc".

v3:
  - Moi anh deu cat GIONG HET cach tram cat khi chay (than nguoi 12%-80% chieu cao, YOLO pose).
  - "other" lay tu anh camera that cua tram (data/violations/*/scene_*.jpg), xoa khung/chu do do tram ve,
    cong them anh ao (shirt_dataset) va anh "other" cua v2.
  - Tap kiem tra tach theo NGAY (camera) / theo anh goc (dan toc) de khong ro ri cung 1 nguoi.

Chay:  python uniform/uniform_v3_build.py
Ra:    backend/data/uniform_dataset_v3/{train,val}/{other,trang_phuc_dan_toc}
"""
import glob
import os
import random
import shutil

import cv2
import numpy as np

EDGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(EDGE)
BDATA = os.path.join(ROOT, "backend", "data")
OUT = os.path.join(BDATA, "uniform_dataset_v3")
VAL_DAYS = {"2026-11-19", "2026-12-04", "2026-12-16", "2026-12-17"}   # ngay dung de kiem tra (khong train)
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")

random.seed(7)
_yolo = None


def yolo():
    global _yolo
    if _yolo is None:
        from ultralytics import YOLO
        _yolo = YOLO(os.path.join(EDGE, "data", "yolov8n-pose.pt"))
    return _yolo


def dhash(img):
    g = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (9, 8))
    return (g[:, 1:] > g[:, :-1]).flatten().tobytes()


def runtime_crop(img, x1, y1, x2, y2, inset=0):
    """Giong uniform_checker.predict: vung than 12%-80% chieu cao body box."""
    h = y2 - y1
    ys, ye = y1 + int(h * 0.12), y1 + int(h * 0.80)
    return img[max(0, ys):ye, max(0, x1 + inset):max(0, x2 - inset)]


def people(img, min_h=220, conf=0.5):
    r = yolo().predict(img, imgsz=960, conf=conf, verbose=False)[0]
    return [tuple(b) for b in r.boxes.xyxy.cpu().numpy().astype(int) if b[3] - b[1] >= min_h and b[2] - b[0] >= 60]


def remove_overlay(img):
    """Xoa khung / nhan mau do thuan do tram ve len anh bang chung (inpaint)."""
    b, g, r = cv2.split(img.astype(np.int16))
    mask = ((r > 180) & (g < 70) & (b < 70)).astype(np.uint8) * 255
    if mask.any():
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=2)
        img = cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)
    return img


def save(img, split, cls, name):
    d = os.path.join(OUT, split, cls)
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(os.path.join(d, name + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])


def full_body_crop(img):
    """Anh 1 nguoi (studio/v2): cat theo nguoi lon nhat; khong thay nguoi -> giu nguyen."""
    ps = people(img, min_h=int(img.shape[0] * 0.3), conf=0.35)
    if not ps:
        return img
    x1, y1, x2, y2 = max(ps, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
    c = runtime_crop(img, x1, y1, x2, y2)
    return c if c.size else img


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    stats = {}

    def add(split, cls, n=1):
        stats[(split, cls)] = stats.get((split, cls), 0) + n

    # 1) TRANG PHUC DAN TOC: anh goc (khong lay anh _aug), bo trung lap, tach 80/20 theo anh goc
    eth_src = (glob.glob(os.path.join(BDATA, "uniform_dataset_v2", "train", "trang_phuc_dan_toc", "*orig*"))
               + glob.glob(os.path.join(BDATA, "uniform_dataset_v2", "val", "trang_phuc_dan_toc", "*"))
               + glob.glob(os.path.join(BDATA, "uniform_dataset", "*", "trang_phuc_dan_toc", "*")))
    seen, eth = set(), []
    for p in sorted(eth_src):
        if not p.lower().endswith(IMG_EXT):
            continue
        img = cv2.imread(p)
        if img is None:
            continue
        h = dhash(img)
        if h in seen:
            continue
        seen.add(h)
        eth.append(img)
    random.shuffle(eth)
    n_val = max(1, len(eth) // 5)
    for i, img in enumerate(eth):
        split = "val" if i < n_val else "train"
        save(full_body_crop(img), split, "trang_phuc_dan_toc", f"eth_{i:04d}")
        add(split, "trang_phuc_dan_toc")

    # 2) AO THUONG tu camera that cua tram: tach theo NGAY
    seen = set()
    for p in sorted(glob.glob(os.path.join(EDGE, "data", "violations", "*", "scene_*.jpg"))):
        day = os.path.basename(os.path.dirname(p))
        img = cv2.imread(p)
        if img is None:
            continue
        H = int(img.shape[0] * 0.875)               # bo dai chu phia duoi
        img = img[:H]
        for k, (x1, y1, x2, y2) in enumerate(people(img)):
            if y2 > H - 5:
                continue
            c = runtime_crop(img, x1, y1, x2, y2, inset=6)
            if c.size == 0 or c.shape[0] < 80:
                continue
            hsh = dhash(c)
            if hsh in seen:
                continue
            seen.add(hsh)
            split = "val" if day in VAL_DAYS else "train"
            save(remove_overlay(c), split, "other", f"cam_{day}_{os.path.basename(p)[6:-4]}_{k}")
            add(split, "other")

    # 3) "other" cua v2 (anh goc, ca nguoi) -> train
    for i, p in enumerate(sorted(glob.glob(os.path.join(BDATA, "uniform_dataset_v2", "train", "other", "*orig*"))
                                 + glob.glob(os.path.join(BDATA, "uniform_dataset_v2", "val", "other", "*")))):
        img = cv2.imread(p)
        if img is not None:
            save(full_body_crop(img), "train", "other", f"v2other_{i:03d}")
            add("train", "other")

    # 4) Anh AO cat tu camera (shirt_dataset): them da dang ao thuong; giu ty le hop ly
    for cls, n_tr, n_va in (("khac", 400, 100), ("ao_doan", 150, 30), ("ao_co_do", 150, 30)):
        for split, n in (("train", n_tr), ("val", n_va)):
            fs = sorted(glob.glob(os.path.join(EDGE, "data", "shirt_dataset", split, cls, "*")))
            for j, p in enumerate(random.sample(fs, min(n, len(fs)))):
                img = cv2.imread(p)
                if img is not None:
                    save(img, split, "other", f"shirt_{cls}_{j:04d}")
                    add(split, "other")

    for k in sorted(stats):
        print(f"{k[0]:5s} {k[1]:20s} {stats[k]}")


if __name__ == "__main__":
    main()
