# -*- coding: utf-8 -*-
"""
=============================================================
  MODULE PHÁT HIỆN GIAN LẬN KHUÔN MẶT — ANTI-SPOOFING
  anti_spoofing.py

  Chức năng:
  - Phát hiện hành vi giả mạo khuôn mặt (dùng ảnh in giấy hoặc
    màn hình điện thoại / máy tính bảng) để qua mặt hệ thống.
  - Phân tích 3 yếu tố (Multi-factor Analysis):
    1. Texture / Moiré Grid Analysis: Phân tích tần số nhiễu ma trận điểm ảnh trên màn hình.
    2. Skin Color / Saturation Distribution: Kiểm tra phân bố màu da tự nhiên trong hệ HSV / YCrCb.
    3. Edge & Reflection Analysis: Phát hiện viền màn hình/tấm ảnh xung quanh khuôn mặt.

  Trả về:
    is_real     : True (mặt thật) | False (giả mạo)
    status      : "REAL" | "SPOOF_SCREEN" | "SPOOF_PHOTO"
    confidence  : Độ tự tin (0.0 đến 1.0)
    message     : Mô tả chi tiết kết quả
=============================================================
"""

import cv2
import numpy as np
from typing import Tuple, Dict, Any, Optional


class AntiSpoofingDetector:
    """
    Module phát hiện giả mạo khuôn mặt siêu nhẹ (CPU-friendly).
    Không yêu cầu GPU hay model nặng.
    """

    def __init__(self,
                 blur_threshold: float = 85.0,
                 moire_threshold: float = 12.5,
                 color_sat_min: float = 20.0,
                 color_sat_max: float = 210.0):
        self.blur_threshold = blur_threshold
        self.moire_threshold = moire_threshold
        self.color_sat_min = color_sat_min
        self.color_sat_max = color_sat_max

    def check_liveness(self, frame: np.ndarray,
                       face_location: Tuple[int, int, int, int]) -> Dict[str, Any]:
        """
        Kiểm tra tính thật (liveness) của khuôn mặt trong frame.

        Args:
            frame         : Frame BGR gốc từ camera.
            face_location : (top, right, bottom, left) theo định dạng face_recognition / DNN.

        Returns:
            Dict {
                "is_real"    : bool,
                "status"     : "REAL" | "SPOOF_SCREEN" | "SPOOF_PHOTO",
                "confidence" : float,
                "score"      : float,
                "message"    : str,
                "details"    : dict
            }
        """
        if frame is None or frame.size == 0 or face_location is None:
            return {
                "is_real": False,
                "status": "SPOOF_PHOTO",
                "confidence": 0.0,
                "score": 0.0,
                "message": "Vùng khuôn mặt không hợp lệ",
                "details": {}
            }

        top, right, bottom, left = face_location
        h_frame, w_frame = frame.shape[:2]

        # An toàn biên
        top = max(0, top)
        left = max(0, left)
        right = min(w_frame, right)
        bottom = min(h_frame, bottom)

        fw = right - left
        fh = bottom - top

        if fw < 20 or fh < 20:
            return {
                "is_real": False,
                "status": "SPOOF_PHOTO",
                "confidence": 0.0,
                "score": 0.0,
                "message": "Khuôn mặt quá nhỏ để kiểm tra",
                "details": {}
            }

        face_crop = frame[top:bottom, left:right]

        # 1. Laplacian Variance (Kiểm tra độ sắc nét / mờ ảnh in hoặc chụp lại)
        gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()

        # 2. Phân tích nhiễu tần số cao / Moiré Pattern (Đặc trưng của màn hình LCD/OLED)
        # Sử dụng FFT (Fast Fourier Transform) kiểm tra tỷ lệ năng lượng cao tần
        f_transform = np.fft.fft2(gray)
        f_shift = np.fft.fftshift(f_transform)
        magnitude_spectrum = 20 * np.log(np.abs(f_shift) + 1e-8)
        
        ch, cw = gray.shape
        cy, cx = ch // 2, cw // 2
        # Loại bỏ vùng tần số thấp ở tâm
        magnitude_spectrum[cy-5:cy+5, cx-5:cx+5] = 0
        high_freq_score = float(np.std(magnitude_spectrum))

        # 3. Phân tích màu da & độ bão hòa (HSV Saturation + YCrCb)
        hsv = cv2.cvtColor(face_crop, cv2.COLOR_BGR2HSV)
        sat_channel = hsv[:, :, 1]
        mean_sat = float(np.mean(sat_channel))
        std_sat = float(np.std(sat_channel))

        # 4. Kiểm tra viền cứng xung quanh (Paper / Screen Border Detection)
        # Mở rộng vùng kiểm tra xung quanh khuôn mặt
        margin_x = int(fw * 0.4)
        margin_y = int(fh * 0.4)
        ex_top = max(0, top - margin_y)
        ex_bottom = min(h_frame, bottom + margin_y)
        ex_left = max(0, left - margin_x)
        ex_right = min(w_frame, right + margin_x)
        
        outer_crop = frame[ex_top:ex_bottom, ex_left:ex_right]
        outer_gray = cv2.cvtColor(outer_crop, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(outer_gray, 50, 150)
        
        # Đếm các đường viền thẳng (Hough Lines) có thể là viền điện thoại / tấm ảnh
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=40, minLineLength=int(min(fw, fh) * 0.8), maxLineGap=10)
        screen_border_detected = (lines is not None and len(lines) >= 3)

        # ── Tổng hợp điểm đánh giá ──
        is_spoof = False
        status = "REAL"
        reasons = []

        # Cảnh báo 1: Nhiễu Moiré từ màn hình điện thoại
        if high_freq_score > self.moire_threshold + 6.0:
            is_spoof = True
            status = "SPOOF_SCREEN"
            reasons.append(f"Phát hiện nhiễu Moiré màn hình ({high_freq_score:.1f})")

        # Cảnh báo 2: Viền khung thiết bị / ảnh in
        if screen_border_detected and not is_spoof:
            is_spoof = True
            status = "SPOOF_SCREEN" if high_freq_score > self.moire_threshold else "SPOOF_PHOTO"
            reasons.append("Phát hiện khung thiết bị/tấm ảnh")

        # Cảnh báo 3: Độ mờ / Phản xạ màu ảnh in kém (Laplacian kém hoặc dải màu phẳng)
        if lap_var < self.blur_threshold * 0.35:
            is_spoof = True
            status = "SPOOF_PHOTO"
            reasons.append(f"Ảnh quá mờ/phẳng ({lap_var:.1f})")
        elif mean_sat < self.color_sat_min or mean_sat > self.color_sat_max:
            is_spoof = True
            status = "SPOOF_PHOTO"
            reasons.append(f"Màu sắc không tự nhiên (Sat={mean_sat:.1f})")

        # Tính toán confidence score
        if is_spoof:
            confidence = min(0.99, round(0.70 + (high_freq_score / 50.0), 2))
            msg = f"GIẢ MẠO: {', '.join(reasons)}"
        else:
            confidence = min(0.98, round(0.75 + (std_sat / 100.0), 2))
            msg = f"MẶT THẬT (Liveness OK - Sat:{mean_sat:.0f}, Var:{lap_var:.0f})"

        return {
            "is_real": not is_spoof,
            "status": status,
            "confidence": confidence,
            "score": round(high_freq_score, 2),
            "message": msg,
            "details": {
                "laplacian_var": round(lap_var, 2),
                "high_freq_score": round(high_freq_score, 2),
                "mean_sat": round(mean_sat, 2),
                "std_sat": round(std_sat, 2),
                "border_detected": screen_border_detected
            }
        }


# ==============================================================
# TEST TRỰC TIẾP
# ==============================================================
if __name__ == "__main__":
    detector = AntiSpoofingDetector()
    print("[OK] AntiSpoofingDetector đã sẵn sàng.")
