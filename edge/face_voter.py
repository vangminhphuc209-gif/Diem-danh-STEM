"""
face_voter.py — Gom bằng chứng nhận diện khuôn mặt theo thời gian trước khi điểm danh.

Mỗi người trước camera (theo track MOT, hoặc theo vị trí khuôn mặt nếu không có track) có một
cửa sổ trượt FACE_VOTE_WINDOW_S giây. Chỉ điểm danh khi trong cửa sổ đó:
  - cùng 1 học sinh được nhận ra >= FACE_VOTE_MIN_HITS lần,
  - học sinh đó chiếm >= FACE_VOTE_MIN_RATIO số lần có danh tính (không lẫn với HS khác),
  - điểm cosine trung bình của các lần đó >= FACE_VOTE_MIN_MEAN.
Chậm hơn chốt theo 2-4 khung hình, nhưng 1 vài khung hình nhận nhầm không thể gây điểm danh sai.
"""
import time
from collections import deque
from typing import Any, Deque, Dict, Optional, Tuple

try:
    from config import (FACE_VOTE_WINDOW_S, FACE_VOTE_MIN_HITS,
                        FACE_VOTE_MIN_RATIO, FACE_VOTE_MIN_MEAN)
except ImportError:
    FACE_VOTE_WINDOW_S, FACE_VOTE_MIN_HITS, FACE_VOTE_MIN_RATIO, FACE_VOTE_MIN_MEAN = 3.0, 6, 0.8, 0.55
try:
    from config import FACE_VOTE_MIN_SPAN_S, FACE_VOTE_MIN_RATIO_ALL
except ImportError:
    FACE_VOTE_MIN_SPAN_S, FACE_VOTE_MIN_RATIO_ALL = 1.5, 0.6


class FaceVoter:
    def __init__(self, window_s: float = FACE_VOTE_WINDOW_S, min_hits: int = FACE_VOTE_MIN_HITS,
                 min_ratio: float = FACE_VOTE_MIN_RATIO, min_mean: float = FACE_VOTE_MIN_MEAN):
        self.window_s = float(window_s)
        self.min_hits = int(min_hits)
        self.min_ratio = float(min_ratio)
        self.min_span_s = float(FACE_VOTE_MIN_SPAN_S)
        self.min_ratio_all = float(FACE_VOTE_MIN_RATIO_ALL)
        self.min_mean = float(min_mean)
        self._obs: Dict[Any, Deque[Tuple[float, Optional[str], float]]] = {}
        self.first_seen: Dict[Any, float] = {}   # Lan dau thay nguoi nay (do do tre diem danh)
        self._loc_last: Dict[Any, Tuple[float, float, float, float]] = {}   # key -> (cx, cy, w, ts)
        self._loc_seq = 0
        self._frame_ts: Optional[float] = None
        self._claimed: set = set()

    def key_for(self, track, location, now: Optional[float] = None) -> Any:
        """Khóa người: id track MOT; nếu không có track thì BÁM THEO VỊ TRÍ khuôn mặt đang di chuyển.

        [đám đông] Trước đây người không có track (quá số người theo dõi) bị khóa theo ô lưới 80px cố định:
        người đang đi bộ đổi ô liên tục -> phiếu bị rải ra nhiều ô -> không bao giờ đủ phiếu -> bị sót.
        Nay: nối với "người không track" gần nhất vừa thấy (<= 0.6s, tâm lệch <= 1.5 bề rộng mặt,
        kích thước mặt tương đương). Mỗi người chỉ nối 1 lần mỗi khung -> 2 người đứng cạnh không bị gộp.
        """
        if track is not None:
            return ("trk", track.id)
        now = time.time() if now is None else now
        top, right, bottom, left = location
        cx, cy, w = (left + right) / 2.0, (top + bottom) / 2.0, max(1.0, float(right - left))
        if now != self._frame_ts:              # khung mới -> cho phép nối lại
            self._frame_ts, self._claimed = now, set()
        best, best_d = None, None
        for k, (px, py, pw, pts) in self._loc_last.items():
            if k in self._claimed or now - pts > 0.6:
                continue
            if not (0.6 <= w / pw <= 1.67):
                continue
            d = ((cx - px) ** 2 + (cy - py) ** 2) ** 0.5
            if d <= 1.5 * max(w, pw) and (best_d is None or d < best_d):
                best, best_d = k, d
        if best is None:
            self._loc_seq += 1
            best = ("loc", self._loc_seq)
        self._claimed.add(best)
        self._loc_last[best] = (cx, cy, w, now)
        for k in [k for k, v in self._loc_last.items() if now - v[3] > 5.0]:
            self._loc_last.pop(k, None)
        return best

    def add(self, key: Any, student_id: Optional[str], conf: float, now: float) -> None:
        q = self._obs.setdefault(key, deque())
        self.first_seen.setdefault(key, now)
        q.append((now, student_id, float(conf or 0.0)))
        self._trim(q, now)

    def _trim(self, q: Deque, now: float) -> None:
        while q and now - q[0][0] > self.window_s:
            q.popleft()

    def decide(self, key: Any, now: float) -> Optional[Tuple[str, float, int]]:
        """Trả (student_id, điểm trung bình, số lần) nếu đủ bằng chứng, ngược lại None."""
        q = self._obs.get(key)
        if not q:
            return None
        self._trim(q, now)
        votes: Dict[str, list] = {}
        times: Dict[str, list] = {}
        for ts, sid, conf in q:
            if sid:
                votes.setdefault(sid, []).append(conf)
                times.setdefault(sid, []).append(ts)
        if not votes:
            return None
        best_sid, confs = max(votes.items(), key=lambda kv: (len(kv[1]), sum(kv[1])))
        total = sum(len(v) for v in votes.values())
        hits = len(confs)
        mean = sum(confs) / hits
        # [chinh xac] Cac lan nhan ra phai trai dai >= min_span_s (nhieu goc/khung khac nhau),
        # khong chap nhan 1 loat khung lien tiep cua cung 1 khoanh khac (de nhan nham dong loat).
        span = max(times[best_sid]) - min(times[best_sid])
        # [chinh xac] Ti le tren TAT CA cac khung thay mat nguoi nay (ke ca khung "khong ro"/"dang xac minh").
        # Truoc day chi tinh tren khung co ten -> nguoi la thinh thoang bi gan 1 ten (30% khung) van du phieu.
        all_obs = len(q)
        if (hits >= self.min_hits and hits / total >= self.min_ratio and mean >= self.min_mean
                and span >= self.min_span_s and hits / max(1, all_obs) >= self.min_ratio_all):
            return best_sid, mean, hits
        return None

    def reset(self, key: Any) -> None:
        self._obs.pop(key, None)
        self.first_seen.pop(key, None)

    def gc(self, now: float) -> None:
        """Dọn các người đã rời khỏi khung hình."""
        for k in [k for k, q in self._obs.items() if not q or now - q[-1][0] > self.window_s]:
            self._obs.pop(k, None)
            self.first_seen.pop(k, None)
