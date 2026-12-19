# -*- coding: utf-8 -*-
"""
=============================================================
  BUOC 3: MODULE NHAN DIEN TRANG PHUC REALTIME
  uniform_checker.py

  Chức năng:
  - Nhận diện trang phục học sinh qua camera realtime
  - Tự động biết hôm nay là thứ mấy → quy định trang phục gì
  - Thứ 7, Chủ nhật: Không yêu cầu trang phục
  - Trả về: Đúng / Sai / Không rõ (UNCLEAR) / Không yêu cầu

  UNCLEAR: Trang phục không xác định được → camera chụp → upload cloud

  Dùng:
    Import vào main.py  : from uniform_checker import UniformChecker
    Chạy test camera    : python uniform_checker.py --test
    Chạy test ảnh file  : python uniform_checker.py --image path/to/img.jpg
=============================================================
"""
import time
import json
import numpy as np
import cv2
from datetime import datetime
from pathlib import Path
from enum import Enum

# ==================== CẤU HÌNH ====================
BASE_DIR      = Path(__file__).parent
_CANDIDATE_DIRS = [
    BASE_DIR / "data",
    BASE_DIR.parent / "backend" / "data",
    BASE_DIR.parent / "data",
]
# Ưu tiên model 54 dân tộc (uniform_model_54.tflite) nếu đã huấn luyện, fallback về v2 (2 nhãn)
MODEL_PATH_54  = next((d / "uniform_model_54.tflite" for d in _CANDIDATE_DIRS if (d / "uniform_model_54.tflite").exists()), None)
LABELS_PATH_54 = next((d / "uniform_labels_54.json" for d in _CANDIDATE_DIRS if (d / "uniform_labels_54.json").exists()), None)
if MODEL_PATH_54 and LABELS_PATH_54:
    MODEL_PATH  = MODEL_PATH_54
    LABELS_PATH = LABELS_PATH_54
else:
    MODEL_PATH  = next((d / "uniform_model_v2.tflite" for d in _CANDIDATE_DIRS if (d / "uniform_model_v2.tflite").exists()), BASE_DIR / "data" / "uniform_model_v2.tflite")
    LABELS_PATH = next((d / "uniform_labels_v2.json" for d in _CANDIDATE_DIRS if (d / "uniform_labels_v2.json").exists()), BASE_DIR / "data" / "uniform_labels_v2.json")
IMAGE_SIZE    = (224, 224)
CONFIDENCE_THRESHOLD = 0.55  # Độ tự tin tối thiểu, thấp hơn = "Không rõ"

# Model v3 (ONNX, chạy bằng OpenCV DNN — không cần TensorFlow/TFLite). Ưu tiên hơn v2.
# Huấn luyện: uniform/uniform_v3_build.py -> uniform/uniform_v3_train.py
ONNX_PATH_V3   = next((d / "uniform_model_v3.onnx" for d in _CANDIDATE_DIRS if (d / "uniform_model_v3.onnx").exists()), None)
LABELS_PATH_V3 = next((d / "uniform_labels_v3.json" for d in _CANDIDATE_DIRS if (d / "uniform_labels_v3.json").exists()), None)

try:
    from uniform.ethnic_54 import (
        ETHNIC_SLUG_SET, is_ethnic_label, format_ethnic_name,
        normalize_ethnic_slug, EthnicVisionVerifier,
    )
except ImportError:
    from ethnic_54 import (
        ETHNIC_SLUG_SET, is_ethnic_label, format_ethnic_name,
        normalize_ethnic_slug, EthnicVisionVerifier,
    )


# ==================== QUY ĐỊNH TRANG PHỤC THEO NGÀY ====================
class UniformRule(Enum):
    TRANG_PHUC_DAN_TOC = "trang_phuc_dan_toc"  # Thứ 2: Trang phục truyền thống của dân tộc
    AO_TRANG           = "ao_trang"             # Thứ 3, Thứ 5: Áo trắng đồng phục, quần dài màu đen
    AO_CO_DO           = "ao_co_do"             # Thứ 4: Áo cờ đỏ sao vàng, quần dài tối màu
    AO_DOAN            = "ao_doan"              # Thứ 6: Áo Thanh niên Việt Nam, quần dài tối màu
    TU_DO_CO_CO        = "tu_do_co_co"          # Tự do có cổ
    TOI_QUAN_DAI       = "toi_quan_dai"         # Buổi tối: áo tự do, quần dài
    NGHI              = "nghi"                 # Thứ 7, Chủ nhật


# weekday(): 0=Thứ 2, 1=Thứ 3, 2=Thứ 4, 3=Thứ 5, 4=Thứ 6, 5=Thứ 7, 6=CN
WEEKDAY_RULES = {
    0: UniformRule.TRANG_PHUC_DAN_TOC,  # Thứ Hai: Trang phục truyền thống của dân tộc
    1: UniformRule.AO_TRANG,            # Thứ Ba: Áo trắng đồng phục, quần dài màu đen
    2: UniformRule.AO_CO_DO,            # Thứ Tư: Áo cờ đỏ sao vàng, quần dài tối màu
    3: UniformRule.AO_TRANG,            # Thứ Năm: Áo trắng đồng phục, quần dài màu đen
    4: UniformRule.AO_DOAN,             # Thứ Sáu: Áo Thanh niên Việt Nam, quần dài tối màu
    5: UniformRule.NGHI,                # Thứ Bảy: Nghỉ
    6: UniformRule.NGHI,                # Chủ Nhật: Nghỉ
}

# Buổi chiều: chỉ Thứ 2 khác buổi sáng (sáng áo dân tộc, chiều áo cờ đỏ sao vàng)
WEEKDAY_RULES_AFTERNOON = {**WEEKDAY_RULES, 0: UniformRule.AO_CO_DO}
try:
    from config import UNIFORM_AFTERNOON_START_HOUR as AFTERNOON_START_HOUR
except Exception:
    AFTERNOON_START_HOUR = 12   # Tu 12:00 tro di tinh la buoi chieu
try:
    from config import UNIFORM_EVENING_START_HOUR as EVENING_START_HOUR
except Exception:
    EVENING_START_HOUR = 18     # Tu 18:00 tro di: buoi toi -> ao tu do, quan dai

# Thu dung cho Color Analyzer theo tung quy dinh (tach khoi thu thuc te)
_COLOR_WEEKDAY = {"ao_trang": 1, "ao_co_do": 2, "ao_doan": 4}

# Hiển thị tiếng Việt theo đúng quy định nhà trường
RULE_DISPLAY = {
    UniformRule.TRANG_PHUC_DAN_TOC : "Trang phục truyền thống của dân tộc (hoặc áo khoác trường)",
    UniformRule.AO_TRANG           : "Áo trắng đồng phục, quần dài màu đen (hoặc áo khoác trường)",
    UniformRule.AO_CO_DO           : "Áo cờ đỏ sao vàng, quần dài tối màu (hoặc áo khoác trường)",
    UniformRule.AO_DOAN            : "Áo Thanh niên Việt Nam, quần dài tối màu (hoặc áo khoác trường)",
    UniformRule.TU_DO_CO_CO        : "Tự do (áo có cổ)",
    UniformRule.TOI_QUAN_DAI       : "Buổi tối: áo tự do, quần dài",
    UniformRule.NGHI               : "Ngày nghỉ",
}
# Màu hiển thị trên camera (BGR)
COLOR_OK      = (0, 200, 50)    # Xanh lá
COLOR_FAIL    = (0, 50, 220)    # Đỏ
COLOR_SKIP    = (180, 120, 0)   # Xanh dương (ngày tự do)
COLOR_UNCLEAR = (0, 165, 255)   # Cam (không chắc chắn)


class UniformChecker:
    """Module nhận diện trang phục tích hợp vào hệ thống điểm danh."""

    def __init__(self, use_person_detector: bool = True):
        self.interpreter     = None
        self.labels          = []
        self.input_details   = None
        self.output_details  = None
        self.onnx_net        = None   # model v3 (OpenCV DNN)
        self._onnx_meta      = {}
        self._load_model()

        # ── Pose Estimator (YOLOv8-Pose) — khoi tao truoc color_analyzer ──
        self.pose_estimator = None
        try:
            import sys
            if str(BASE_DIR) not in sys.path:
                sys.path.insert(0, str(BASE_DIR))
            from pose_estimator import PoseEstimator
            self.pose_estimator = PoseEstimator()
            if self.pose_estimator.available:
                print("[OK] YOLOv8-Pose Estimator da san sang — dung zone chinh xac.")
            else:
                print("[WARN] PoseEstimator khong kha dung — dung fixed-ratio fallback.")
        except Exception as _pe_exc:
            print(f"[WARN] Khong khoi tao duoc PoseEstimator ({_pe_exc}) — dung fallback.")

        # [fix] Khoi tao UniformColorAnalyzer 1 LAN duy nhat thay vi moi
        # lan goi predict() — truoc day tao moi instance moi 15 frame,
        # lang phi tai nguyen khong can thiet.
        try:
            from uniform_color_analyzer import UniformColorAnalyzer
        except ImportError:
            from uniform.uniform_color_analyzer import UniformColorAnalyzer
        self.color_analyzer = UniformColorAnalyzer(pose_estimator=self.pose_estimator)

        # ── HOG Person Detector ──
        self.person_detector = None
        if use_person_detector:
            try:
                from person_detector import PersonDetector
                self.person_detector = PersonDetector(use_face_fallback=True, verbose=False)
                print("[OK] HOG Person Detector đã sẵn sàng.")
            except ImportError:
                print("[WARN] Không tìm thấy person_detector.py — bỏ qua HOG detection.")
            except Exception as e:
                print(f"[WARN] PersonDetector lỗi: {e}")

        # ── Hybrid AI nhận diện 54 dân tộc Việt Nam (Gemini Vision chạy ngầm + tự tích lũy dataset) ──
        try:
            from config import ETHNIC_54_VISION_ENABLE, ETHNIC_54_AUTO_COLLECT, ETHNIC_54_CACHE_TTL_S
        except Exception:
            ETHNIC_54_VISION_ENABLE, ETHNIC_54_AUTO_COLLECT, ETHNIC_54_CACHE_TTL_S = True, True, 600
        self.ethnic_verifier = EthnicVisionVerifier(
            enabled=ETHNIC_54_VISION_ENABLE,
            auto_collect=ETHNIC_54_AUTO_COLLECT,
            cache_ttl_s=ETHNIC_54_CACHE_TTL_S,
        )
        self.is_54_class_model = any(normalize_ethnic_slug(lb) in ETHNIC_SLUG_SET for lb in self.labels)
        if self.is_54_class_model:
            print(f"[OK] Đã kích hoạt model OFFLINE 54 dân tộc ({len(self.labels)} nhãn).")
        elif self.ethnic_verifier.available:
            print("[OK] Đã kích hoạt AI Hybrid 54 dân tộc (TFLite realtime + Gemini Vision nền).")

    def _load_model(self):
        """Nạp model: ưu tiên v3 ONNX (OpenCV DNN), không có thì TFLite."""
        if ONNX_PATH_V3 and LABELS_PATH_V3 and not (MODEL_PATH_54 and LABELS_PATH_54):
            try:
                with open(LABELS_PATH_V3, encoding="utf-8") as f:
                    meta = json.load(f)
                self.onnx_net = cv2.dnn.readNetFromONNX(str(ONNX_PATH_V3))
                self._onnx_meta = {
                    "img": int(meta.get("img", 160)),
                    "mean": np.array(meta["mean"], np.float32) * 255.0,
                    "std": np.array(meta["std"], np.float32) * 255.0,
                }
                self.labels = list(meta["labels"])
                print(f"[OK] Đã nạp model trang phục v3 ONNX ({len(self.labels)} nhãn: {', '.join(self.labels)})")
                return
            except Exception as e:
                self.onnx_net = None
                print(f"[WARN] Không nạp được model v3 ONNX ({e}) -> thử TFLite.")

        if not MODEL_PATH.exists():
            print(f"[WARN] Chưa có model: {MODEL_PATH}")
            print("       Hãy chạy: python uniform_trainer.py")
            return

        if not LABELS_PATH.exists():
            print(f"[WARN] Chưa có file nhãn: {LABELS_PATH}")
            return

        try:
            try:
                import tflite_runtime.interpreter as tflite
                Interpreter = tflite.Interpreter
            except ImportError:
                try:
                    from ai_edge_litert.interpreter import Interpreter
                except ImportError:
                    import tensorflow as tf
                    Interpreter = tf.lite.Interpreter

            self.interpreter = Interpreter(model_path=str(MODEL_PATH))
            self.interpreter.allocate_tensors()
            self.input_details  = self.interpreter.get_input_details()
            self.output_details = self.interpreter.get_output_details()

            with open(LABELS_PATH, encoding="utf-8") as f:
                self.labels = json.load(f)

            print(f"[OK] Đã nạp model nhận diện trang phục ({len(self.labels)} nhãn)")
        except Exception:
            self.interpreter = None
            print("[OK] Nhận diện trang phục hoạt động qua UniformColorAnalyzer chuyên sâu.")

    def is_model_ready(self) -> bool:
        return self.onnx_net is not None or self.interpreter is not None

    def _infer(self, region_bgr: np.ndarray) -> np.ndarray:
        """Trả về xác suất từng nhãn (theo self.labels) cho vùng thân người (ảnh BGR)."""
        if self.onnx_net is not None:
            m = self._onnx_meta
            x = cv2.resize(region_bgr, (m["img"], m["img"]))[:, :, ::-1].astype(np.float32)  # BGR -> RGB
            x = ((x - m["mean"]) / m["std"]).transpose(2, 0, 1)[None]
            self.onnx_net.setInput(np.ascontiguousarray(x, dtype=np.float32))
            z = self.onnx_net.forward()[0].astype(np.float64)
            p = np.exp(z - z.max())
            return p / p.sum()
        img = cv2.resize(region_bgr, IMAGE_SIZE).astype(np.float32) / 255.0
        self.interpreter.set_tensor(self.input_details[0]["index"], np.expand_dims(img, axis=0))
        self.interpreter.invoke()
        return self.interpreter.get_tensor(self.output_details[0]["index"])[0]

    # ------------------------------------------------------------------
    # PHÁT HIỆN NGƯỜI — HOG BODY BOX
    # ------------------------------------------------------------------
    def get_body_boxes(self, frame: np.ndarray) -> list[dict]:
        """
        Phát hiện tất cả người trong frame dùng HOG detector.

        Returns:
            List[dict] — mỗi phần tử là:
            {
                "body_box"  : (x, y, w, h),
                "shirt_box" : (x, y, w, h),
                "pants_box" : (x, y, w, h),
                "source"    : "hog" | "face" | "full_frame"
            }
        """
        if self.person_detector is not None:
            return self.person_detector.detect(frame)
        # Fallback: dùng toàn bộ frame
        h, w = frame.shape[:2]
        return [{
            "body_box"  : (0, 0, w, h),
            "shirt_box" : (0, int(h * 0.12), w, int(h * 0.40)),
            "pants_box" : (0, int(h * 0.52), w, int(h * 0.38)),
            "source"    : "full_frame",
        }]

    # ------------------------------------------------------------------
    # LOGIC QUY ĐỊNH THEO NGÀY
    # ------------------------------------------------------------------
    @staticmethod
    def get_today_rule(weekday: int = None, hour: int = None) -> UniformRule:
        """Trả về quy định trang phục hôm nay."""
        if weekday is None:
            weekday = datetime.now().weekday()
        if hour is None:
            hour = datetime.now().hour
        rules = WEEKDAY_RULES_AFTERNOON if hour >= AFTERNOON_START_HOUR else WEEKDAY_RULES
        rule = rules.get(weekday, UniformRule.NGHI)
        # Buoi toi (Thu 2..Thu 6): ao tu do, chi yeu cau quan dai
        if hour >= EVENING_START_HOUR and rule != UniformRule.NGHI:
            return UniformRule.TOI_QUAN_DAI
        return rule

    @staticmethod
    def get_today_rule_display(weekday: int = None, hour: int = None) -> str:
        rule = UniformChecker.get_today_rule(weekday, hour)
        return RULE_DISPLAY[rule]

    # ------------------------------------------------------------------
    # NHẬN DIỆN TRANG PHỤC
    # ------------------------------------------------------------------
    def predict(self, frame: np.ndarray, body_box: tuple = None,
                weekday_override: int = None, hour_override: int = None,
                face_box: tuple = None, track_key: str = None,
                sync_vision: bool = False) -> dict:
        """
        Nhan dien trang phuc trong anh.

        Luong xu ly:
        - Thu 2..Thu 6: Ao khoac dong phuc truong mac ngoai -> OK (Color Analyzer)
        - Thu 2 chieu (tu AFTERNOON_START_HOUR): ao co do sao vang (nhu Thu 4)
        - Thu 2 sang: TFLite AI → [trang_phuc_dan_toc | other]
            + other → UNCLEAR → camera chup + upload cloud
        - Thu 3, 5: Color Analyzer (ao trang + quan toi)
        - Thu 4: Color Analyzer (ao co do sao vang + quan toi)
        - Thu 6: Color Analyzer (ao xanh + quan toi)
        - Thu 7, CN: SKIP (nghi)

        Args:
            frame           : Frame BGR tu camera
            body_box        : (x,y,w,h) override. None = tu dong dung HOG
            weekday_override: Override thu trong tuan (dung khi test)
        """
        today_rule = self.get_today_rule(weekday_override, hour_override)
        rule_text  = RULE_DISPLAY[today_rule]
        weekday    = weekday_override if weekday_override is not None else datetime.now().weekday()

        # ---- NGAY NGHI -> SKIP ----
        if today_rule == UniformRule.NGHI:
            return self._result("nghi", 1.0, True, rule_text, "SKIP",
                                "Cuoi tuan - Khong yeu cau trang phuc")

        # ---- XAC DINH BODY BOX (HOG hoac override) ----
        if body_box is None:
            # Dung HOG person detector tu dong
            detections = [d for d in self.get_body_boxes(frame)
                          if d.get("source") != "full_frame"]
            # Lay detection dau tien (lon nhat / chinh xac nhat)
            detected   = detections[0] if detections else None
            body_box   = detected["body_box"] if detected else None

        # ---- [fix] KHONG CO NGUOI THAT -> KHONG CHAM (tranh cham tuong/nen thanh "sai ao") ----
        if body_box is None:
            return self._result("khong_co_nguoi", 0.0, True, rule_text, "SKIP",
                                "Khong phat hien nguoi - bo qua kiem tra trang phuc")

        # ---- [fix] NGUOI BI CAT O MEP KHUNG HINH HOAC KHUNG TOI DEN / QUA NHO -> KHONG CHAM ----
        # Chi thay 1 phan nguoi: vung "ao" roi vao tay, ghe xanh, do vat ben canh -> bao sai oan
        # (da gap: mat sat mep trai x=0..8 -> "phat hien co do / xanh duong").
        fh_, fw_ = frame.shape[:2]
        edge_m = 6
        bx_, by_, bw_, bh_ = body_box
        bx_c, by_c = max(0, int(bx_)), max(0, int(by_))
        bw_c, bh_c = min(fw_ - bx_c, int(bw_)), min(fh_ - by_c, int(bh_))
        if bw_c < 48 or bh_c < 64:
            return self._result("khung_qua_nho", 0.0, True, rule_text, "SKIP",
                                "Vung nguoi qua nho - bo qua kiem tra trang phuc")
        body_patch = frame[by_c:by_c + bh_c, bx_c:bx_c + bw_c]
        if body_patch.size == 0 or float(np.mean(body_patch)) < 20.0 or float(np.std(body_patch)) < 10.0:
            return self._result("khung_toi_rong", 0.0, True, rule_text, "SKIP",
                                "Khung hinh toi/dong nhat khong ro nguoi - bo qua kiem tra trang phuc")

        cut_body = bx_ <= edge_m or bx_ + bw_ >= fw_ - edge_m
        cut_face = False
        face_dominates_box = False
        if face_box is not None:
            try:
                ft_, fr_, fb_, fl_ = face_box
                cut_face = (fl_ <= edge_m or ft_ <= edge_m or fr_ >= fw_ - edge_m or fb_ >= fh_ - edge_m)
                # [fix K2] Khuon mat qua sat camera (mat chiem >62% chieu cao body_box hoac cam sat day khung)
                face_h = max(0, fb_ - ft_)
                below_chin_px = (by_c + bh_c) - int(fb_ + 0.20 * face_h)
                if below_chin_px < 42 or (bh_c > 0 and face_h / float(bh_c) > 0.62):
                    face_dominates_box = True
            except Exception:
                cut_face = False
        if cut_body or cut_face:
            return self._result("mep_khung", 0.0, True, rule_text, "SKIP",
                                "Nguoi o mep khung hinh (chi thay 1 phan) - bo qua kiem tra trang phuc")
        if face_dominates_box:
            return self._result("qua_gan_camera", 0.0, True, rule_text, "SKIP",
                                "Mat qua gan camera (khong thay du than ao) - bo qua kiem tra trang phuc")

        # ---- BUOI TOI: AO TU DO, CHI KIEM TRA QUAN DAI ----
        if today_rule == UniformRule.TOI_QUAN_DAI:
            r = self.color_analyzer.check_long_pants(frame, body_box)
            return {
                "label"        : r.pants_color,
                "confidence"   : 1.0,
                "is_correct"   : r.status == "OK",
                "rule"         : rule_text,
                "status"       : r.status,
                "message"      : r.message,
                "color_result" : r,
                "body_box"     : body_box,
            }

        # ---- THU 3, 5, 6: DUNG COLOR ANALYZER ----
        if today_rule in (UniformRule.AO_TRANG, UniformRule.AO_CO_DO, UniformRule.AO_DOAN):
            # Dung "thu" tuong ung voi quy dinh (vd chieu Thu 2 = ao co do -> kiem nhu Thu 4)
            color_result = self.color_analyzer.check(frame, body_box, _COLOR_WEEKDAY[today_rule.value], face_box=face_box)

            is_correct = color_result.status == "OK"
            status     = color_result.status
            msg        = color_result.message

            # [fix 2026-12-16] YOLO-Pose dang chay nhung KHONG thay nguoi (vai/hong) trong body_box
            # -> khung dang nam tren nen (cong trang, bien "CAM" do, than cay) vi HS da di khoi /
            # track cu / HOG bat nham. Cham mau nen se ra "sai ao" oan (log 16/12: 15/21 lan FAIL
            # deu pose=False, trong khi HS mac ao khoac truong cham lai deu OK) -> bo qua, khong ghi loi.
            _dbg = color_result.debug_colors or {}
            if (status in ("FAIL", "UNCLEAR")
                    and self.pose_estimator is not None
                    and getattr(self.pose_estimator, "available", False)
                    and not _dbg.get("_used_pose", False)):
                return self._result("khong_thay_nguoi", 0.0, True, rule_text, "SKIP",
                                    "Khong thay ro nguoi trong khung (pose) - bo qua kiem tra trang phuc")

            if status == "FAIL":
                _d = color_result.debug_colors or {}
                print(f"  [UNIFORM DEBUG] {msg[:50]} | box={body_box} face={_d.get('_face_box')} "
                      f"zone={_d.get('_shirt_zone')} pose={_d.get('_used_pose')} "
                      f"w={_d.get('white_ratio')} r={_d.get('red_ratio')} c={_d.get('conflict_ratio')} "
                      f"dk={_d.get('dark_pants_ratio')}")

            return {
                "label"        : color_result.shirt_color,
                "confidence"   : color_result.shirt_ratio,
                "is_correct"   : is_correct,
                "rule"         : rule_text,
                "status"       : status,
                "message"      : msg,
                "color_result" : color_result,   # Du lieu goc de draw_result dung
                "body_box"     : body_box,
            }

        # ---- THU 2: AO KHOAC TRUONG -> OK, neu khong thi DUNG TFLITE AI (trang phuc dan toc) ----
        jacket_res = self.color_analyzer.check(frame, body_box, weekday, face_box=face_box)
        if jacket_res.status == "OK":
            return {
                "label"        : jacket_res.shirt_color,
                "confidence"   : jacket_res.shirt_ratio,
                "is_correct"   : True,
                "rule"         : rule_text,
                "status"       : "OK",
                "message"      : jacket_res.message,
                "color_result" : jacket_res,
                "body_box"     : body_box,
            }
        # [fix K1/K2] Thu 2 cung phai xac nhan co khung xuong nguoi (khi YOLO-Pose san sang)
        # de tranh chup UNCLEAR tren khung trong sau khi HS da di qua cong.
        _j_dbg = jacket_res.debug_colors or {}
        if (jacket_res.status == "SKIP"
                or (self.pose_estimator is not None
                    and getattr(self.pose_estimator, "available", False)
                    and not _j_dbg.get("_used_pose", False))):
            return self._result("khong_thay_nguoi", 0.0, True, rule_text, "SKIP",
                                "Khong thay ro nguoi trong khung (pose) - bo qua kiem tra trang phuc")

        # Cat vung than nguoi cho AI
        if body_box is not None:
            x, y, w, h = body_box
            y_start = max(0, y + int(h * 0.12))
            y_end   = min(frame.shape[0], y + int(h * 0.80))
            region  = frame[y_start:y_end, x:x + w]
        else:
            h, w    = frame.shape[:2]
            y_start = h // 4
            y_end   = h * 3 // 4
            region  = frame[y_start:y_end, :]

        if region.size == 0:
            region = frame

        # Helper gọi AI Hybrid 54 dân tộc (không block camera khi chạy realtime)
        def _query_ethnic_54():
            if not getattr(self, "ethnic_verifier", None) or not self.ethnic_verifier.available:
                return None
            if sync_vision:
                return self.ethnic_verifier.classify_sync(region)
            v_key = track_key or (f"box_{body_box[0]//40}_{body_box[1]//40}" if body_box else "frame_0")
            return self.ethnic_verifier.submit_async(v_key, region)

        if not self.is_model_ready():
            v54 = _query_ethnic_54()
            if v54 and v54.get("is_ethnic") and v54.get("confidence", 0.0) >= 0.60:
                slug = v54["slug"]
                res = self._result(
                    slug, v54["confidence"], True, rule_text, "OK",
                    f"OK: Trang phuc {v54['name_ascii']} ({v54['confidence']*100:.0f}%)"
                )
                res["ethnic_name"] = v54["name_vi"]
                res["body_box"] = body_box
                return res
            return self._result("unknown", 0.0, False, rule_text, "NO_MODEL",
                                "Model chua duoc training")

        output = self._infer(region)

        predicted_idx   = int(np.argmax(output))
        confidence      = float(np.max(output))
        predicted_label = self.labels[predicted_idx] if predicted_idx < len(self.labels) else "unknown"

        # ── Nếu model TFLite hiện tại là 54 dân tộc và đã tự tin → trả kết quả offline ngay ──
        if self.is_54_class_model and confidence >= CONFIDENCE_THRESHOLD and is_ethnic_label(predicted_label):
            name_asc = format_ethnic_name(predicted_label, ascii_only=True)
            name_vi  = format_ethnic_name(predicted_label, ascii_only=False)
            res = self._result(
                predicted_label, confidence, True, rule_text, "OK",
                f"OK: Trang phuc {name_asc} ({confidence*100:.0f}%)"
            )
            res["ethnic_name"] = name_vi
            res["body_box"] = body_box
            return res

        # ── Kiểm tra AI Hybrid 54 dân tộc (khi dùng model v2 2-nhãn hoặc TFLite chưa chắc chắn) ──
        v54 = _query_ethnic_54()
        if v54 and v54.get("is_ethnic") and v54.get("confidence", 0.0) >= 0.60:
            slug = v54["slug"]
            res = self._result(
                slug, v54["confidence"], True, rule_text, "OK",
                f"OK: Trang phuc {v54['name_ascii']} ({v54['confidence']*100:.0f}%)"
            )
            res["ethnic_name"] = v54["name_vi"]
            res["body_box"] = body_box
            return res

        # ── Confidence thap → UNCLEAR ──
        if confidence < CONFIDENCE_THRESHOLD:
            return self._result(
                predicted_label, confidence, False, rule_text, "UNCLEAR",
                f"Khong ro trang phuc ({confidence*100:.0f}%) → Se chup anh kiem tra"
            )

        # ── Nhan "other" → UNCLEAR (trang phuc khong phai dan toc) ──
        if predicted_label == "other":
            return self._result(
                "other", confidence, False, rule_text, "UNCLEAR",
                f"Trang phuc khong xac dinh ({confidence*100:.0f}%) → Se chup anh kiem tra"
            )

        # ── Nhan "trang_phuc_dan_toc" (hoặc 1 trong 54 dân tộc) → OK ──
        is_correct = self._check_rule(predicted_label, today_rule)
        if is_correct:
            name_asc = format_ethnic_name(predicted_label, ascii_only=True)
            msg    = f"OK: {name_asc} ({confidence*100:.0f}%)"
            status = "OK"
        else:
            msg    = f"SAI: Can mac trang phuc dan toc ({confidence*100:.0f}%)"
            status = "FAIL"

        result = self._result(predicted_label, confidence, is_correct,
                              rule_text, status, msg)
        result["ethnic_name"] = format_ethnic_name(predicted_label, ascii_only=False) if is_correct else ""
        result["body_box"] = body_box
        return result

    def predict_track(self, frame: np.ndarray, track, weekday_override: int = None) -> dict:
        """
        Nhận diện trang phục cho 1 track (TrackState hoặc dict có body_box).
        Cập nhật trực tiếp `track.uniform_status = result["status"]`.
        """
        body_box = getattr(track, "body_box", None)
        if isinstance(track, dict):
            body_box = track.get("body_box", None)

        face_box = track.get("face_location") if isinstance(track, dict) else getattr(track, "face_location", None)
        sid = track.get("student_id") if isinstance(track, dict) else getattr(track, "student_id", None)
        tid = track.get("id") if isinstance(track, dict) else getattr(track, "id", None)
        t_key = f"stu_{sid}" if sid else (f"trk_{tid}" if tid is not None else None)
        result = self.predict(frame, body_box=body_box, weekday_override=weekday_override,
                              face_box=face_box, track_key=t_key)

        status = result.get("status", "UNCLEAR")
        msg    = result.get("message", "")
        label  = result.get("label", "")
        conf   = result.get("confidence", 0.0)

        if hasattr(track, "uniform_status"):
            track.uniform_status = status
            track.status_time = time.time()
            if hasattr(track, "uniform_message"):
                track.uniform_message = msg
            if hasattr(track, "uniform_label"):
                track.uniform_label = label
            if hasattr(track, "uniform_conf"):
                track.uniform_conf = conf
        elif isinstance(track, dict):
            track["uniform_status"] = status
            track["uniform_message"] = msg
            track["uniform_label"] = label
            track["uniform_conf"] = conf

        return result

    def predict_tracks(self, frame: np.ndarray, tracks,
                       frame_count: int = 0,
                       check_interval: int = 15,
                       weekday_override: int = None) -> dict:
        """
        Phân tích trang phục ĐA MỤC TIÊU cho danh sách các tracks.

        Giảm tải CPU:
        - Chỉ chạy kiểm tra khi frame_count % check_interval == 0 HOẶC
          khi track chưa được kiểm tra bao giờ (uniform_status is None).

        Args:
            frame           : Frame camera BGR
            tracks          : Dict {track_id: TrackState} hoặc List[TrackState]
            frame_count     : Số thứ tự frame hiện tại
            check_interval  : N frame chạy kiểm tra 1 lần
            weekday_override: Override ngày trong tuần

        Returns:
            Dict {track_id: uni_result}
        """
        import time
        results = {}
        if not tracks:
            return results

        track_list = tracks.values() if isinstance(tracks, dict) else tracks

        for trk in track_list:
            is_dict = isinstance(trk, dict)
            trk_id = trk.get("id") if is_dict else getattr(trk, "id", None)
            current_status = trk.get("uniform_status") if is_dict else getattr(trk, "uniform_status", None)

            # [fix] Nếu học sinh đến gần hơn (body_box tăng >40%), reset để check lại
            # Tránh trường hợp đã check UNCLEAR từ xa, rồi bỏ qua khi đến gần
            body_box = trk.get("body_box") if is_dict else getattr(trk, "body_box", None)
            if body_box is not None and current_status is not None:
                prev_area = trk.get("_last_uniform_body_area", 0) if is_dict else getattr(trk, "_last_uniform_body_area", 0)
                curr_area = body_box[2] * body_box[3]
                if prev_area > 0 and curr_area > prev_area * 1.4:
                    current_status = None  # Học sinh lại gần → buộc check lại trang phục

            # Optim: chạy kiểm tra nếu chưa check hoặc đến frame chu kỳ N
            should_check = (current_status is None) or (frame_count % check_interval == 0)

            if should_check:
                # Lưu diện tích body_box hiện tại để so sánh lần sau
                if body_box is not None:
                    if is_dict:
                        trk["_last_uniform_body_area"] = body_box[2] * body_box[3]
                    else:
                        trk._last_uniform_body_area = body_box[2] * body_box[3]
                res = self.predict_track(frame, trk, weekday_override=weekday_override)
                if trk_id is not None:
                    results[trk_id] = res
            elif trk_id is not None and current_status is not None:
                results[trk_id] = self._result(
                    label=current_status,
                    conf=1.0,
                    correct=(current_status in ("OK", "SKIP")),
                    rule=self.get_today_rule_display(weekday_override),
                    status=current_status,
                    msg=f"Trang phuc: {current_status}"
                )

        return results


    def _check_rule(self, predicted_label: str, rule: UniformRule) -> bool:
        """Kiểm tra nhãn dự đoán có khớp với quy định hôm nay không."""
        if rule == UniformRule.TRANG_PHUC_DAN_TOC:
            return is_ethnic_label(predicted_label)
        mapping = {
            UniformRule.AO_TRANG           : ["ao_trang"],
            UniformRule.AO_DOAN            : ["ao_doan"],
            UniformRule.AO_CO_DO           : ["co_do", "ao_co_do"],
        }
        allowed = mapping.get(rule, [])
        return predicted_label in allowed

    @staticmethod
    def _result(label, conf, correct, rule, status, msg) -> dict:
        return {
            "label"      : label,
            "confidence" : round(conf, 3),
            "is_correct" : correct,
            "rule"       : rule,
            "status"     : status,
            "message"    : msg,
        }

    # ------------------------------------------------------------------
    # VẼ KẾT QUẢ LÊN FRAME (Dùng trong chế độ realtime)
    # ------------------------------------------------------------------
    def draw_result(self, frame: np.ndarray, result: dict,
                    position: tuple = (10, 30)) -> np.ndarray:
        """Vẽ thông tin trang phục lên frame camera."""
        status  = result.get("status", "")
        message = result.get("message", "")
        rule    = result.get("rule", "")
        
        # Chọn màu theo trạng thái
        color_map = {
            "OK"      : COLOR_OK,
            "FAIL"    : COLOR_FAIL,
            "SKIP"    : COLOR_SKIP,
            "UNCLEAR" : COLOR_UNCLEAR,
            "NO_MODEL": COLOR_UNCLEAR,
        }
        color = color_map.get(status, COLOR_UNCLEAR)

        x, y = position
        # Nền mờ cho chữ
        overlay = frame.copy()
        cv2.rectangle(overlay, (x, y - 20), (x + 420, y + 55), (30, 30, 30), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        # Dòng 1: Quy định hôm nay
        weekday_names = ["Thu 2", "Thu 3", "Thu 4", "Thu 5", "Thu 6", "Thu 7", "CN"]
        today_name    = weekday_names[datetime.now().weekday()]
        cv2.putText(frame, f"{today_name}: {rule}",
                    (x, y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)

        # Dòng 2: Kết quả nhận diện
        cv2.putText(frame, message,
                    (x, y + 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        return frame


# ==============================================================
# CHẠY TEST TRỰC TIẾP
# ==============================================================
def run_camera_test():
    """Test nhận diện trang phục realtime qua webcam."""
    checker = UniformChecker()
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[ERROR] Không mở được camera!")
        return

    print("[INFO] Đang mở camera test... Nhấn 'Q' để thoát")
    print(f"[INFO] Hôm nay: {checker.get_today_rule_display()}")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)  # Lật gương

        # Nhận diện trang phục
        result = checker.predict(frame)

        # Vẽ kết quả lên frame
        frame = checker.draw_result(frame, result)

        # Hiển thị FPS và thời gian
        now = datetime.now().strftime("%H:%M:%S")
        cv2.putText(frame, now, (frame.shape[1] - 90, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 180, 180), 1)

        cv2.imshow("Kiem tra trang phuc hoc sinh - Nhan Q de thoat", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


def run_image_test(image_path: str):
    """Test nhận diện trang phục trên một ảnh tĩnh."""
    checker = UniformChecker()
    
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"[ERROR] Không đọc được ảnh: {image_path}")
        return
    
    result = checker.predict(frame)
    
    print("\n===== KẾT QUẢ NHẬN DIỆN =====")
    for k, v in result.items():
        print(f"  {k:15s}: {v}")
    
    # Vẽ và hiển thị
    frame = checker.draw_result(frame, result)
    
    # Resize nếu ảnh quá to
    h, w = frame.shape[:2]
    if w > 900:
        scale = 900 / w
        frame = cv2.resize(frame, (900, int(h * scale)))
    
    cv2.imshow("Kiem tra trang phuc - Nhan phim bat ky de thoat", frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]

    if "--image" in args:
        idx = args.index("--image")
        if idx + 1 < len(args):
            run_image_test(args[idx + 1])
        else:
            print("Dùng: python uniform_checker.py --image <duong_dan_anh>")
    else:
        # Mặc định: test camera
        run_camera_test()
