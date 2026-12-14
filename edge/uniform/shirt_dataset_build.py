"""
shirt_dataset_build.py — Dung bo anh huan luyen bo phan loai AO (ao co do sao vang / ao doan / ao khac).

Nguon anh:
  1. Anh camera THAT cua truong (edge/data/violations/**/scene_*.jpg): cat vung than ao (vai -> hong)
     bang YOLOv8-Pose  -> lop "khac" (dong phuc trang, ao khoac, ao thuong ...).
  2. Bien the TONG HOP tren chinh nhung nguoi do (giu nguyen nep nhan / bong do cua ao that):
       - ao_co_do : nhuom do + sao vang 5 canh (sao lon giua nguc, hoac sao nho nguc trai)
       - ao_doan  : nhuom xanh duong (nhieu sac do) + huy hieu Doan nho o nguc trai
  3. Anh THAT da duoc giao vien duyet: edge/data/shirt_dataset_real/<nhan>/*.jpg
     (tram tu gom vao edge/data/shirt_collect/<ngay>/<nhan_tu_dong>/ -> giao vien keo dung thu muc).
     Anh that duoc nhan ban x3 de uu tien hon anh tong hop.

Chay:  python uniform/shirt_dataset_build.py [--max-scenes 1500]
Ket qua: edge/data/shirt_dataset/{train,val}/{ao_co_do,ao_doan,khac}/
"""
import argparse
import zlib
import glob
import os
import random
import shutil
import sys

import cv2
import numpy as np

EDGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(EDGE, "data")
OUT = os.path.join(DATA, "shirt_dataset")
REAL = os.path.join(DATA, "shirt_dataset_real")
LABELS = ["ao_co_do", "ao_doan", "khac"]
SIZE = 160

# COCO keypoints
L_SH, R_SH, L_EL, R_EL, L_HIP, R_HIP = 5, 6, 7, 8, 11, 12


def torso_crops(model, img):
    """Tra ve list (crop_bgr, mask_uint8, chest_info) cho moi nguoi thay ro vai + hong."""
    out = []
    res = model(img, verbose=False, conf=0.35, imgsz=640)
    if not res or res[0].keypoints is None:
        return out
    kps_all = res[0].keypoints.data.cpu().numpy()
    H, W = img.shape[:2]
    for kp in kps_all:
        need = [L_SH, R_SH, L_HIP, R_HIP]
        if min(kp[i][2] for i in need) < 0.5:
            continue
        ls, rs, lh, rh = (kp[i][:2] for i in need)
        sh_w = abs(ls[0] - rs[0])
        if sh_w < 36:  # qua nho -> bo
            continue
        x0 = int(min(ls[0], rs[0], lh[0], rh[0]) - 0.30 * sh_w)
        x1 = int(max(ls[0], rs[0], lh[0], rh[0]) + 0.30 * sh_w)
        y0 = int(min(ls[1], rs[1]) - 0.12 * sh_w)
        y1 = int(max(lh[1], rh[1]) + 0.05 * sh_w)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 - x0 < 40 or y1 - y0 < 40:
            continue
        crop = img[y0:y1, x0:x1].copy()
        # Mat na ao: tu giac vai-hong + 2 bap tay tren (vai -> khuyu)
        mask = np.zeros(crop.shape[:2], np.uint8)
        off = np.array([x0, y0], np.float32)
        poly = np.array([rs - off, ls - off, lh - off, rh - off], np.int32)
        # noi rong ra mot chut de phu ca 2 ben suon ao
        c = poly.mean(axis=0)
        poly = ((poly - c) * np.array([1.38, 1.10]) + c).astype(np.int32)
        cv2.fillConvexPoly(mask, poly, 255)
        thick = max(6, int(0.36 * sh_w))
        for s, e in ((L_SH, L_EL), (R_SH, R_EL)):
            if kp[e][2] >= 0.4:
                p1 = tuple(int(v) for v in (kp[s][:2] - off))
                p2 = tuple(int(v) for v in (kp[s][:2] + 0.6 * (kp[e][:2] - kp[s][:2]) - off))
                cv2.line(mask, p1, p2, 255, thick)
        mask = cv2.GaussianBlur(mask, (0, 0), max(1.0, sh_w * 0.02))
        chest = dict(
            center=((ls + rs) / 2 * 0.62 + (lh + rh) / 2 * 0.38) - off,
            left_chest=(ls * 0.62 + lh * 0.38) * 0.75 + ((ls + rs) / 2 * 0.62 + (lh + rh) / 2 * 0.38) * 0.25 - off,
            sh_w=sh_w,
        )
        out.append((crop, mask, chest))
    return out


def recolor(crop, mask, hue, sat, v_target):
    """Nhuom vung mask sang mau (hue,sat) nhung giu nep nhan/bong (thanh phan V tuong doi)."""
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).astype(np.float32)
    m = mask.astype(np.float32) / 255.0
    v = hsv[:, :, 2]
    sel = m > 0.5
    mean_v = float(v[sel].mean()) if sel.any() else 128.0
    std_v = float(v[sel].std()) + 1e-3 if sel.any() else 30.0
    new_v = np.clip(v_target + (v - mean_v) * min(1.0, 28.0 / std_v) * 1.0, 25, 255)
    out = hsv.copy()
    out[:, :, 0] = hue
    out[:, :, 1] = sat + np.random.uniform(-12, 12, v.shape)
    out[:, :, 2] = new_v
    out = np.clip(out, 0, [179, 255, 255]).astype(np.uint8)
    rec = cv2.cvtColor(out, cv2.COLOR_HSV2BGR).astype(np.float32)
    m3 = m[:, :, None]
    return (rec * m3 + crop.astype(np.float32) * (1 - m3)).astype(np.uint8), (v - mean_v)


def star_points(cx, cy, r, rot=-np.pi / 2):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.382
        a = rot + i * np.pi / 5
        pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
    return np.array(pts, np.int32)


def paint(img, poly_or_circle, color_bgr, shade, mask=None):
    """Ve hinh mau len ao, nhan theo do bong cua vai that de trong tu nhien."""
    layer = np.zeros(img.shape[:2], np.uint8)
    if poly_or_circle[0] == "poly":
        cv2.fillPoly(layer, [poly_or_circle[1]], 255)
    else:
        _, (cx, cy), r = poly_or_circle
        cv2.circle(layer, (int(cx), int(cy)), int(r), 255, -1)
    if mask is not None:
        layer = cv2.bitwise_and(layer, mask)
    layer = cv2.GaussianBlur(layer, (3, 3), 0).astype(np.float32) / 255.0
    col = np.array(color_bgr, np.float32)[None, None, :] * np.clip(1.0 + shade[:, :, None] / 255.0, 0.55, 1.25)
    l3 = layer[:, :, None]
    return np.clip(col * l3 + img.astype(np.float32) * (1 - l3), 0, 255).astype(np.uint8)


def make_co_do(crop, mask, chest):
    img, shade = recolor(crop, mask, hue=random.choice([0, 1, 2, 178, 179]),
                         sat=random.uniform(190, 245), v_target=random.uniform(150, 215))
    sw = chest["sh_w"]
    if random.random() < 0.75:   # sao lon giua nguc (kieu pho bien nhat)
        cx, cy = chest["center"]
        r = sw * random.uniform(0.28, 0.42)
    else:                        # sao nho nguc trai
        cx, cy = chest["left_chest"]
        r = sw * random.uniform(0.10, 0.16)
    cx += random.uniform(-0.04, 0.04) * sw
    cy += random.uniform(-0.05, 0.05) * sw
    yellow = (random.uniform(0, 40), random.uniform(200, 235), random.uniform(235, 255))  # BGR vang
    img = paint(img, ("poly", star_points(cx, cy, r, -np.pi / 2 + random.uniform(-0.12, 0.12))), yellow, shade, mask)
    return img


def make_doan(crop, mask, chest):
    hue = random.uniform(103, 118)    # xanh duong (OpenCV hue), tranh xanh ngoc
    img, shade = recolor(crop, mask, hue=hue, sat=random.uniform(120, 230), v_target=random.uniform(120, 215))
    sw = chest["sh_w"]
    cx, cy = chest["left_chest"]
    cx += random.uniform(-0.04, 0.04) * sw
    cy += random.uniform(-0.04, 0.04) * sw
    r = sw * random.uniform(0.07, 0.12)
    # Huy hieu Doan: vien vang, nen do/xanh, ngoi sao vang nho
    img = paint(img, ("circle", (cx, cy), r), (30, 215, 245), shade)
    img = paint(img, ("circle", (cx, cy), r * 0.78), random.choice([(40, 40, 210), (170, 90, 20)]), shade)
    img = paint(img, ("poly", star_points(cx, cy - r * 0.15, r * 0.42)), (30, 220, 250), shade)
    return img


def make_negative(crop, mask, chest):
    """Vi du SAI (lop 'khac'): ao do/xanh KHONG co sao vang / huy hieu, hoac ao mau khac.
    Bat mo hinh phai nhin SAO VANG va HUY HIEU, khong chi nhin mau ao."""
    sw = chest["sh_w"]
    cx, cy = chest["center"]
    kind = random.choice(["do_tron", "do_hinh_khac", "do_soc_vang", "xanh_tron", "xanh_logo_trang",
                          "xanh_la", "vang", "xam", "cam", "tim"])
    if kind.startswith("do"):
        img, shade = recolor(crop, mask, random.choice([0, 2, 178]), random.uniform(190, 245), random.uniform(150, 215))
        if kind == "do_hinh_khac":     # hinh tron / chu nhat / sao TRANG (khong phai sao vang)
            shp = random.choice(["circle", "rect", "white_star"])
            if shp == "circle":
                img = paint(img, ("circle", (cx, cy), sw * random.uniform(0.15, 0.3)), (235, 235, 235), shade, mask)
            elif shp == "rect":
                w2, h2 = sw * random.uniform(0.2, 0.4), sw * random.uniform(0.1, 0.25)
                poly = np.array([[cx - w2, cy - h2], [cx + w2, cy - h2], [cx + w2, cy + h2], [cx - w2, cy + h2]], np.int32)
                img = paint(img, ("poly", poly), random.choice([(235, 235, 235), (30, 30, 30)]), shade, mask)
            else:
                img = paint(img, ("poly", star_points(cx, cy, sw * 0.33)), (240, 240, 240), shade, mask)
        elif kind == "do_soc_vang":    # soc / vien vang ngang (khong phai sao)
            y = int(cy + random.uniform(-0.1, 0.2) * sw); t = max(3, int(sw * 0.08))
            layer = np.zeros(img.shape[:2], np.uint8); cv2.rectangle(layer, (0, y), (img.shape[1], y + t), 255, -1)
            ys, xs = np.where(cv2.bitwise_and(layer, mask) > 0)
            img[ys, xs] = (30, 215, 245)
        return img
    if kind.startswith("xanh_") and kind != "xanh_la":
        img, shade = recolor(crop, mask, random.uniform(103, 118), random.uniform(120, 230), random.uniform(120, 215))
        if kind == "xanh_logo_trang":
            img = paint(img, ("circle", (cx, cy), sw * random.uniform(0.12, 0.22)), (235, 235, 235), shade, mask)
        return img
    hue, sat, v = {"xanh_la": (60, 180, 160), "vang": (26, 200, 220), "xam": (0, 10, 140),
                   "cam": (12, 220, 220), "tim": (140, 150, 150)}[kind]
    img, _ = recolor(crop, mask, hue, sat, v)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-scenes", type=int, default=1500)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    np.random.seed(args.seed)

    from ultralytics import YOLO
    model = YOLO(os.path.join(DATA, "yolov8n-pose.pt"))

    scenes = sorted(glob.glob(os.path.join(DATA, "violations", "**", "scene_*.jpg"), recursive=True))
    random.shuffle(scenes)
    scenes = scenes[: args.max_scenes]
    print(f"[DATASET] {len(scenes)} anh camera that dung lam nen")

    shutil.rmtree(OUT, ignore_errors=True)
    for sp in ("train", "val"):
        for lb in LABELS:
            os.makedirs(os.path.join(OUT, sp, lb), exist_ok=True)

    counts = {lb: 0 for lb in LABELS}
    n_people = 0
    for i, path in enumerate(scenes):
        img = cv2.imread(path)
        if img is None:
            continue
        # tach train/val THEO ANH GOC (khong de cung 1 nguoi o ca 2 tap)
        split = "val" if (zlib.crc32(os.path.basename(path).encode()) % 10) < 2 else "train"
        for j, (crop, mask, chest) in enumerate(torso_crops(model, img)):
            n_people += 1
            stem = f"cam{i:05d}_{j}"
            variants = [("khac", crop), ("ao_co_do", make_co_do(crop, mask, chest)),
                        ("ao_doan", make_doan(crop, mask, chest))]
            variants += [("khac", make_negative(crop, mask, chest)) for _ in range(2)]
            for k, (lb, im) in enumerate(variants):
                cv2.imwrite(os.path.join(OUT, split, lb, f"{stem}_{k}.jpg"), cv2.resize(im, (SIZE, SIZE)))
                counts[lb] += 1
        if (i + 1) % 200 == 0:
            print(f"  ... {i + 1}/{len(scenes)} anh, {n_people} nguoi")

    # Anh THAT giao vien da duyet (uu tien: nhan ban x3 o tap train)
    n_real = 0
    for lb in LABELS:
        files = sorted(glob.glob(os.path.join(REAL, lb, "*.jpg")) + glob.glob(os.path.join(REAL, lb, "*.png")))
        for k, f in enumerate(files):
            im = cv2.imread(f)
            if im is None:
                continue
            im = cv2.resize(im, (SIZE, SIZE))
            if k % 5 == 0:
                cv2.imwrite(os.path.join(OUT, "val", lb, f"real_{k}.jpg"), im)
            else:
                for r in range(3):
                    cv2.imwrite(os.path.join(OUT, "train", lb, f"real_{k}_{r}.jpg"), im)
            n_real += 1
    print(f"[DATASET] {n_people} nguoi tu camera, {n_real} anh that da duyet | so anh/nhan: {counts}")
    for sp in ("train", "val"):
        print(f"  {sp}: " + ", ".join(f"{lb}={len(os.listdir(os.path.join(OUT, sp, lb)))}" for lb in LABELS))


if __name__ == "__main__":
    sys.exit(main())
