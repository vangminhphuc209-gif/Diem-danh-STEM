# -*- coding: utf-8 -*-
"""
=============================================================================
  NHẬN DIỆN TRANG PHỤC 54 DÂN TỘC VIỆT NAM — TAXONOMY & HYBRID AI VERIFIER
  edge/uniform/ethnic_54.py

  Thành phần:
  1. ETHNIC_GROUPS_54: Danh mục chuẩn 54 dân tộc Việt Nam (slug, tên tiếng Việt,
     tên không dấu cho OpenCV HUD).
  2. ensure_dataset_54_dirs(): Khởi tạo sẵn 55 thư mục dataset (54 dân tộc + other)
     để huấn luyện model offline uniform_model_54.tflite.
  3. EthnicVisionVerifier: Lớp nhận diện lai bất đồng bộ bằng Gemini Vision API
     - Không bao giờ chặn (block) luồng camera realtime (chạy trên ThreadPool).
     - Cache kết quả theo track/học sinh (mặc định 600s) -> chỉ gọi 1 lần/HS/buổi.
     - Tự động lưu ảnh đã xác nhận (conf >= 0.75) vào uniform_dataset_54/train/<slug>/
       để tích lũy dữ liệu huấn luyện model offline 100%.
=============================================================================
"""
import base64
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

# Danh mục chính thức 54 dân tộc Việt Nam: (slug, tên tiếng Việt, tên ASCII cho OpenCV)
ETHNIC_GROUPS_54: List[Tuple[str, str, str]] = [
    ("kinh", "Kinh", "Kinh"),
    ("tay", "Tày", "Tay"),
    ("thai", "Thái", "Thai"),
    ("muong", "Mường", "Muong"),
    ("khmer", "Khmer", "Khmer"),
    ("hoa", "Hoa", "Hoa"),
    ("nung", "Nùng", "Nung"),
    ("hmong", "H'Mông", "H'Mong"),
    ("dao", "Dao", "Dao"),
    ("gia_rai", "Gia Rai", "Gia Rai"),
    ("e_de", "Ê Đê", "E De"),
    ("ba_na", "Ba Na", "Ba Na"),
    ("xo_dang", "Xơ Đăng", "Xo Dang"),
    ("san_chay", "Sán Chay", "San Chay"),
    ("co_ho", "Cơ Ho", "Co Ho"),
    ("cham", "Chăm", "Cham"),
    ("san_diu", "Sán Dìu", "San Diu"),
    ("hre", "Hrê", "Hre"),
    ("ra_glai", "Ra Glai", "Ra Glai"),
    ("mnong", "Mnông", "Mnong"),
    ("xtieng", "X'Tiêng", "X'Tieng"),
    ("bru_van_kieu", "Bru - Vân Kiều", "Bru-Van Kieu"),
    ("tho", "Thổ", "Tho"),
    ("kho_mu", "Khơ Mú", "Kho Mu"),
    ("co_tu", "Cơ Tu", "Co Tu"),
    ("giay", "Giáy", "Giay"),
    ("gie_trieng", "Giẻ Triêng", "Gie Trieng"),
    ("ta_oi", "Tà Ôi", "Ta Oi"),
    ("ma", "Mạ", "Ma"),
    ("co", "Co", "Co"),
    ("cho_ro", "Chơ Ro", "Cho Ro"),
    ("xinh_mun", "Xinh Mun", "Xinh Mun"),
    ("ha_nhi", "Hà Nhì", "Ha Nhi"),
    ("chu_ru", "Chu Ru", "Chu Ru"),
    ("lao", "Lào", "Lao"),
    ("khang", "Kháng", "Khang"),
    ("la_chi", "La Chí", "La Chi"),
    ("phu_la", "Phù Lá", "Phu La"),
    ("la_hu", "La Hủ", "La Hu"),
    ("la_ha", "La Ha", "La Ha"),
    ("pa_then", "Pà Thẻn", "Pa Then"),
    ("chut", "Chứt", "Chut"),
    ("lu", "Lự", "Lu"),
    ("lo_lo", "Lô Lô", "Lo Lo"),
    ("mang", "Mảng", "Mang"),
    ("co_lao", "Cờ Lao", "Co Lao"),
    ("bo_y", "Bố Y", "Bo Y"),
    ("cong", "Cống", "Cong"),
    ("ngai", "Ngái", "Ngai"),
    ("si_la", "Si La", "Si La"),
    ("pu_peo", "Pu Péo", "Pu Peo"),
    ("ro_mam", "Rơ Măm", "Ro Mam"),
    ("brau", "Brâu", "Brau"),
    ("o_du", "Ơ Đu", "O Du"),
]

ETHNIC_BY_SLUG: Dict[str, Tuple[str, str]] = {
    slug: (vi, asc) for slug, vi, asc in ETHNIC_GROUPS_54
}
ETHNIC_SLUGS: List[str] = [slug for slug, _, _ in ETHNIC_GROUPS_54]
ETHNIC_SLUG_SET = set(ETHNIC_SLUGS)


def normalize_ethnic_slug(label: str) -> str:
    """Chuẩn hóa nhãn dân tộc (hỗ trợ cả dạng 'dan_toc_thai' hoặc 'thai')."""
    if not label:
        return ""
    s = label.strip().lower().replace("-", "_").replace(" ", "_")
    if s.startswith("dan_toc_"):
        s = s[len("dan_toc_"):]
    return s


def is_ethnic_label(label: str) -> bool:
    """Trả về True nếu nhãn là trang phục dân tộc chung hoặc 1 trong 54 dân tộc VN."""
    if not label:
        return False
    low = label.strip().lower()
    if low == "trang_phuc_dan_toc":
        return True
    return normalize_ethnic_slug(low) in ETHNIC_SLUG_SET


def format_ethnic_name(label: str, ascii_only: bool = False) -> str:
    """Trả về tên hiển thị đẹp cho nhãn dân tộc."""
    if not label:
        return "Trang phuc dan toc" if ascii_only else "Trang phục dân tộc"
    low = label.strip().lower()
    if low == "trang_phuc_dan_toc":
        return "Trang phuc dan toc" if ascii_only else "Trang phục dân tộc"
    slug = normalize_ethnic_slug(low)
    if slug in ETHNIC_BY_SLUG:
        vi, asc = ETHNIC_BY_SLUG[slug]
        return f"Dan toc {asc}" if ascii_only else f"Dân tộc {vi}"
    return label


def get_default_dataset_54_dir() -> Path:
    """Trả về thư mục lưu dataset 54 dân tộc (ưu tiên backend/data/uniform_dataset_54)."""
    here = Path(__file__).resolve()
    repo_root = here.parents[2]
    backend_data = repo_root / "backend" / "data"
    if backend_data.exists():
        return backend_data / "uniform_dataset_54"
    return here.parents[1] / "data" / "uniform_dataset_54"


def ensure_dataset_54_dirs(dataset_dir: Optional[Path] = None) -> Path:
    """Khởi tạo 55 thư mục (54 dân tộc + other) cho train và val."""
    root = Path(dataset_dir) if dataset_dir else get_default_dataset_54_dir()
    for split in ("train", "val"):
        (root / split / "other").mkdir(parents=True, exist_ok=True)
        for slug in ETHNIC_SLUGS:
            (root / split / slug).mkdir(parents=True, exist_ok=True)

    readme = root / "README_54_DAN_TOC.txt"
    if not readme.exists():
        lines = [
            "DATASET TRANG PHUC 54 DAN TOC VIET NAM (55 LOP: 54 DAN TOC + OTHER)",
            "Dat anh trang phuc tung dan toc vao thu muc train/<slug>/ (toi thieu 30-50 anh/dan toc)",
            "va val/<slug>/ (khoang 20% anh), sau do chay:",
            "    python edge/uniform/uniform_trainer.py --mode 54",
            "",
            "Danh sach 54 thu muc chuan:",
        ]
        for idx, (slug, vi, _) in enumerate(ETHNIC_GROUPS_54, 1):
            lines.append(f"  {idx:02d}. {slug:<15} -> Dân tộc {vi}")
        lines.append("  55. other           -> Trang phục thường / không phải trang phục dân tộc")
        readme.write_text("\n".join(lines), encoding="utf-8")
    return root


def _load_gemini_config() -> Tuple[str, str]:
    """Đọc GEMINI_API_KEY & GEMINI_MODEL từ biến môi trường hoặc backend/.env."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()
    if not api_key or not model:
        env_candidates = [
            Path(__file__).resolve().parents[2] / "backend" / ".env",
            Path(__file__).resolve().parents[1] / ".env",
        ]
        for env_path in env_candidates:
            if not env_path.is_file():
                continue
            try:
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip('"').strip("'")
                    if k == "GEMINI_API_KEY" and not api_key:
                        api_key = v
                    elif k == "GEMINI_MODEL" and not model:
                        model = v
            except Exception:
                pass
    if not model:
        model = "gemini-2.0-flash"
    return api_key, model


_PROMPT_54_ETHNIC = (
    "Ban la chuyen gia van hoa Viet Nam. Hay quan sat trang phuc nguoi trong anh "
    "va xac dinh xem nguoi do co dang mac TRANG PHUC TRUYEN THONG cua mot trong "
    "54 dan toc Viet Nam hay khong (bao gom ao dai Kinh, trang phuc Tay, Thai, "
    "H'Mong, Dao, Muong, Khmer, Cham, E De, Ba Na, Gia Rai, Nung, Ha Nhi, Lo Lo, "
    "Giay, Pa Then, Kho Mu, v.v.).\n"
    "Chi tra ve DUY NHAT 1 doi tuong JSON hop le (khong markdown, khong giai thich them):\n"
    '{"is_ethnic": true/false, "slug": "<1 trong 54 slug ben duoi hoac other>", '
    '"confidence": 0.0-1.0, "note": "<mo ta ngan <= 10 tu>"}\n'
    "Danh sach 54 slug hop le: " + ", ".join(ETHNIC_SLUGS) + ", other.\n"
    "Neu mac trang phuc dan toc Viet Nam nhung khong chac chan thuoc dan toc nao, "
    'dat is_ethnic=true, slug="trang_phuc_dan_toc", confidence=0.75. '
    "Neu mac ao thun/so mi/dong phuc thuong/ao khoac binh thuong, "
    'dat is_ethnic=false, slug="other".'
)


class EthnicVisionVerifier:
    """
    Bộ nhận diện trang phục 54 dân tộc chạy ngầm (Hybrid Gemini Vision).
    Không bao giờ block vòng lặp camera realtime.
    """

    def __init__(
        self,
        enabled: bool = True,
        auto_collect: bool = True,
        cache_ttl_s: float = 600.0,
        max_collect_per_slug_day: int = 30,
        dataset_dir: Optional[Path] = None,
    ):
        self.api_key, self.model = _load_gemini_config()
        self.enabled = bool(enabled and self.api_key)
        self.auto_collect = bool(auto_collect)
        self.cache_ttl_s = float(cache_ttl_s)
        self.max_collect_per_slug_day = int(max_collect_per_slug_day)
        self.dataset_dir = Path(dataset_dir) if dataset_dir else get_default_dataset_54_dir()

        self._lock = threading.Lock()
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._inflight: set = set()
        self._collect_counts: Dict[str, int] = {}
        self._last_error_ts: float = 0.0
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="Ethnic54Vision")

    @property
    def available(self) -> bool:
        return self.enabled

    def get_cached(self, key: str) -> Optional[Dict[str, Any]]:
        """Lấy kết quả đã nhận diện từ cache (tức thì, không chặn)."""
        if not key:
            return None
        now = time.time()
        with self._lock:
            entry = self._cache.get(key)
            if entry and (now - entry.get("ts", 0.0)) <= self.cache_ttl_s:
                return dict(entry)
            if entry:
                self._cache.pop(key, None)
        return None

    def submit_async(self, key: str, crop_bgr: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Trả về kết quả cache nếu đã có; nếu chưa có thì gửi nhận diện ngầm
        và trả về None ngay lập tức để không làm giảm FPS camera.
        """
        if not self.enabled or not key or crop_bgr is None or crop_bgr.size == 0:
            return None

        cached = self.get_cached(key)
        if cached is not None:
            return cached

        with self._lock:
            if key in self._inflight:
                return None
            # Giới hạn kích thước cache tránh tràn RAM khi chạy dài ngày
            if len(self._cache) > 500:
                cutoff = time.time() - self.cache_ttl_s
                self._cache = {k: v for k, v in self._cache.items() if v.get("ts", 0.0) >= cutoff}
            self._inflight.add(key)

        img_copy = crop_bgr.copy()
        self._executor.submit(self._run_bg, key, img_copy)
        return None

    def _run_bg(self, key: str, crop_bgr: np.ndarray) -> None:
        try:
            res = self.classify_sync(crop_bgr)
            if res is not None:
                res["ts"] = time.time()
                with self._lock:
                    self._cache[key] = res
                if (
                    self.auto_collect
                    and res.get("is_ethnic")
                    and res.get("confidence", 0.0) >= 0.75
                    and res.get("slug") in ETHNIC_SLUG_SET
                ):
                    self._save_dataset_sample(res["slug"], crop_bgr)
        finally:
            with self._lock:
                self._inflight.discard(key)

    def _save_dataset_sample(self, slug: str, crop_bgr: np.ndarray) -> None:
        """Tự động lưu ảnh trang phục đã xác nhận để tích lũy dataset 54 dân tộc."""
        day_key = f"{datetime.now().strftime('%Y%m%d')}_{slug}"
        with self._lock:
            cnt = self._collect_counts.get(day_key, 0)
            if cnt >= self.max_collect_per_slug_day:
                return
            self._collect_counts[day_key] = cnt + 1
        try:
            out_dir = self.dataset_dir / "train" / slug
            out_dir.mkdir(parents=True, exist_ok=True)
            fname = f"auto_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:19]}.jpg"
            cv2.imwrite(str(out_dir / fname), crop_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        except Exception:
            pass

    @staticmethod
    def _parse_json_response(text: str) -> Optional[Dict[str, Any]]:
        if not text:
            return None
        cleaned = text.strip()
        # Loại bỏ code fence nếu Gemini trả về ```json ... ```
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        m = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not m:
            return None
        try:
            data = json.loads(m.group(0))
        except Exception:
            return None
        is_ethnic = bool(data.get("is_ethnic", False))
        raw_slug = normalize_ethnic_slug(str(data.get("slug", "other")))
        if raw_slug == "trang_phuc_dan_toc":
            slug = "trang_phuc_dan_toc"
        elif raw_slug in ETHNIC_SLUG_SET:
            slug = raw_slug
            is_ethnic = True
        else:
            slug = "trang_phuc_dan_toc" if is_ethnic else "other"
        try:
            conf = float(data.get("confidence", 0.0))
        except Exception:
            conf = 0.0
        conf = max(0.0, min(1.0, conf))
        return {
            "is_ethnic": is_ethnic,
            "slug": slug,
            "name_vi": format_ethnic_name(slug, ascii_only=False) if is_ethnic else "Khác",
            "name_ascii": format_ethnic_name(slug, ascii_only=True) if is_ethnic else "Khac",
            "confidence": round(conf, 3),
            "note": str(data.get("note", ""))[:80],
            "source": "gemini_vision_54",
        }

    def classify_sync(self, crop_bgr: np.ndarray, timeout_s: float = 8.0) -> Optional[Dict[str, Any]]:
        """Gọi Gemini Vision API đồng bộ để phân loại trang phục 54 dân tộc."""
        if not self.enabled or crop_bgr is None or crop_bgr.size == 0:
            return None

        # Thu nhỏ ảnh về tối đa 512px để gửi siêu nhanh & tiết kiệm token
        h, w = crop_bgr.shape[:2]
        max_side = max(h, w)
        if max_side > 512:
            scale = 512.0 / max_side
            img = cv2.resize(crop_bgr, (max(32, int(w * scale)), max(32, int(h * scale))), interpolation=cv2.INTER_AREA)
        else:
            img = crop_bgr

        ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
        if not ok:
            return None
        b64_img = base64.b64encode(buf.tobytes()).decode("ascii")

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": _PROMPT_54_ETHNIC},
                        {"inline_data": {"mime_type": "image/jpeg", "data": b64_img}},
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 120,
            },
        }
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            candidates = body.get("candidates") or []
            if not candidates:
                return None
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
            return self._parse_json_response(text)
        except Exception as e:
            now = time.time()
            if now - self._last_error_ts > 60.0:
                self._last_error_ts = now
                print(f"[ETHNIC-54] Tam thoi khong goi duoc Gemini Vision ({e}), giu ket qua TFLite offline.")
            return None
