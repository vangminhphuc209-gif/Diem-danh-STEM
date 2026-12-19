# -*- coding: utf-8 -*-
"""
=============================================================
  MODULE PHAN TICH MAU SAC TRANG PHUC
  uniform_color_analyzer.py

  Phan tich mau sac ao va quan bang khong gian mau HSV.
  KHONG can training AI - chay tuc thi, on dinh cao.

  Quy dinh:
    Thu 2  : Trang phuc dan toc   (xu ly boi TFLite AI)
    Thu 3  : Ao TRANG + Quan TOI MAU
    Thu 4  : Tu do co co          (khong check tu dong)
    Thu 5  : Ao TRANG + Quan TOI MAU
    Thu 6  : Ao XANH DUONG (doan) + Quan TOI MAU
    Thu 7  : Nghi
    CN     : Nghi

  Calibration:
    Chay step1_hsv_calibrator.py -> luu data/hsv_config.json
    Module nay tu dong load config do neu ton tai,
    fallback ve gia tri mac dinh neu chua calibrate.
=============================================================
"""

import cv2
import numpy as np
import json
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import Tuple, Optional


# ==================== TU DONG LOAD CALIBRATION CONFIG ====================
_BASE = Path(__file__).parent
_CANDIDATE_CONFIG_PATHS = [
    _BASE.parent / "data" / "hsv_config.json",          # edge/data/hsv_config.json
    _BASE / "data" / "hsv_config.json",                 # edge/uniform/data/hsv_config.json
    _BASE.parent / "tools" / "data" / "hsv_config.json",# edge/tools/data/hsv_config.json
]
_CONFIG_PATH = next((p for p in _CANDIDATE_CONFIG_PATHS if p.exists()), _BASE.parent / "data" / "hsv_config.json")

# Gia tri mac dinh (dung khi chua calibrate - toi uu do chinh xac cao cho cong truong)
_DEFAULTS = {
    "white"      : {"s_max": 70,  "v_min": 145},
    "blue"       : {"h_min": 85,  "h_max": 138, "s_min": 40, "v_min": 35},
    "dark_pants" : {"v_max": 115, "ratio_min": 0.42},
    "options"    : {"waist_up_auto_ignore_pants": True},
    # Ao khoac dong phuc truong (mac ben ngoai) - hop le tu Thu 2 den Thu 6.
    # Ao khoac truong PTDTNT-THPT Lai Chau: nguc/vai TRANG, than duoi + tay XANH DUONG dam,
    # co xanh, soc chu V. Mau: white/navy/blue/black/gray/red.
    # Chinh trong data/hsv_config.json -> "school_jacket".
    "school_jacket": {
        "enabled"         : True,
        "body_colors"     : ["white", "blue"],   # 2 dai ben (tay/vat ao) phai la trang hoac xanh
        "side_body_min"   : 0.45,
        "accent"          : None,
        "accent_min"      : 0.0,
        "required_colors" : {"white": 0.10, "blue": 0.20},
        "layout"          : {"bottom": "blue"},   # xanh nhieu hon o nua duoi (than duoi + tay ao)
        "valid_weekdays"  : [0, 1, 2, 3, 4],
    },
}

def _load_hsv_config() -> dict:
    """Load HSV config tu file JSON neu co, fallback ve default."""
    if _CONFIG_PATH.exists():
        try:
            with open(_CONFIG_PATH, encoding="utf-8") as f:
                cfg = json.load(f)
            print(f"[ColorAnalyzer] Da load HSV config tu: {_CONFIG_PATH}")
            cal_time = cfg.get("calibrated_at", "?")
            print(f"                Calibrated at: {cal_time}")
            # Merge voi default de dam bao day du key
            merged = {k: dict(v) for k, v in _DEFAULTS.items()}
            for section in ("white", "blue", "dark_pants", "options", "school_jacket"):
                if section in cfg:
                    merged[section].update(cfg[section])
            return merged
        except Exception as e:
            print(f"[ColorAnalyzer] WARN: Loi doc config ({e}) - Dung gia tri mac dinh")
    return {k: dict(v) for k, v in _DEFAULTS.items()}

_CFG = _load_hsv_config()

# ==================== CAU HINH MAU HSV ====================
# HSV: H(0-179), S(0-255), V(0-255) trong OpenCV
# (Cac bien nay duoc cap nhat tu _CFG, co the ghi de bang calibration)

# Ao trang: Sac bao hoa thap (it mau), Do sang cao
WHITE_S_MAX = _CFG["white"]["s_max"]    # Saturation <= 70: bat tot duoi nang vang som
WHITE_V_MIN = _CFG["white"]["v_min"]    # Value >= 145: bat tot trong bong ram cong truong

# Ao xanh duong (doan vien): Hue trong vung xanh duong
BLUE_H_MIN  = _CFG["blue"]["h_min"]     # Hue bat dau vung xanh duong
BLUE_H_MAX  = _CFG["blue"]["h_max"]     # Hue ket thuc vung xanh duong
BLUE_S_MIN  = _CFG["blue"]["s_min"]     # Du bao hoa (khong phai xam)
BLUE_V_MIN  = _CFG["blue"]["v_min"]     # Khong qua toi

# Quan toi mau: Do sang (Value) thap hoac xanh den
DARK_V_MAX      = _CFG["dark_pants"]["v_max"]       # Value <= 115: bao gom ca quan vai/jean toi mau
DARK_RATIO_MIN  = _CFG["dark_pants"]["ratio_min"]   # >= 42%
WAIST_UP_IGNORE = _CFG.get("options", {}).get("waist_up_auto_ignore_pants", False)

JACKET_CFG = _CFG.get("school_jacket", {})

# Nguong do chinh xac toi thieu de chap nhan ket qua
MIN_PIXEL_RATIO = 0.42  # 42% pixels vung nguc phai khop moi duoc tin tuong


# ==================== KET QUA ====================
@dataclass
class ColorCheckResult:
    status: str          # "OK" / "FAIL" / "SKIP" / "UNCLEAR"
    is_shirt_ok: bool
    is_pants_ok: bool
    shirt_color: str     # Ten mau phat hien duoc
    pants_color: str     # "toi" / "sang" / "khong ro"
    shirt_ratio: float   # Ti le pixels khop voi mau quy dinh (0.0-1.0)
    pants_dark_ratio: float  # Ti le pixels toi mau o vung quan
    message: str
    debug_colors: dict   # Thong tin debug
    has_badge: bool = True        # Phat hien huy hieu / the hoc sinh nguc trai


# ==================== CLASS CHINH ====================
class UniformColorAnalyzer:
    """
    Phan tich trang phuc bang mau sac HSV.
    Ket hop voi uniform_checker.py de kiem tra day du.

    Neu pose_estimator duoc cung cap, su dung YOLOv8-Pose de xac dinh
    chinh xac vung ao/quan theo khop xuong thay vi ti le co dinh.
    """

    # Chia khung hinh thanh vung ao va quan (fallback khi khong co pose)
    # Vung ao: tu 15% den 55% chieu cao (tranh mat, co)
    # Vung quan: tu 55% den 90% chieu cao (tranh giay)
    SHIRT_ZONE = (0.15, 0.55)
    PANTS_ZONE = (0.55, 0.90)

    def __init__(self, pose_estimator=None):
        """
        Args:
            pose_estimator: Instance cua PoseEstimator (edge/pose_estimator.py).
                           None = chi dung phuong phap HSV voi ti le co dinh.
        """
        self.pose_estimator = pose_estimator
        if pose_estimator is not None and pose_estimator.available:
            print("[ColorAnalyzer] Che do: Pose-guided zones (YOLOv8-Pose)")
        else:
            print("[ColorAnalyzer] Che do: Fixed-ratio zones (fallback)")

    # ----------------------------------------------------------------
    # HAM CHINH: KIEM TRA TRANG PHUC THEO NGAY
    # ----------------------------------------------------------------
    def check(self, frame: np.ndarray,
              body_box: Optional[Tuple] = None,
              weekday: Optional[int] = None,
              face_box: Optional[Tuple] = None) -> ColorCheckResult:
        """
        Kiem tra trang phuc dua tren mau sac.

        Args:
            frame    : Anh BGR tu camera
            body_box : (x, y, w, h) vung than nguoi. None = dung toan bo anh
            weekday  : 0=T2, 1=T3, 2=T4, 3=T5, 4=T6, 5=T7, 6=CN
                       None = tu dong lay ngay hom nay

        Returns:
            ColorCheckResult
        """
        if weekday is None:
            weekday = datetime.now().weekday()

        # Cat vung than nguoi
        body_region = self._crop_body(frame, body_box)

        # [fix] Bu sang tong the (lighting compensation) truoc khi phan tich.
        # Nguong HSV trong config.py/hsv_config.json duoc calibrate theo 1
        # dieu kien anh sang/camera cu the -> neu doi phong hoc/camera khac,
        # do sang tong the lech di se lam sai lech ket qua "trang" hay "toi".
        # Tinh 1 he so bu (v_gain) tu chinh vung than nguoi trong frame HIEN
        # TAI, ap dung DONG NHAT cho ca vung ao va vung quan de giu nguyen
        # do tuong phan tuong doi giua ao/quan (khong dung equalizeHist rieng
        # tung vung vi se "xoa" luon do tuong phan can phan biet).
        # Day la giai phap giam nhay cam anh sang o muc vua phai — van
        # KHUYEN NGHI chay lai step1_hsv_calibrator.py neu doi phong/camera
        # co dieu kien anh sang qua khac biet.
        v_gain = self._compute_lighting_gain(body_region)

        # =====================================================================
        # BUOC 1: Thu dung YOLOv8-Pose de xac dinh vung ao/quan chinh xac
        # =====================================================================
        pose_zones = None
        used_pose  = False
        if self.pose_estimator is not None and self.pose_estimator.available:
            try:
                pose_zones = self.pose_estimator.get_body_zones(frame, body_box)
            except Exception as _pe_err:
                pose_zones = None

        if pose_zones is not None:
            # --- Pose thanh cong: dung zone tu khop xuong ---
            shirt_zone = pose_zones["shirt_zone"]
            pants_zone = pose_zones["pants_zone"]
            is_pants_visible = pose_zones["is_pants_visible"]
            used_pose = True
        elif self.pose_estimator is not None and self.pose_estimator.available:
            # [fix K1] YOLOv8-Pose dang san sang nhung KHONG tim thay khung xuong nguoi trong body_box
            # -> vung nay chi la nen (tuong/cong/ghe) sau khi HS da di qua -> SKIP ngay, khong phan tich HSV
            # va khong luu anh rac vao shirt_classifier dataset.
            return ColorCheckResult(
                status="SKIP", is_shirt_ok=True, is_pants_ok=True,
                shirt_color="khong_co_nguoi", pants_color="khong_xac_dinh",
                shirt_ratio=0.0, pants_dark_ratio=0.0,
                message="Khong phat hien khung xuong nguoi trong vung kiem tra - bo qua",
                debug_colors={"_used_pose": False, "_pose_zones": None, "_face_box": face_box},
            )
        else:
            # --- Fallback (chi khi khong cai YOLOv8-Pose): ti le co dinh ---
            shirt_zone = self.SHIRT_ZONE
            pants_zone = self.PANTS_ZONE
            is_pants_visible = None   # Chua biet

        # [fix] Vung ao KHONG duoc chua khuon mat: nguoi dung gan camera thi khung nguoi chi tu dau
        # den nguc, ti le co dinh 15-55% roi trung mat -> mau da bi tinh la "co do".
        # Biet vi tri mat (top,right,bottom,left) -> vung ao bat dau duoi cam (+ 1/4 chieu cao mat cho co).
        if face_box is not None and body_box is not None:
            try:
                ft, _fr, fb, _fl = face_box
                _bx, _by, _bw, _bh = body_box
                below_chin = (fb + 0.25 * (fb - ft) - _by) / float(max(1, _bh))
                if below_chin >= 0.80:
                    # [fix K2] Cam nam qua thap trong body_box (<20% than ao con lai trong khung) -> bo qua
                    return ColorCheckResult(
                        status="SKIP", is_shirt_ok=True, is_pants_ok=True,
                        shirt_color="khong_ro", pants_color="khong_xac_dinh",
                        shirt_ratio=0.0, pants_dark_ratio=0.0,
                        message="Chua thay du vung than ao (mat qua gan camera) - bo qua",
                        debug_colors={"_used_pose": used_pose, "_pose_zones": pose_zones, "_face_box": face_box},
                    )
                if shirt_zone[0] < below_chin < 0.80:
                    shirt_zone = (below_chin, max(shirt_zone[1], min(1.0, below_chin + 0.30)))
            except Exception:
                pass

        # [fix K2] Vung ao qua hep (<18% chieu cao hoac <36 px) -> khong du mau tin cay de phat vi pham
        if shirt_zone[1] - shirt_zone[0] < 0.18:
            return ColorCheckResult(
                status="SKIP", is_shirt_ok=True, is_pants_ok=True,
                shirt_color="khong_ro", pants_color="khong_xac_dinh",
                shirt_ratio=0.0, pants_dark_ratio=0.0,
                message="Vung ao trong khung qua hep - bo qua",
                debug_colors={"_used_pose": used_pose, "_pose_zones": pose_zones, "_face_box": face_box},
            )

        # =====================================================================
        # BUOC 2: Cat vung ao va quan theo zones da chon
        # =====================================================================
        shirt_region = self._get_zone(body_region, *shirt_zone)
        if shirt_region is None or shirt_region.size == 0 or shirt_region.shape[0] < 32 or shirt_region.shape[1] < 24:
            return ColorCheckResult(
                status="SKIP", is_shirt_ok=True, is_pants_ok=True,
                shirt_color="khong_ro", pants_color="khong_xac_dinh",
                shirt_ratio=0.0, pants_dark_ratio=0.0,
                message="Kich thuoc vung ao qua nho - bo qua",
                debug_colors={"_used_pose": used_pose, "_pose_zones": pose_zones, "_face_box": face_box},
            )
        pants_region = self._get_zone(body_region, *pants_zone)

        # Phan tich mau
        shirt_analysis = self._analyze_shirt_region(shirt_region, v_gain)
        pants_analysis = self._analyze_pants_darkness(pants_region)
        self._apply_shirt_ai(shirt_region, shirt_analysis)

        # =====================================================================
        # BUOC 3: Xac dinh is_waist_up (quan ngoai khung / khong phat hien duoc)
        # =====================================================================
        is_waist_up = False
        fh, fw = frame.shape[:2]
        if body_box is not None:
            bx, by, bw, bh = body_box
            aspect_ratio = float(bh) / max(1, bw)
            touches_bottom = (by + bh >= fh - 35)
        else:
            aspect_ratio = float(fh) / max(1, fw)
            touches_bottom = True

        if used_pose:
            # Pose-guided: chi coi la waist_up khi YOLO bao khong thay chan/goi
            if not is_pants_visible:
                is_waist_up = True
        else:
            # Fallback heuristic (logic cu):
            # 1. Vung quan trong hoac khong hop le
            # 2. Khung cat mep duoi frame va ti le khung < 1.95 (nua nguoi)
            # 3. Vung quan bi mau ao tran xuong
            if pants_region is None or pants_region.size == 0:
                is_waist_up = True
            elif touches_bottom and aspect_ratio < 1.95:
                is_waist_up = True
            elif pants_region is not None and pants_region.size > 0:
                p_hsv = cv2.cvtColor(pants_region, cv2.COLOR_BGR2HSV)
                if v_gain > 1.0:
                    v_ch = p_hsv[:, :, 2].astype(np.float32) * v_gain
                    p_hsv[:, :, 2] = np.clip(v_ch, 0, 255).astype(np.uint8)
                p_total = max(1, p_hsv.shape[0] * p_hsv.shape[1])

                pw_mask1 = cv2.inRange(p_hsv, np.array([0, 0, WHITE_V_MIN]), np.array([179, WHITE_S_MAX, 255]))
                pw_mask2 = cv2.inRange(p_hsv, np.array([0, 0, 115]), np.array([179, 35, WHITE_V_MIN]))
                pw_ratio = float(np.sum(cv2.bitwise_or(pw_mask1, pw_mask2) > 0)) / p_total

                pb_mask = cv2.inRange(p_hsv, np.array([BLUE_H_MIN, BLUE_S_MIN, BLUE_V_MIN]), np.array([BLUE_H_MAX, 255, 255]))
                pb_ratio = float(np.sum(pb_mask > 0)) / p_total

                if shirt_analysis["detected"] == "trang" and pw_ratio >= 0.25 and touches_bottom:
                    is_waist_up = True
                elif shirt_analysis["detected"] == "xanh_duong" and pb_ratio >= 0.25 and touches_bottom:
                    is_waist_up = True

        if is_waist_up:
            pants_analysis["color_desc"] = "khong_xac_dinh"
            pants_analysis["is_dark"] = False

        # Luu pose_zones vao debug (de hien thi trong draw_result)
        pants_analysis["_pose_zones"]  = pose_zones
        pants_analysis["_used_pose"]   = used_pose
        pants_analysis["_shirt_zone"]  = tuple(round(float(v), 2) for v in shirt_zone)
        pants_analysis["_face_box"]    = face_box

        # Ao khoac dong phuc truong mac ben ngoai -> hop le Thu 2..Thu 6 (bat ke ao ben trong)
        jacket = self._detect_school_jacket(
            self._get_zone(body_region, *shirt_zone, x_crop_margin=0.0), v_gain)
        if jacket["is_jacket"] and weekday in JACKET_CFG.get("valid_weekdays", [0, 1, 2, 3, 4]):
            debug = {**shirt_analysis, **jacket, "shirt_hsv_mean": shirt_analysis["dominant_hsv"],
                     "dark_pants_ratio": pants_analysis["dark_ratio"], "is_waist_up": is_waist_up,
                     "_pose_zones": pose_zones, "_used_pose": used_pose}
            return ColorCheckResult(
                status="OK", is_shirt_ok=True, is_pants_ok=True,
                shirt_color="Ao khoac truong",
                pants_color="khong_xac_dinh" if is_waist_up else pants_analysis["color_desc"],
                shirt_ratio=jacket["jacket_side_ratio"],
                pants_dark_ratio=pants_analysis["dark_ratio"],
                message="OK: Ao khoac dong phuc truong",
                debug_colors=debug,
            )

        # Ap dung quy dinh theo ngay
        return self._apply_rule(weekday, shirt_analysis, pants_analysis, is_waist_up=is_waist_up)

    @staticmethod
    def _apply_shirt_ai(shirt_region, shirt_analysis: dict) -> None:
        """[ao co / ao doan] Bo phan loai ao (shirt_model.onnx) lam Y KIEN THU 2 cho luat mau:
        chi NANG ket qua len 'co_do' / 'xanh_duong' khi AI rat chac (>= 0.85) VA mau cung phu hop mot phan
        (anh sang lech lam ti le mau thap). AI khong bao gio tu minh danh truot -> khong tang vi pham sai.
        Dong thoi luu anh vung ao de giao vien duyet va huan luyen lai."""
        try:
            try:
                from uniform.shirt_classifier import get_shirt_classifier
            except ImportError:
                from shirt_classifier import get_shirt_classifier
            sc = get_shirt_classifier()
            pred = sc.predict(shirt_region) if sc.available else None
            det = shirt_analysis.get("detected")
            if pred:
                label, conf = pred
                shirt_analysis["ai_label"], shirt_analysis["ai_conf"] = label, round(conf, 3)
                if conf >= 0.85 and det not in ("co_do", "xanh_duong"):
                    if label == "ao_co_do" and shirt_analysis.get("red_ratio", 0.0) >= 0.12:
                        shirt_analysis["detected"] = "co_do"
                    elif label == "ao_doan" and shirt_analysis.get("blue_ratio", 0.0) >= 0.15:
                        shirt_analysis["detected"] = "xanh_duong"
            auto = pred[0] if pred else {"co_do": "ao_co_do", "xanh_duong": "ao_doan"}.get(det, "khac")
            sc.collect(shirt_region, auto)
        except Exception:
            pass

    @staticmethod
    def _compute_lighting_gain(body_region: np.ndarray,
                                target_median_v: float = 135.0,
                                gain_min: float = 1.0,
                                gain_max: float = 1.5) -> float:
        """Tinh he so bu do sang chi khi anh bi thieu sang (median_v < 135).
        Tuyet doi khong giam do sang (gain >= 1.0) de tranh lam toi ao trang ngoai troi."""
        if body_region is None or body_region.size == 0:
            return 1.0
        hsv = cv2.cvtColor(body_region, cv2.COLOR_BGR2HSV)
        median_v = float(np.median(hsv[:, :, 2]))
        if median_v < 1 or median_v >= target_median_v:
            return 1.0
        gain = target_median_v / median_v
        return float(np.clip(gain, gain_min, gain_max))

    # ----------------------------------------------------------------
    # CAC HAM PHAN TICH MAU
    # ----------------------------------------------------------------
    def _analyze_shirt_region(self, region: np.ndarray, v_gain: float = 1.0) -> dict:
        """Phan tich mau ao: trang, xanh duong, hay khac voi co che phat hien mau xung dot."""
        if region is None or region.size == 0:
            return {"detected": "unknown", "white_ratio": 0.0,
                    "blue_ratio": 0.0, "conflict_ratio": 0.0, "dominant_hsv": (0, 0, 0)}

        hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
        if v_gain > 1.0:
            v_ch = hsv[:, :, 2].astype(np.float32) * v_gain
            hsv[:, :, 2] = np.clip(v_ch, 0, 255).astype(np.uint8)
        total_pixels = max(1, hsv.shape[0] * hsv.shape[1])

        # --- Kiem tra MAU TRANG ---
        # 1. Trang tieu chuan: Saturation <= WHITE_S_MAX, Value >= WHITE_V_MIN
        white_mask1 = cv2.inRange(
            hsv,
            np.array([0,         0,           WHITE_V_MIN]),
            np.array([179,       WHITE_S_MAX, 255])
        )
        # 2. Trang trong bong ram / sang som: Saturation rat thap (<= 35), Value >= 115
        white_mask2 = cv2.inRange(
            hsv,
            np.array([0,         0,           115]),
            np.array([179,       35,          WHITE_V_MIN])
        )
        white_mask = cv2.bitwise_or(white_mask1, white_mask2)
        white_ratio = float(np.sum(white_mask > 0)) / total_pixels

        # --- Kiem tra MAU XANH DUONG (Ao Doan / Ao Thanh nien Viet Nam) ---
        blue_mask = cv2.inRange(
            hsv,
            np.array([BLUE_H_MIN, BLUE_S_MIN, BLUE_V_MIN]),
            np.array([BLUE_H_MAX, 255,        255])
        )
        blue_ratio = float(np.sum(blue_mask > 0)) / total_pixels

        # --- Kiem tra MAU CO DO SAO VANG (Ao Co Do) ---
        red_mask1 = cv2.inRange(hsv, np.array([0, 70, 50]), np.array([12, 255, 255]))
        red_mask2 = cv2.inRange(hsv, np.array([168, 70, 50]), np.array([179, 255, 255]))
        red_mask = cv2.bitwise_or(red_mask1, red_mask2)
        red_ratio = float(np.sum(red_mask > 0)) / total_pixels

        yellow_mask = cv2.inRange(hsv, np.array([18, 70, 80]), np.array([38, 255, 255]))
        yellow_ratio = float(np.sum(yellow_mask > 0)) / total_pixels

        # --- KIEM TRA MAU XUNG DOT (CONFLICT COLORS) ---
        # Mau sac dam: Saturation > 65 va Value > 50 (do, vang, cam, tim, xanh la...)
        # Hoac mau toi han: Value < 75 (den, xam dam, nau)
        conflict_mask1 = cv2.inRange(hsv, np.array([0, 65, 50]), np.array([179, 255, 255]))
        conflict_mask2 = cv2.inRange(hsv, np.array([0, 0, 0]), np.array([179, 255, 75]))
        conflict_mask = cv2.bitwise_or(conflict_mask1, conflict_mask2)
        conflict_ratio = float(np.sum(conflict_mask > 0)) / total_pixels

        # --- [fix 2026-12-16] TRANG AM XANH (bong ram / troi am u / can bang trang lech lanh) ---
        # Ao trang trong bong ram do duoc S 80-113, V 235-249, H ~105-115 -> truot ca 2 mask trang,
        # lai bi tinh la "xanh duong" + "mau xung dot" (thu tren anh 10 HS ao trang: 10/10 bi bao sai).
        # Xanh that cua ao khoac/ao doan dam hon nhieu (S trung vi ~180, chi 5-11% pixel roi vao vung nay).
        # CHI dung cho ngay quy dinh AO TRANG (xem _apply_rule) de khong anh huong ngay ao doan xanh.
        cool_white_mask = cv2.inRange(hsv, np.array([90, 0, 215]), np.array([130, 125, 255]))
        cool_white_mask = cv2.bitwise_and(cool_white_mask, cv2.bitwise_not(white_mask))
        white_cool_ratio = float(np.sum(cool_white_mask > 0)) / total_pixels
        conflict_wb_ratio = float(np.sum(cv2.bitwise_and(conflict_mask, cv2.bitwise_not(cool_white_mask)) > 0)) / total_pixels

        # Mau trung binh de debug
        mean_hsv = cv2.mean(hsv)[:3]

        # Quyet dinh mau chinh voi do chinh xac cao:
        if white_ratio >= MIN_PIXEL_RATIO and conflict_ratio <= 0.35:
            detected = "trang"
        elif red_ratio >= 0.24:
            detected = "co_do"
        elif blue_ratio >= 0.28:
            detected = "xanh_duong"
        elif white_ratio >= 0.20:
            detected = "co_trang_1_phan"  # Co trang nhung khong du chuan dong phuc
        else:
            detected = "khac"

        return {
            "detected"      : detected,
            "white_ratio"   : round(white_ratio, 3),
            "blue_ratio"    : round(blue_ratio, 3),
            "red_ratio"     : round(red_ratio, 3),
            "yellow_ratio"  : round(yellow_ratio, 3),
            "conflict_ratio": round(conflict_ratio, 3),
            "white_cool_ratio" : round(white_cool_ratio, 3),
            "conflict_wb_ratio": round(conflict_wb_ratio, 3),
            "dominant_hsv"  : tuple(int(x) for x in mean_hsv),
        }

    @staticmethod
    def _color_mask(hsv: np.ndarray, name: str) -> np.ndarray:
        """Mask HSV theo ten mau (dung cho ao khoac truong)."""
        if name == "white":
            return cv2.bitwise_or(
                cv2.inRange(hsv, np.array([0, 0, WHITE_V_MIN]), np.array([179, WHITE_S_MAX, 255])),
                cv2.inRange(hsv, np.array([0, 0, 115]), np.array([179, 35, WHITE_V_MIN])))
        if name == "navy":    # xanh than / xanh tim than
            return cv2.inRange(hsv, np.array([95, 50, 15]), np.array([135, 255, 150]))
        if name == "blue":
            return cv2.inRange(hsv, np.array([BLUE_H_MIN, BLUE_S_MIN, BLUE_V_MIN]), np.array([BLUE_H_MAX, 255, 255]))
        if name == "black":
            return cv2.inRange(hsv, np.array([0, 0, 0]), np.array([179, 255, 70]))
        if name == "gray":
            return cv2.inRange(hsv, np.array([0, 0, 70]), np.array([179, 40, 170]))
        if name == "red":
            return cv2.bitwise_or(cv2.inRange(hsv, np.array([0, 70, 50]), np.array([12, 255, 255])),
                                  cv2.inRange(hsv, np.array([168, 70, 50]), np.array([179, 255, 255])))
        return np.zeros(hsv.shape[:2], np.uint8)

    def _detect_school_jacket(self, region: np.ndarray, v_gain: float = 1.0) -> dict:
        """Phat hien ao khoac dong phuc truong mac ben ngoai.

        Ao khoac (ke ca khi mo khoa) luon phu 2 dai ben than (tay + vat ao), con giua nguc co the
        lo ao ben trong. Nen: 2 dai ben (0-30%, 70-100% chieu ngang) phai la mau than ao khoac,
        va (neu cau hinh) phai co mau phoi dac trung cua ao khoac truong.
        """
        out = {"is_jacket": False, "jacket_side_ratio": 0.0, "jacket_accent_ratio": 0.0}
        if not JACKET_CFG.get("enabled", False) or region is None or region.size == 0:
            return out
        hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
        if v_gain > 1.0:
            hsv[:, :, 2] = np.clip(hsv[:, :, 2].astype(np.float32) * v_gain, 0, 255).astype(np.uint8)
        w = hsv.shape[1]
        if w < 10 or hsv.shape[0] < 10:
            return out
        body = np.zeros(hsv.shape[:2], np.uint8)
        for c in JACKET_CFG.get("body_colors", []) or []:
            body = cv2.bitwise_or(body, self._color_mask(hsv, c))
        lw, rw = int(w * 0.30), int(w * 0.70)
        side_l = float(np.mean(body[:, :lw] > 0))
        side_r = float(np.mean(body[:, rw:] > 0))
        side = min(side_l, side_r)   # ca 2 ben deu phai la ao khoac
        accent_name = JACKET_CFG.get("accent")
        accent = float(np.mean(self._color_mask(hsv, accent_name) > 0)) if accent_name else 1.0
        out["jacket_side_ratio"] = round(side, 3)
        out["jacket_accent_ratio"] = round(accent, 3)
        ok = (side >= float(JACKET_CFG.get("side_body_min", 0.40))
              and accent >= float(JACKET_CFG.get("accent_min", 0.05)))

        # Moi mau bat buoc phai chiem toi thieu 1 ti le (vd ao truong: trang >= 12%, xanh >= 20%)
        for cname, cmin in (JACKET_CFG.get("required_colors") or {}).items():
            r = float(np.mean(self._color_mask(hsv, cname) > 0))
            out[f"jacket_{cname}_ratio"] = round(r, 3)
            ok = ok and r >= float(cmin)

        # Bo cuc phoi mau: mau "top" nhieu o nua tren hon nua duoi, mau "bottom" nguoc lai
        # (ao truong: tren nguc/vai trang, duoi + tay xanh) -> chong nham ao trang + ba lo xanh...
        layout = JACKET_CFG.get("layout") or {}
        hh = hsv.shape[0] // 2
        if layout.get("top"):
            m = self._color_mask(hsv, layout["top"]) > 0
            t, b = float(m[:hh].mean()), float(m[hh:].mean())
            out["jacket_top_split"] = (round(t, 3), round(b, 3))
            ok = ok and t > b
        if layout.get("bottom"):
            m = self._color_mask(hsv, layout["bottom"]) > 0
            t, b = float(m[:hh].mean()), float(m[hh:].mean())
            out["jacket_bottom_split"] = (round(t, 3), round(b, 3))
            ok = ok and b > t
        out["is_jacket"] = ok
        return out

    def _analyze_pants_darkness(self, region: np.ndarray) -> dict:
        """Kiem tra quan co toi mau khong (chong nhan nham quan sang mau)."""
        if region is None or region.size == 0:
            return {"is_dark": False, "dark_ratio": 0.0, "mean_value": 255, "color_desc": "khong ro"}

        hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
        total_pixels = max(1, hsv.shape[0] * hsv.shape[1])

        # Toi mau 1: Den / Xam toi (Value <= DARK_V_MAX)
        dark_mask1 = cv2.inRange(
            hsv,
            np.array([0,   0,   0]),
            np.array([179, 255, DARK_V_MAX])
        )
        # Toi mau 2: Xanh den / tim than hoc sinh (Hue 100-140, Value <= 125)
        dark_mask2 = cv2.inRange(
            hsv,
            np.array([100, 35,  0]),
            np.array([140, 255, 125])
        )
        dark_mask = cv2.bitwise_or(dark_mask1, dark_mask2)
        dark_ratio  = float(np.sum(dark_mask > 0)) / total_pixels
        mean_value  = float(np.mean(hsv[:, :, 2]))  # Trung binh do sang

        # Phat hien quan sang mau (quan bo trang/kem/sang)
        bright_mask = cv2.inRange(hsv, np.array([0, 0, 145]), np.array([179, 80, 255]))
        bright_ratio = float(np.sum(bright_mask > 0)) / total_pixels

        # Quan dat chuan toi mau: dark_ratio >= DARK_RATIO_MIN va khong bi sang mau lan at
        is_dark = (dark_ratio >= DARK_RATIO_MIN) and (bright_ratio < 0.35)

        # Mo ta
        if dark_ratio >= 0.60:
            color_desc = "den/xanh den"
        elif is_dark:
            color_desc = "toi mau"
        elif bright_ratio >= 0.35 or mean_value > 165:
            color_desc = "sang mau"
        else:
            color_desc = "trung binh"

        return {
            "is_dark"     : is_dark,
            "dark_ratio"  : round(dark_ratio, 3),
            "bright_ratio": round(bright_ratio, 3),
            "mean_value"  : round(mean_value, 1),
            "color_desc"  : color_desc,
        }

    # ----------------------------------------------------------------
    # AP DUNG QUY DINH THEO NGAY TRONG TUAN
    # ----------------------------------------------------------------
    def _apply_rule(self, weekday: int,
                    shirt: dict, pants: dict,
                    is_waist_up: bool = False) -> ColorCheckResult:

        shirt_color = shirt["detected"]
        pants_desc  = pants["color_desc"]
        is_pants_dark = pants["is_dark"]

        debug = {
            "white_ratio"     : shirt.get("white_ratio", 0.0),
            "blue_ratio"      : shirt.get("blue_ratio", 0.0),
            "red_ratio"       : shirt.get("red_ratio", 0.0),
            "yellow_ratio"    : shirt.get("yellow_ratio", 0.0),
            "dark_pants_ratio": pants["dark_ratio"],
            "mean_pants_value": pants["mean_value"],
            "shirt_hsv_mean"  : shirt["dominant_hsv"],
            "is_waist_up"     : is_waist_up,
            "_pose_zones"     : pants.get("_pose_zones"),
            "_used_pose"      : pants.get("_used_pose", False),
            "_shirt_zone"     : pants.get("_shirt_zone"),
            "_face_box"       : pants.get("_face_box"),
        }

        # ----- THU 3 (weekday=1) va THU 5 (weekday=3): AO TRANG DONG PHUC, QUAN DAI MAU DEN -----
        if weekday in (1, 3):
            # Ao trang bi am xanh do bong ram -> van la ao trang (chi ap dung ngay ao trang)
            if (shirt_color != "trang"
                    and shirt.get("white_ratio", 0.0) + shirt.get("white_cool_ratio", 0.0) >= MIN_PIXEL_RATIO
                    and shirt.get("conflict_wb_ratio", 1.0) <= 0.35
                    and shirt.get("red_ratio", 0.0) < 0.15):
                shirt_color = "trang"
            is_shirt_ok = shirt_color in ("trang",)
            is_pants_ok = is_pants_dark

            if is_shirt_ok and is_pants_ok:
                return ColorCheckResult(
                    status="OK", is_shirt_ok=True, is_pants_ok=True,
                    shirt_color="Trang", pants_color=pants_desc,
                    shirt_ratio=shirt["white_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"OK: Ao trang dong phuc, quan dai mau den ({pants['dark_ratio']*100:.0f}% toi)",
                    debug_colors=debug
                )
            elif is_shirt_ok and is_waist_up:
                return ColorCheckResult(
                    status="OK", is_shirt_ok=True, is_pants_ok=True,
                    shirt_color="Trang", pants_color="khong_xac_dinh",
                    shirt_ratio=shirt["white_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message="OK: Ao trang dong phuc (Quan: Khong xac dinh - ngoai khung)",
                    debug_colors=debug
                )
            elif not is_shirt_ok and is_waist_up:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=True,
                    shirt_color=shirt_color, pants_color="khong_xac_dinh",
                    shirt_ratio=shirt["white_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI AO: Can ao trang dong phuc (phat hien: {shirt_color}) - Quan: Khong xac dinh",
                    debug_colors=debug
                )
            elif not is_shirt_ok and not is_pants_ok:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=False,
                    shirt_color=shirt_color, pants_color=pants_desc,
                    shirt_ratio=shirt["white_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message="SAI: Can ao trang dong phuc + quan dai mau den",
                    debug_colors=debug
                )
            elif not is_shirt_ok:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=True,
                    shirt_color=shirt_color, pants_color=pants_desc,
                    shirt_ratio=shirt["white_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI AO: Can ao trang dong phuc (phat hien: {shirt_color})",
                    debug_colors=debug
                )
            else:  # quan sai
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=True, is_pants_ok=False,
                    shirt_color="Trang", pants_color=pants_desc,
                    shirt_ratio=shirt["white_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI QUAN: Quan phai mau den (hien tai: {pants_desc})",
                    debug_colors=debug
                )

        # ----- THU 4 (weekday=2): AO CO DO SAO VANG, QUAN DAI TOI MAU -----
        elif weekday == 2:
            is_shirt_ok = shirt_color in ("co_do",)
            is_pants_ok = is_pants_dark
            red_pct = shirt.get("red_ratio", 0.0) * 100

            if is_shirt_ok and is_pants_ok:
                return ColorCheckResult(
                    status="OK", is_shirt_ok=True, is_pants_ok=True,
                    shirt_color="Co do sao vang", pants_color=pants_desc,
                    shirt_ratio=shirt.get("red_ratio", 0.0),
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"OK: Ao co do sao vang, quan dai toi mau ({red_pct:.0f}% do)",
                    debug_colors=debug
                )
            elif is_shirt_ok and is_waist_up:
                return ColorCheckResult(
                    status="OK", is_shirt_ok=True, is_pants_ok=True,
                    shirt_color="Co do sao vang", pants_color="khong_xac_dinh",
                    shirt_ratio=shirt.get("red_ratio", 0.0),
                    pants_dark_ratio=pants["dark_ratio"],
                    message="OK: Ao co do sao vang (Quan: Khong xac dinh - ngoai khung)",
                    debug_colors=debug
                )
            elif not is_shirt_ok and is_waist_up:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=True,
                    shirt_color=shirt_color, pants_color="khong_xac_dinh",
                    shirt_ratio=shirt.get("red_ratio", 0.0),
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI AO: Can ao co do sao vang (phat hien: {shirt_color}) - Quan: Khong xac dinh",
                    debug_colors=debug
                )
            elif not is_shirt_ok and not is_pants_ok:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=False,
                    shirt_color=shirt_color, pants_color=pants_desc,
                    shirt_ratio=shirt.get("red_ratio", 0.0),
                    pants_dark_ratio=pants["dark_ratio"],
                    message="SAI: Can ao co do sao vang + quan dai toi mau",
                    debug_colors=debug
                )
            elif not is_shirt_ok:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=is_pants_dark,
                    shirt_color=shirt_color, pants_color=pants_desc,
                    shirt_ratio=shirt.get("red_ratio", 0.0),
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI AO: Can ao co do sao vang (chi co {red_pct:.0f}% do)",
                    debug_colors=debug
                )
            else:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=True, is_pants_ok=False,
                    shirt_color="Co do sao vang", pants_color=pants_desc,
                    shirt_ratio=shirt.get("red_ratio", 0.0),
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI QUAN: Quan phai toi mau (hien tai: {pants_desc})",
                    debug_colors=debug
                )

        # ----- THU 6 (weekday=4): AO XANH DUONG (DOAN) + QUAN TOI -----
        elif weekday == 4:
            is_shirt_ok = shirt_color in ("xanh_duong",)
            is_pants_ok = is_pants_dark

            if is_shirt_ok and is_pants_ok:
                return ColorCheckResult(
                    status="OK", is_shirt_ok=True, is_pants_ok=True,
                    shirt_color="Xanh duong", pants_color=pants_desc,
                    shirt_ratio=shirt["blue_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"OK: Ao Thanh nien Viet Nam, quan dai toi mau ({shirt['blue_ratio']*100:.0f}% xanh)",
                    debug_colors=debug
                )
            elif is_shirt_ok and is_waist_up:
                # Ao doan xanh dung, quan chua xac dinh do ngoai khung -> Pass OK
                return ColorCheckResult(
                    status="OK", is_shirt_ok=True, is_pants_ok=True,
                    shirt_color="Xanh duong", pants_color="khong_xac_dinh",
                    shirt_ratio=shirt["blue_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message="OK: Ao doan xanh (Quan: Khong xac dinh - ngoai khung)",
                    debug_colors=debug
                )
            elif not is_shirt_ok and is_waist_up:
                # Ao doan chua dat va quan chua xac dinh -> Chi bao loi ao
                conf_pct = shirt["blue_ratio"] * 100
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=True,
                    shirt_color=shirt_color, pants_color="khong_xac_dinh",
                    shirt_ratio=shirt["blue_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI AO: Can ao doan xanh (chi co {conf_pct:.0f}% xanh) - Quan: Khong xac dinh",
                    debug_colors=debug
                )
            elif not is_shirt_ok and not is_pants_ok:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=False,
                    shirt_color=shirt_color, pants_color=pants_desc,
                    shirt_ratio=shirt["blue_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message="SAI: Can ao doan xanh + quan toi mau",
                    debug_colors=debug
                )
            elif not is_shirt_ok:
                conf_pct = shirt["blue_ratio"] * 100
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=False, is_pants_ok=is_pants_dark,
                    shirt_color=shirt_color, pants_color=pants_desc,
                    shirt_ratio=shirt["blue_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI AO: Can ao doan xanh duong (chi co {conf_pct:.0f}% xanh)",
                    debug_colors=debug
                )
            else:
                return ColorCheckResult(
                    status="FAIL", is_shirt_ok=True, is_pants_ok=False,
                    shirt_color="Xanh duong", pants_color=pants_desc,
                    shirt_ratio=shirt["blue_ratio"],
                    pants_dark_ratio=pants["dark_ratio"],
                    message=f"SAI QUAN: Quan phai toi mau (hien tai: {pants_desc})",
                    debug_colors=debug
                )

        # ----- CAC NGAY KHAC: SKIP -----
        else:
            day_names = {0: "Thu 2 (Trang phuc truyen thong cua dan toc)",
                         5: "Thu 7 (Nghi)", 6: "CN (Nghi)"}
            msg = day_names.get(weekday, "Khong yeu cau")
            return ColorCheckResult(
                status="SKIP", is_shirt_ok=True, is_pants_ok=True,
                shirt_color="N/A", pants_color="N/A",
                shirt_ratio=0.0, pants_dark_ratio=0.0,
                message=msg, debug_colors=debug
            )

    # ----------------------------------------------------------------
    # HO TRO CAT VUNG
    # ----------------------------------------------------------------
    # BUOI TOI: AO TU DO, CHI KIEM TRA QUAN DAI
    # ----------------------------------------------------------------
    @staticmethod
    def _skin_ratio(region: np.ndarray) -> float:
        """Ti le pixel mau da (YCrCb) trong vung."""
        if region is None or region.size == 0:
            return 0.0
        ycc = cv2.cvtColor(region, cv2.COLOR_BGR2YCrCb)
        mask = cv2.inRange(ycc, np.array([40, 135, 80]), np.array([255, 175, 128]))
        return float(np.count_nonzero(mask)) / max(1, mask.size)

    def check_long_pants(self, frame: np.ndarray,
                         body_box: Optional[Tuple] = None) -> ColorCheckResult:
        """Buoi toi: ao tu do, quan phai DAI (che kin cang chan).
        Can than: chi bao SAI khi pose thay ro ca dau goi va co chan, cang chan lo da
        nhieu HON han vung dui (quan dui: dui co vai, cang chan de tran). Khong nhin thay
        chan / khong chac chan -> OK (khong phat oan)."""
        body_region = self._crop_body(frame, body_box)
        zones = None
        if self.pose_estimator is not None and self.pose_estimator.available:
            try:
                zones = self.pose_estimator.get_body_zones(frame, body_box)
            except Exception:
                zones = None

        def _res(status, ok, pants_color, msg, dbg):
            return ColorCheckResult(
                status=status, is_shirt_ok=True, is_pants_ok=ok,
                shirt_color="Tu do", pants_color=pants_color,
                shirt_ratio=1.0, pants_dark_ratio=0.0, message=msg,
                debug_colors={**dbg, "_pose_zones": zones, "_used_pose": zones is not None})

        hip = zones.get("hip_y_ratio") if zones else None
        knee = zones.get("knee_y_ratio") if zones else None
        ankle = zones.get("ankle_y_ratio") if zones else None
        if hip is None or knee is None or ankle is None or ankle - knee < 0.08:
            return _res("OK", True, "khong_xac_dinh",
                        "OK: Buoi toi - ao tu do (Quan: khong thay ro chan)", {})

        # Chi lay dai hep quanh 2 chan (theo toa do x cua goi/co chan) de nen 2 ben khong lam loang ti le da
        bh, bw = body_region.shape[:2]
        x0, x1 = int(bw * 0.25), int(bw * 0.75)
        kps = zones.get("keypoints_raw")
        if kps is not None:
            xs = [float(kps[i, 0]) for i in (11, 12, 13, 14, 15, 16) if float(kps[i, 2]) >= 0.25]
            if xs:
                pad = max(6, int(bw * 0.05))
                x0, x1 = max(0, int(min(xs)) - pad), min(bw, int(max(xs)) + pad)
        legs = body_region[:, x0:max(x0 + 2, x1)]
        shin = self._get_zone(legs, knee + 0.03, min(1.0, ankle - 0.01), x_crop_margin=0.0)
        thigh = self._get_zone(legs, hip + 0.03, max(hip + 0.06, knee - 0.03), x_crop_margin=0.0)
        shin_skin, thigh_skin = self._skin_ratio(shin), self._skin_ratio(thigh)
        dbg = {"shin_skin_ratio": round(shin_skin, 3), "thigh_skin_ratio": round(thigh_skin, 3)}
        if shin_skin >= 0.40 and shin_skin - thigh_skin >= 0.25:
            return ColorCheckResult(
                status="FAIL", is_shirt_ok=True, is_pants_ok=False,
                shirt_color="Tu do", pants_color="quan_ngan",
                shirt_ratio=1.0, pants_dark_ratio=0.0,
                message=f"SAI QUAN: Buoi toi phai mac quan dai (cang chan lo {shin_skin*100:.0f}% da)",
                debug_colors={**dbg, "_pose_zones": zones, "_used_pose": True})
        return _res("OK", True, "quan_dai",
                    f"OK: Buoi toi - ao tu do, quan dai", dbg)

    # ----------------------------------------------------------------
    @staticmethod
    def _crop_body(frame: np.ndarray,
                   body_box: Optional[Tuple]) -> np.ndarray:
        if body_box is None:
            return frame
        x, y, w, h = body_box
        x = max(0, x); y = max(0, y)
        return frame[y:y+h, x:x+w]

    @staticmethod
    def _get_zone(region: np.ndarray,
                  y_start_ratio: float,
                  y_end_ratio: float,
                  x_crop_margin: float = 0.18) -> np.ndarray:
        if region is None or region.size == 0:
            return region
        h, w = region.shape[:2]
        y0 = int(h * y_start_ratio)
        y1 = int(h * y_end_ratio)
        # Cat bo 18% vien 2 ben trai/phai de lay vung loi than nguoi (Torso Core),
        # loai bo hoan toan tay ao, quai ba lo va phong nen nhieu 2 ben
        x0 = int(w * x_crop_margin)
        x1 = max(x0 + 1, int(w * (1.0 - x_crop_margin)))
        cropped = region[y0:y1, x0:x1]
        return cropped if cropped.size > 0 else region[y0:y1, :]

    # ----------------------------------------------------------------
    # VE KET QUA LEN FRAME CAMERA (De tich hop vao main.py)
    # ----------------------------------------------------------------
    def draw_result(self, frame: np.ndarray,
                    result: ColorCheckResult,
                    body_box: Optional[Tuple] = None,
                    position: Tuple = (10, 90)) -> np.ndarray:
        """
        Ve ket qua phan tich mau len frame.
        Goi sau khi da ve ket qua TFLite (uniform_checker.draw_result).
        """
        COLOR_MAP = {
            "OK"     : (0, 200, 50),
            "FAIL"   : (0, 50, 220),
            "SKIP"   : (180, 120, 0),
            "UNCLEAR": (0, 165, 255),
        }
        color = COLOR_MAP.get(result.status, (200, 200, 200))
        x, y  = position

        # Ve duong phan vung ao/quan de debug (neu co body_box)
        if body_box is not None:
            bx, by, bw, bh = body_box

            # Lay zones thuc su duoc dung (pose hoac fallback)
            pose_zones = result.debug_colors.get("_pose_zones") if hasattr(result, "debug_colors") else None
            used_pose  = result.debug_colors.get("_used_pose", False) if hasattr(result, "debug_colors") else False

            if used_pose and pose_zones is not None:
                s_top, s_bot = pose_zones["shirt_zone"]
                p_top, p_bot = pose_zones["pants_zone"]
                shirt_lbl = "Ao[P]"
                pants_lbl = "Quan[P]" if pose_zones.get("is_pants_visible") else "Quan[est]"
                s_col = (0, 230, 80)    # xanh la tuoi (pose)
                p_col = (0, 140, 255)   # cam (pose)
            else:
                s_top, s_bot = self.SHIRT_ZONE
                p_top, p_bot = self.PANTS_ZONE
                shirt_lbl = "Ao"
                pants_lbl = "Quan"
                s_col = (0, 200, 100)   # xanh la nhat (fallback)
                p_col = (200, 100, 0)   # xanh duong nhat (fallback)

            shirt_y0 = by + int(bh * s_top)
            shirt_y1 = by + int(bh * s_bot)
            cv2.rectangle(frame, (bx, shirt_y0), (bx + bw, shirt_y1), s_col, 1)
            cv2.putText(frame, shirt_lbl, (bx + 5, shirt_y0 + 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.40, s_col, 1)

            pants_y0 = by + int(bh * p_top)
            pants_y1 = by + int(bh * p_bot)
            cv2.rectangle(frame, (bx, pants_y0), (bx + bw, pants_y1), p_col, 1)
            cv2.putText(frame, pants_lbl, (bx + 5, pants_y0 + 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.40, p_col, 1)

        # Nen mo cho text
        overlay = frame.copy()
        cv2.rectangle(overlay, (x, y - 5), (x + 440, y + 80),
                      (20, 20, 20), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        # Dong chu ket qua chinh
        cv2.putText(frame, f"[Mau sac] {result.message}",
                    (x, y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.58, color, 2)

        # Dong chi tiet ao
        shirt_pct = result.shirt_ratio * 100
        shirt_icon = "V" if result.is_shirt_ok else "X"
        cv2.putText(frame,
                    f"  Ao: {result.shirt_color} ({shirt_pct:.0f}%) [{shirt_icon}]",
                    (x, y + 44), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                    (0, 220, 60) if result.is_shirt_ok else (0, 80, 220), 1)

        # Dong chi tiet quan
        if result.pants_color in ("khong_xac_dinh", "chua_ro_ngoai_khung"):
            cv2.putText(frame,
                        "  Quan: Khong xac dinh (ngoai khung) [?]",
                        (x, y + 66), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                        (0, 215, 255), 1)
        else:
            pants_pct = result.pants_dark_ratio * 100
            pants_icon = "V" if result.is_pants_ok else "X"
            cv2.putText(frame,
                        f"  Quan: {result.pants_color} (toi: {pants_pct:.0f}%) [{pants_icon}]",
                        (x, y + 66), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                        (0, 220, 60) if result.is_pants_ok else (0, 80, 220), 1)

        return frame


# ==============================================================
# TEST TRUC TIEP - CHAY: python uniform_color_analyzer.py
# ==============================================================
def run_live_debug():
    """Test phan tich mau sac realtime voi thanh debug HSV."""
    import sys

    analyzer = UniformColorAnalyzer()
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[ERROR] Khong mo duoc camera!")
        return

    # Cho phep chon ngay de test
    print("\nChon ngay de test (mac dinh = hom nay):")
    print("  0=Thu2  1=Thu3  2=Thu4  3=Thu5  4=Thu6  5=Thu7  6=CN")
    inp = input("Nhap so (Enter de dung ngay hom nay): ").strip()
    if inp.isdigit():
        forced_weekday = int(inp)
    else:
        forced_weekday = None

    day_names = ["Thu 2", "Thu 3", "Thu 4", "Thu 5", "Thu 6", "Thu 7", "CN"]
    wday = forced_weekday if forced_weekday is not None else datetime.now().weekday()
    print(f"[INFO] Dang test ngay: {day_names[wday]} | Nhan Q de thoat\n")

    show_debug = False  # Nhan D de bat/tat debug mask

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.flip(frame, 1)

        result = analyzer.check(frame, weekday=forced_weekday)
        frame  = analyzer.draw_result(frame, result)

        # Debug mask (bat/tat bang phim D)
        if show_debug:
            h_frame, w_frame = frame.shape[:2]
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            white_mask = cv2.inRange(hsv,
                np.array([0,   0,         WHITE_V_MIN]),
                np.array([179, WHITE_S_MAX, 255]))
            blue_mask = cv2.inRange(hsv,
                np.array([BLUE_H_MIN, BLUE_S_MIN, BLUE_V_MIN]),
                np.array([BLUE_H_MAX, 255, 255]))
            dark_mask = cv2.inRange(hsv,
                np.array([0, 0, 0]),
                np.array([179, 255, DARK_V_MAX]))

            # Hien thi mask nho goc phai
            thumb_w = 150
            for i, (mask, label, color) in enumerate([
                (white_mask, "Trang", (220, 220, 220)),
                (blue_mask,  "Xanh",  (220, 100, 0)),
                (dark_mask,  "Toi",   (60,  60,  60)),
            ]):
                mask_rgb = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
                resized  = cv2.resize(mask_rgb, (thumb_w, thumb_w))
                x_off    = w_frame - thumb_w - 10
                y_off    = 10 + i * (thumb_w + 5)
                frame[y_off:y_off+thumb_w, x_off:x_off+thumb_w] = resized
                cv2.putText(frame, label, (x_off, y_off - 3),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)

        # Huong dan phim
        cv2.putText(frame, "D=debug  Q=thoat",
                    (10, frame.shape[0] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 150), 1)

        # Thong tin debug raw
        d = result.debug_colors
        cv2.putText(frame,
                    f"HSV ao: {d['shirt_hsv_mean']} | "
                    f"W:{d['white_ratio']:.2f} B:{d['blue_ratio']:.2f} "
                    f"Dk:{d['dark_pants_ratio']:.2f}",
                    (10, frame.shape[0] - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (120, 120, 120), 1)

        cv2.imshow("Kiem tra mau sac trang phuc - Debug", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("d"):
            show_debug = not show_debug
            print(f"[DEBUG] Hien thi mask: {'BAT' if show_debug else 'TAT'}")

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    import sys
    if "--image" in sys.argv:
        idx = sys.argv.index("--image")
        img_path = sys.argv[idx + 1]
        frame = cv2.imread(img_path)
        if frame is None:
            print(f"[ERROR] Khong doc duoc anh: {img_path}")
            sys.exit(1)

        inp = input("Nhap so thu (0=T2, 1=T3, 2=T4, 3=T5, 4=T6): ").strip()
        wday = int(inp) if inp.isdigit() else None

        analyzer = UniformColorAnalyzer()
        result = analyzer.check(frame, weekday=wday)

        print("\n===== KET QUA PHAN TICH MAU SAC =====")
        print(f"  Trang thai     : {result.status}")
        print(f"  Ao             : {result.shirt_color} ({result.shirt_ratio*100:.1f}%)")
        print(f"  Quan           : {result.pants_color} (toi: {result.pants_dark_ratio*100:.1f}%)")
        print(f"  Ao dung quy dinh: {'Co' if result.is_shirt_ok else 'Khong'}")
        print(f"  Quan toi mau   : {'Co' if result.is_pants_ok else 'Khong'}")
        print(f"  Thong bao      : {result.message}")
        print(f"  Debug          : {result.debug_colors}")

        frame = analyzer.draw_result(frame, result)
        cv2.imshow("Ket qua phan tich mau", frame)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    else:
        run_live_debug()
