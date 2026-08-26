# -*- coding: utf-8 -*-
"""
=============================================================
  BUOC 2: MULTI-OBJECT TRACKING (MOT) & SPATIAL FUSION
  tracker.py

  Muc tieu: Cho phep he thong nhan dien CUNG LUC nhieu nguoi
  (3-8 nguoi) trong khung hinh ma khong bi nham lan du lieu
  giua QR / khuon mat / trang phuc cua tung nguoi.
=============================================================
"""

import time
from typing import Dict, List, Optional, Tuple

BoxType = Tuple[int, int, int, int]   # (x, y, w, h)


def _iou(box_a: BoxType, box_b: BoxType) -> float:
    ax1, ay1, aw, ah = box_a
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx1, by1, bw, bh = box_b
    bx2, by2 = bx1 + bw, by1 + bh

    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0

    area_a = max(0, aw) * max(0, ah)
    area_b = max(0, bw) * max(0, bh)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _centroid(box: BoxType) -> Tuple[float, float]:
    x, y, w, h = box
    return (x + w / 2.0, y + h / 2.0)


def _dist(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    return ((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) ** 0.5


def _point_in_box(point: Tuple[float, float], box: Optional[BoxType],
                   margin_ratio: float = 0.35) -> bool:
    if box is None:
        return False
    px, py = point
    x, y, w, h = box
    mx, my = w * margin_ratio, h * margin_ratio
    return (x - mx) <= px <= (x + w + mx) and (y - my) <= py <= (y + h + my)


class TrackState:
    __slots__ = (
        "id", "body_box", "centroid",
        "student_id", "name",
        "qr_scanned", "face_matched",
        "uniform_status", "is_stranger",
        "is_spoof", "spoof_status", "last_uniform_check_frame",
        "captured_violations",
        "status_time", "last_seen", "hits",
        "face_location", "attendance_done",
    )

    def __init__(self, track_id: int, body_box: BoxType):
        self.id = track_id
        self.body_box = body_box
        self.centroid = _centroid(body_box)

        self.student_id: Optional[str] = None
        self.name: Optional[str] = None
        self.qr_scanned: bool = False
        self.face_matched: bool = False
        self.uniform_status: Optional[str] = None
        self.is_stranger: bool = False
        self.is_spoof: bool = False
        self.spoof_status: Optional[str] = None
        self.last_uniform_check_frame: int = 0
        self.captured_violations: set = set()
        self.status_time: float = time.time()

        self.last_seen: float = time.time()
        self.hits: int = 1
        self.face_location = None
        self.attendance_done: bool = False

    def to_dict(self) -> dict:
        return {
            "id":              self.id,
            "student_id":      self.student_id,
            "name":            self.name,
            "qr_scanned":      self.qr_scanned,
            "face_matched":    self.face_matched,
            "uniform_status":  self.uniform_status,
            "is_stranger":     self.is_stranger,
            "is_spoof":        self.is_spoof,
            "spoof_status":    self.spoof_status,
            "status_time":     self.status_time,
        }

    def reset_identity(self):
        self.student_id = None
        self.name = None
        self.qr_scanned = False
        self.face_matched = False
        self.uniform_status = None
        self.is_stranger = False
        self.is_spoof = False
        self.spoof_status = None
        self.last_uniform_check_frame = 0
        self.captured_violations.clear()
        self.status_time = time.time()
        self.attendance_done = False


class MultiObjectTracker:
    def __init__(self,
                 max_disappeared: int = 45,
                 iou_threshold: float = 0.25,
                 max_centroid_dist: float = 140.0,
                 max_tracks: int = 8):
        self.next_id: int = 1
        self.tracks: Dict[int, TrackState] = {}
        self.disappeared: Dict[int, int] = {}

        self.max_disappeared = max_disappeared
        self.iou_threshold = iou_threshold
        self.max_centroid_dist = max_centroid_dist
        self.max_tracks = max_tracks

    def update(self, body_boxes: List[BoxType]) -> Dict[int, TrackState]:
        body_boxes = list(body_boxes)[: self.max_tracks] if body_boxes else []
        now = time.time()

        if not body_boxes:
            for tid in list(self.disappeared.keys()):
                self.disappeared[tid] += 1
                if self.disappeared[tid] > self.max_disappeared:
                    self.tracks.pop(tid, None)
                    self.disappeared.pop(tid, None)
            return self.tracks

        if not self.tracks:
            for box in body_boxes:
                self._register(box)
            return self.tracks

        track_ids = list(self.tracks.keys())
        unmatched_tracks = set(track_ids)
        unmatched_boxes = set(range(len(body_boxes)))
        matches: List[Tuple[int, int]] = []

        iou_candidates = []
        for tid in track_ids:
            for bi, box in enumerate(body_boxes):
                score = _iou(self.tracks[tid].body_box, box)
                if score >= self.iou_threshold:
                    iou_candidates.append((score, tid, bi))
        iou_candidates.sort(key=lambda t: t[0], reverse=True)

        for score, tid, bi in iou_candidates:
            if tid in unmatched_tracks and bi in unmatched_boxes:
                matches.append((tid, bi))
                unmatched_tracks.discard(tid)
                unmatched_boxes.discard(bi)

        if unmatched_tracks and unmatched_boxes:
            dist_candidates = []
            for tid in unmatched_tracks:
                c1 = self.tracks[tid].centroid
                for bi in unmatched_boxes:
                    d = _dist(c1, _centroid(body_boxes[bi]))
                    if d <= self.max_centroid_dist:
                        dist_candidates.append((d, tid, bi))
            dist_candidates.sort(key=lambda t: t[0])

            for d, tid, bi in dist_candidates:
                if tid in unmatched_tracks and bi in unmatched_boxes:
                    matches.append((tid, bi))
                    unmatched_tracks.discard(tid)
                    unmatched_boxes.discard(bi)

        for tid, bi in matches:
            trk = self.tracks[tid]
            trk.body_box = body_boxes[bi]
            trk.centroid = _centroid(body_boxes[bi])
            trk.last_seen = now
            trk.hits += 1
            self.disappeared[tid] = 0

        for tid in unmatched_tracks:
            self.disappeared[tid] = self.disappeared.get(tid, 0) + 1
            if self.disappeared[tid] > self.max_disappeared:
                self.tracks.pop(tid, None)
                self.disappeared.pop(tid, None)

        if len(self.tracks) < self.max_tracks:
            for bi in unmatched_boxes:
                if len(self.tracks) >= self.max_tracks:
                    break
                self._register(body_boxes[bi])

        return self.tracks

    def _register(self, box: BoxType) -> int:
        tid = self.next_id
        self.next_id += 1
        self.tracks[tid] = TrackState(tid, box)
        self.disappeared[tid] = 0
        return tid

    def find_track_for_point(self, point: Tuple[float, float]) -> Optional[TrackState]:
        best, best_d = None, float("inf")
        for trk in self.tracks.values():
            if _point_in_box(point, trk.body_box):
                d = _dist(point, trk.centroid)
                if d < best_d:
                    best, best_d = trk, d
        return best

    def find_track_for_face(self, face_location) -> Optional[TrackState]:
        top, right, bottom, left = face_location
        cx, cy = (left + right) / 2.0, (top + bottom) / 2.0
        return self.find_track_for_point((cx, cy))

    def find_track_for_qr(self, qr_rect) -> Optional[TrackState]:
        try:
            x, y, w, h = qr_rect.left, qr_rect.top, qr_rect.width, qr_rect.height
        except AttributeError:
            x, y, w, h = qr_rect
        cx, cy = x + w / 2.0, y + h / 2.0

        trk = self.find_track_for_point((cx, cy))
        if trk is not None:
            return trk

        best, best_d = None, float("inf")
        for t in self.tracks.values():
            d = _dist((cx, cy), t.centroid)
            if d < best_d:
                best, best_d = t, d
        return best

    @staticmethod
    def link_face(track: TrackState, student_id: Optional[str],
                  name: Optional[str], location) -> None:
        track.face_location = location
        if student_id:
            track.student_id = student_id
            track.name = name
            track.face_matched = True
            track.is_stranger = False
        else:
            track.face_matched = False
            track.is_stranger = True
        track.status_time = time.time()

    @staticmethod
    def link_qr(track: TrackState, student_id: str, name: str) -> None:
        track.qr_scanned = True
        if not track.face_matched:
            track.student_id = student_id
            track.name = name
        track.status_time = time.time()

    @staticmethod
    def link_uniform(track: TrackState, status: str) -> None:
        track.uniform_status = status
        track.status_time = time.time()

    @staticmethod
    def link_spoof(track: TrackState, is_spoof: bool, spoof_status: str) -> None:
        track.is_spoof = is_spoof
        track.spoof_status = spoof_status
        track.status_time = time.time()

    @staticmethod
    def ready_for_attendance(track: TrackState) -> bool:
        return bool(
            track.qr_scanned and track.face_matched
            and track.student_id and not track.attendance_done
            and not track.is_spoof
        )

    def get_active_tracks(self) -> List[TrackState]:
        return list(self.tracks.values())

    def get_track(self, track_id: int) -> Optional[TrackState]:
        return self.tracks.get(track_id)

    def count(self) -> int:
        return len(self.tracks)

    def draw_tracks(self, frame, color: Tuple[int, int, int] = (255, 210, 0)):
        import cv2
        for trk in self.tracks.values():
            x, y, w, h = trk.body_box
            box_color = color
            if trk.is_spoof:
                box_color = (0, 0, 255)
            elif trk.is_stranger:
                box_color = (30, 30, 220)
            elif trk.face_matched and trk.qr_scanned:
                box_color = (0, 220, 80)

            cv2.rectangle(frame, (x, y), (x + w, y + h), box_color, 1)
            label = f"ID{trk.id}"
            if trk.name:
                label += f" {trk.name}"
            flags = []
            if trk.qr_scanned:
                flags.append("QR")
            if trk.face_matched:
                flags.append("MAT")
            if trk.uniform_status:
                flags.append(trk.uniform_status)
            if trk.spoof_status and trk.is_spoof:
                flags.append(trk.spoof_status)
            if flags:
                label += " [" + "/".join(flags) + "]"
            cv2.putText(frame, label, (x, max(12, y - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, box_color, 1)
        return frame
