"""
stranger_filter.py — Lọc báo động giả "NGƯỜI LẠ"

Ngưỡng phát hiện mặt (YUNET_SCORE_THRESHOLD 0.40, MIN_FACE_SIZE 26) được hạ thấp để điểm danh
bắt được mặt nghiêng / ở xa. Hệ quả: tai nghe, lưng ghế, màn hình... đôi khi bị YuNet coi là "mặt",
không khớp học sinh nào -> bị gắn "stranger". Vật thể đứng yên nên luôn đủ số khung liên tiếp
và bắn cảnh báo an ninh giả.

Bộ lọc này CHỈ áp cho cảnh báo người lạ (không ảnh hưởng nhận diện / điểm danh học sinh):
  1. Điểm phát hiện YuNet phải cao (>= STRANGER_MIN_DET_SCORE).
  2. Khuôn mặt đủ lớn (>= STRANGER_MIN_FACE_PX và >= STRANGER_MIN_FACE_RATIO chiều rộng khung).
  3. Landmark hợp lý về hình học (2 mắt ngang nhau, mũi nằm giữa & dưới mắt, miệng dưới mũi).
  4. Phải xuất hiện liên tục >= STRANGER_MIN_PERSIST_S giây VÀ đã có lúc di chuyển
     (tâm mặt dời > 1/4 cỡ mặt). Người thật luôn nhúc nhích; tai nghe, lưng ghế thì không.
  5. "Điểm nóng tĩnh": một ứng viên đứng yên quá STRANGER_STATIC_S giây là vật thể nền
     -> ghi nhớ vị trí đó và bỏ qua mọi ứng viên người lạ tại đó trong STRANGER_HOTSPOT_TTL_S giây.
     Người thật ở cổng luôn di chuyển; vật thể nền thì không.
"""
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from config import (  # type: ignore
        STRANGER_MIN_DET_SCORE, STRANGER_MIN_FACE_PX, STRANGER_MIN_FACE_RATIO,
        STRANGER_MIN_PERSIST_S, STRANGER_STATIC_S, STRANGER_HOTSPOT_TTL_S,
    )
except Exception:
    STRANGER_MIN_DET_SCORE = 0.80
    STRANGER_MIN_FACE_PX = 48
    STRANGER_MIN_FACE_RATIO = 0.025
    STRANGER_MIN_PERSIST_S = 1.2
    STRANGER_STATIC_S = 12.0
    STRANGER_HOTSPOT_TTL_S = 1800.0

Loc = Tuple[int, int, int, int]  # (top, right, bottom, left)


def _center(loc: Loc) -> Tuple[float, float]:
    t, r, b, l = loc
    return (l + r) / 2.0, (t + b) / 2.0


def _size(loc: Loc) -> Tuple[int, int]:
    t, r, b, l = loc
    return r - l, b - t


def landmarks_plausible(raw_face: Optional[Sequence[float]]) -> bool:
    """Kiểm tra 5 landmark YuNet: [x,y,w,h, reX,reY, leX,leY, nX,nY, rmX,rmY, lmX,lmY, score]."""
    if raw_face is None:
        return True  # backend khác (dlib) không có landmark -> không chặn ở bước này
    try:
        f = [float(v) for v in raw_face]
        bw, bh = f[2], f[3]
        rex, rey, lex, ley, nx, ny = f[4], f[5], f[6], f[7], f[8], f[9]
        rmx, rmy, lmx, lmy = f[10], f[11], f[12], f[13]
    except Exception:
        return True
    if bw <= 0 or bh <= 0:
        return False
    eye_dx = abs(lex - rex)
    eye_dy = abs(ley - rey)
    # Hai mắt cách nhau hợp lý và không lệch dọc quá nhiều (đầu nghiêng tối đa ~35°)
    if eye_dx < 0.18 * bw or eye_dy > 0.7 * max(eye_dx, 1.0):
        return False
    eye_y = (rey + ley) / 2.0
    mouth_y = (rmy + lmy) / 2.0
    # Mũi nằm dưới đường mắt, miệng nằm dưới mũi
    if not (ny > eye_y and mouth_y > ny):
        return False
    # Mũi nằm trong khoảng ngang của hai mắt (nới rộng cho mặt nghiêng)
    lo, hi = min(rex, lex), max(rex, lex)
    margin = 0.35 * (hi - lo)
    if not (lo - margin <= nx <= hi + margin):
        return False
    # Khoảng mắt -> miệng phải tương xứng với chiều cao khung mặt
    if (mouth_y - eye_y) < 0.2 * bh:
        return False
    return True


class StrangerGate:
    """Theo dõi ứng viên người lạ giữa các lần AI trả kết quả và quyết định có báo động không."""

    def __init__(self, min_det_score: float = STRANGER_MIN_DET_SCORE,
                 min_face_px: int = STRANGER_MIN_FACE_PX,
                 min_face_ratio: float = STRANGER_MIN_FACE_RATIO,
                 min_persist_s: float = STRANGER_MIN_PERSIST_S,
                 static_s: float = STRANGER_STATIC_S,
                 hotspot_ttl_s: float = STRANGER_HOTSPOT_TTL_S):
        self.min_det_score = min_det_score
        self.min_face_px = min_face_px
        self.min_face_ratio = min_face_ratio
        self.min_persist_s = min_persist_s
        self.static_s = static_s
        self.hotspot_ttl_s = hotspot_ttl_s
        # Ứng viên đang theo dõi: {first_ts, last_ts, anchor(cx,cy), anchor_ts, loc, size}
        self._cands: List[Dict[str, Any]] = []
        # Điểm nóng tĩnh: {cx, cy, w, h, until}
        self._hotspots: List[Dict[str, float]] = []

    # ------------------------------------------------------------------
    def passes_quality(self, fr: Dict[str, Any], frame_w: int) -> bool:
        loc = fr.get("location")
        if not loc:
            return False
        w, h = _size(loc)
        min_px = max(self.min_face_px, int(self.min_face_ratio * max(frame_w, 1)))
        if w < min_px or h < min_px:
            return False
        raw = fr.get("raw_face")
        score = fr.get("det_score")
        if score is None and raw is not None:
            try:
                score = float(raw[14])
            except Exception:
                score = None
        if score is not None and score < self.min_det_score:
            return False
        return landmarks_plausible(raw)

    def _in_hotspot(self, loc: Loc, now: float) -> bool:
        self._hotspots = [hs for hs in self._hotspots if hs["until"] > now]
        cx, cy = _center(loc)
        for hs in self._hotspots:
            tol = 0.5 * max(hs["w"], hs["h"])
            if abs(cx - hs["cx"]) <= tol and abs(cy - hs["cy"]) <= tol:
                return True
        return False

    def update(self, strangers: List[Dict[str, Any]], frame_w: int, now: Optional[float] = None) -> Optional[Dict[str, Any]]:
        """
        Gọi mỗi lần có kết quả AI mới với danh sách các khuôn mặt "stranger" (đã lọc cô lập).
        Trả về khuôn mặt cần báo động (nếu có), ngược lại None.
        """
        now = time.time() if now is None else now
        matched_ids = set()
        alert = None

        for fr in strangers:
            loc = fr.get("location")
            if not loc or not self.passes_quality(fr, frame_w):
                continue
            if self._in_hotspot(loc, now):
                continue
            cx, cy = _center(loc)
            w, h = _size(loc)
            # Ghép với ứng viên gần nhất (tâm cách nhau < 1 chiều rộng mặt)
            best, best_d = None, None
            for i, c in enumerate(self._cands):
                if i in matched_ids:
                    continue
                pcx, pcy = _center(c["loc"])
                d = ((cx - pcx) ** 2 + (cy - pcy) ** 2) ** 0.5
                if d <= max(w, c["size"]) and (best_d is None or d < best_d):
                    best, best_d = i, d
            if best is None:
                self._cands.append({"first_ts": now, "last_ts": now, "anchor": (cx, cy),
                                    "anchor_ts": now, "loc": loc, "size": max(w, h), "moved": False})
                matched_ids.add(len(self._cands) - 1)
                continue
            c = self._cands[best]
            matched_ids.add(best)
            c["last_ts"], c["loc"], c["size"] = now, loc, max(w, h)
            # Đối tượng có di chuyển so với mốc -> đặt lại mốc tĩnh
            ax, ay = c["anchor"]
            if ((cx - ax) ** 2 + (cy - ay) ** 2) ** 0.5 > 0.25 * max(w, h):
                c["anchor"], c["anchor_ts"] = (cx, cy), now
                c["moved"] = True
            if now - c["anchor_ts"] >= self.static_s:
                # Đứng yên quá lâu -> vật thể nền: ghi nhớ điểm nóng, bỏ ứng viên
                self._hotspots.append({"cx": ax, "cy": ay, "w": float(w), "h": float(h),
                                       "until": now + self.hotspot_ttl_s})
                c["last_ts"] = -1.0
                continue
            if alert is None and c["moved"] and (now - c["first_ts"]) >= self.min_persist_s:
                alert = fr

        # Bỏ ứng viên đã mất dấu > 1.5 giây
        self._cands = [c for c in self._cands if now - c["last_ts"] <= 1.5]
        return alert
