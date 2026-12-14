"""
shirt_classifier.py — Nhan dien LOAI AO tren vung than ao (ao_co_do / ao_doan / khac) + tu gom anh that.

- Mo hinh: edge/data/shirt_model.onnx (huan luyen bang uniform/shirt_train.py), chay bang OpenCV DNN.
  Khong co mo hinh -> available=False, he thong chi dung luat mau nhu cu.
- Tu gom anh: moi lan cham trang phuc, luu vung ao vao
      edge/data/shirt_collect/<YYYY-MM-DD>/<nhan_tu_dong>/
  (toi da SHIRT_COLLECT_PER_DAY anh/nhan/ngay, cach nhau >= 3s). Giao vien keo anh DUNG vao
      edge/data/shirt_dataset_real/<ao_co_do|ao_doan|khac>/
  roi chay lai shirt_dataset_build.py + shirt_train.py de mo hinh hoc them tu chinh camera truong.
"""
import json
import os
import threading
import time
from datetime import datetime
from typing import Optional, Tuple

import cv2
import numpy as np

EDGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(EDGE, "data")
MODEL_PATH = os.path.join(DATA, "shirt_model.onnx")
LABELS_PATH = os.path.join(DATA, "shirt_labels.json")
COLLECT_DIR = os.path.join(DATA, "shirt_collect")
SHIRT_COLLECT_PER_DAY = 150
MIN_SHIRT_PX = 40


class ShirtClassifier:
    def __init__(self):
        self.available = False
        self._lock = threading.Lock()
        self._last_save = 0.0
        self._saved = {}
        try:
            if os.path.isfile(MODEL_PATH) and os.path.isfile(LABELS_PATH):
                with open(LABELS_PATH, encoding="utf-8") as f:
                    meta = json.load(f)
                self.labels = meta["labels"]
                self.img = int(meta.get("img", 128))
                self.mean = np.array(meta["mean"], np.float32) * 255.0
                self.std = np.array(meta["std"], np.float32) * 255.0
                self.net = cv2.dnn.readNetFromONNX(MODEL_PATH)
                self.available = True
                print(f"[SHIRT AI] Da nap bo phan loai ao {self.labels} (val {meta.get('val_acc', 0) * 100:.0f}%).")
        except Exception as e:
            print(f"[SHIRT AI] Khong nap duoc bo phan loai ao ({e}) -> chi dung luat mau.")

    def predict(self, shirt_bgr: np.ndarray) -> Optional[Tuple[str, float]]:
        if not self.available or shirt_bgr is None or shirt_bgr.size == 0:
            return None
        h, w = shirt_bgr.shape[:2]
        if min(h, w) < MIN_SHIRT_PX:
            return None
        x = cv2.resize(shirt_bgr, (self.img, self.img))[:, :, ::-1].astype(np.float32)
        x = ((x - self.mean) / self.std).transpose(2, 0, 1)[None]
        with self._lock:
            self.net.setInput(np.ascontiguousarray(x))
            logits = self.net.forward().reshape(-1)
        p = np.exp(logits - logits.max()); p /= p.sum()
        i = int(p.argmax())
        return self.labels[i], float(p[i])

    def collect(self, shirt_bgr: np.ndarray, auto_label: str) -> None:
        """Luu anh vung ao de giao vien duyet (khong chan, bo qua khi loi)."""
        try:
            if shirt_bgr is None or min(shirt_bgr.shape[:2]) < MIN_SHIRT_PX:
                return
            now = time.time()
            if now - self._last_save < 3.0:
                return
            day = datetime.now().strftime("%Y-%m-%d")
            key = (day, auto_label)
            if self._saved.get(key, 0) >= SHIRT_COLLECT_PER_DAY:
                return
            if not any(k[0] == day for k in self._saved):
                self._cleanup_old(day)
            d = os.path.join(COLLECT_DIR, day, auto_label)
            os.makedirs(d, exist_ok=True)
            cv2.imwrite(os.path.join(d, datetime.now().strftime("%H%M%S_%f")[:-3] + ".jpg"), shirt_bgr,
                        [cv2.IMWRITE_JPEG_QUALITY, 90])
            self._saved[key] = self._saved.get(key, 0) + 1
            self._last_save = now
        except Exception:
            pass

    @staticmethod
    def _cleanup_old(today: str, keep_days: int = 30) -> None:
        """Anh cho duyet la anh than nguoi hoc sinh: chi giu 30 ngay gan nhat."""
        import shutil
        try:
            t = datetime.strptime(today, "%Y-%m-%d")
            for name in os.listdir(COLLECT_DIR):
                try:
                    if (t - datetime.strptime(name, "%Y-%m-%d")).days > keep_days:
                        shutil.rmtree(os.path.join(COLLECT_DIR, name), ignore_errors=True)
                except ValueError:
                    continue
        except OSError:
            pass


_INSTANCE = None


def get_shirt_classifier() -> ShirtClassifier:
    global _INSTANCE
    if _INSTANCE is None:
        _INSTANCE = ShirtClassifier()
    return _INSTANCE
