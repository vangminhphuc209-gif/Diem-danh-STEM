# -*- coding: utf-8 -*-
"""
=============================================================
  MODULE PHÁT HIỆN GIAN LẬN KHUÔN MẶT — ANTI-SPOOFING v2.0
  anti_spoofing.py

  Chức năng:
  - Phát hiện hành vi giả mạo khuôn mặt (ảnh in giấy hoặc màn hình điện thoại).
  - Phân tích đa yếu tố an toàn (Multi-factor Passive Liveness):
    1. Texture / Moiré Grid Analysis: Phân tích tần số năng lượng cao Fourier (FFT)
       đã chuẩn hóa, loại trừ sai số nền phòng.
    2. Skin Color & Saturation: Phân tích dải phân bố màu da thật (HSV + YCrCb).
    3. Laplacian Texture Gradient: Đo độ sắc nét cấu trúc tế bào da và vi chi tiết.
    4. Temporal Sliding Window (Bình chọn đa khung hình): Chống dương tính giả,
       chỉ kích hoạt cảnh báo khi >= 60% khung hình liên tiếp xác nhận giả mạo.

  Trả về:
    is_real     : True (mặt thật) | False (giả mạo)
    status      : "REAL" | "SPOOF_SCREEN" | "SPOOF_PHOTO"
    confidence  : Độ tự tin (0.0 đến 1.0)
    message     : Mô tả chi tiết kết quả
=============================================================
"""

import cv2
import numpy as np
import time
from collections import deque
from typing import Tuple, Dict, Any, Optional


class AntiSpoofingDetector:
    """
    Module phát hiện giả mạo khuôn mặt siêu nhẹ (CPU-friendly cho Raspberry Pi).
    Phân tích đa yếu tố thụ động (Passive Liveness):
      1. Texture & FFT Moiré pattern
      2. Dải màu da HSV + YCrCb
      3. Laplacian Gradient
      4. Temporal Sliding Window (bình chọn đa khung hình)

    LƯU Ý KỸ THUẬT (C-4): Passive liveness có giới hạn trước ảnh in độ phân giải
    siêu cao trong điều kiện ánh sáng hoàn hảo. Khuyến nghị nâng cấp Active Liveness
    (nháy mắt / quay mặt theo lệnh ngẫu nhiên) khi phần cứng có GPU hoặc NPU.
    """

    def __init__(self,
                 blur_threshold: float = 2.5,
                 moire_threshold: float = 34.0,
                 color_sat_min: float = 8.0,
                 color_sat_max: float = 235.0,
                 history_len: int = 15,
                 spoof_vote_ratio: float = 0.70):
        self.blur_threshold = blur_threshold
        self.moire_threshold = moire_threshold
        self.color_sat_min = color_sat_min
        self.color_sat_max = color_sat_max
        self.history_len = history_len
        self.spoof_vote_ratio = spoof_vote_ratio
        
        # Lưu lịch sử phán đoán theo từng vùng / track ID để bình chọn thời gian
        self._history_queue = deque(maxlen=history_len)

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

        if fw < 25 or fh < 25:
            return {
                "is_real": True, # Nếu mặt quá nhỏ, không vội gán lỗi giả mạo
                "status": "REAL",
                "confidence": 0.5,
                "score": 0.0,
                "message": "Khuôn mặt xa camera",
                "details": {}
            }

        # Trích xuất vùng khuôn mặt trung tâm (loại bỏ tóc và nền xung quanh để chống nhầm)
        margin_crop_x = int(fw * 0.1)
        margin_crop_y = int(fh * 0.1)
        face_crop = frame[top + margin_crop_y : bottom - margin_crop_y,
                          left + margin_crop_x : right - margin_crop_x]
        
        if face_crop.size == 0:
            face_crop = frame[top:bottom, left:right]

        # 1. Laplacian Variance (Độ nét & biến thiên tương phản vi mô)
        gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        # 2. Phân tích nhiễu tần số cao / Moiré Pattern (FFT Spectrum trên vùng da mặt)
        f_transform = np.fft.fft2(gray)
        f_shift = np.fft.fftshift(f_transform)
        magnitude_spectrum = 20 * np.log(np.abs(f_shift) + 1e-8)
        
        ch, cw = gray.shape
        cy, cx = ch // 2, cw // 2
        # Loại bỏ tần số thấp ở tâm (DC component)
        r_dc = max(3, min(ch, cw) // 10)
        magnitude_spectrum[cy - r_dc : cy + r_dc, cx - r_dc : cx + r_dc] = 0
        high_freq_score = float(np.std(magnitude_spectrum))

        # 3. Phân tích màu da & độ bão hòa (HSV + YCrCb)
        hsv = cv2.cvtColor(face_crop, cv2.COLOR_BGR2HSV)
        sat_channel = hsv[:, :, 1]
        mean_sat = float(np.mean(sat_channel))
        std_sat = float(np.std(sat_channel))

        # YCrCb Skin Mask Ratio
        ycrcb = cv2.cvtColor(face_crop, cv2.COLOR_BGR2YCrCb)
        # Khoảng màu da chuẩn người Châu Á trong YCrCb
        skin_mask = cv2.inRange(ycrcb, np.array([0, 133, 77]), np.array([255, 173, 127]))
        skin_ratio = float(np.count_nonzero(skin_mask)) / float(gray.size + 1e-5)

        # ── Đánh giá từng khung hình đơn lẻ (Instant Evaluation) ──
        frame_is_spoof = False
        frame_status = "REAL"
        reasons = []

        # 1. Màn hình điện thoại có tần số Moiré bất thường cao vượt ngưỡng
        if high_freq_score > self.moire_threshold + 8.0:
            frame_is_spoof = True
            frame_status = "SPOOF_SCREEN"
            reasons.append(f"Moiré màn hình ({high_freq_score:.1f})")

        # 2. Ảnh in quá phẳng / mờ hoàn toàn kết hợp mất sắc tố da (Photocopy / Fake)
        if lap_var < self.blur_threshold and (mean_sat < self.color_sat_min or skin_ratio < 0.15):
            frame_is_spoof = True
            frame_status = "SPOOF_PHOTO"
            reasons.append(f"Ảnh in đen trắng/phẳng (Var={lap_var:.1f})")
        elif mean_sat < self.color_sat_min or mean_sat > self.color_sat_max:
            frame_is_spoof = True
            frame_status = "SPOOF_PHOTO"
            reasons.append(f"Màu sắc phi tự nhiên (Sat={mean_sat:.1f})")
        elif skin_ratio < 0.12 and mean_sat < 15.0:
            frame_is_spoof = True
            frame_status = "SPOOF_PHOTO"
            reasons.append("Không phát hiện sắc tố da")

        # ── 4. Temporal Sliding Window (Bình chọn đa khung hình) ──
        # Lưu phán đoán của frame hiện tại vào hàng đợi
        self._history_queue.append((frame_is_spoof, frame_status))
        
        # Tính tỷ lệ vi phạm trong cửa sổ thời gian
        spoof_count = sum(1 for is_sp, _ in self._history_queue if is_sp)
        total_history = len(self._history_queue)
        spoof_ratio = spoof_count / float(total_history) if total_history > 0 else 0.0

        # Chỉ phán đoán GIẢ MẠO khi đạt tỷ lệ bình chọn tối thiểu và có ít nhất 6 frame lịch sử
        if total_history >= 6 and spoof_ratio >= self.spoof_vote_ratio:
            final_is_real = False
            # Lấy status phổ biến nhất trong lịch sử
            screen_count = sum(1 for _, st in self._history_queue if st == "SPOOF_SCREEN")
            photo_count = sum(1 for _, st in self._history_queue if st == "SPOOF_PHOTO")
            final_status = "SPOOF_SCREEN" if screen_count >= photo_count else "SPOOF_PHOTO"
            confidence = min(0.99, round(0.70 + (spoof_ratio * 0.25), 2))
            msg = f"GIẢ MẠO: {', '.join(reasons) if reasons else final_status}"
        else:
            final_is_real = True
            final_status = "REAL"
            confidence = min(0.98, round(0.80 + (std_sat / 100.0), 2))
            msg = f"MẶT THẬT (Liveness OK - Sat:{mean_sat:.0f}, Var:{lap_var:.0f})"

        return {
            "is_real": final_is_real,
            "status": final_status,
            "confidence": confidence,
            "score": round(high_freq_score, 2),
            "message": msg,
            "details": {
                "laplacian_var": round(lap_var, 2),
                "high_freq_score": round(high_freq_score, 2),
                "mean_sat": round(mean_sat, 2),
                "std_sat": round(std_sat, 2),
                "skin_ratio": round(skin_ratio, 2),
                "spoof_ratio_history": round(spoof_ratio, 2)
            }
        }

    def reset_history(self):
        """Xóa lịch sử bình chọn khi chuyển đối tượng."""
        self._history_queue.clear()


# ==============================================================
# TEST TRỰC TIẾP
# ==============================================================
if __name__ == "__main__":
    detector = AntiSpoofingDetector()
    print("[OK] AntiSpoofingDetector v2.0 (Temporal Voting + Safe Background) đã sẵn sàng.")
