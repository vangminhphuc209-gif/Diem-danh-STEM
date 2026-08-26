# -*- coding: utf-8 -*-
"""
=============================================================
  BUOC 2: MULTI-OBJECT TRACKING (MOT) & SPATIAL FUSION
  tracker.py

  Muc tieu: Cho phep he thong nhan dien CUNG LUC nhieu nguoi
  (3-8 nguoi) trong khung hinh ma khong bi nham lan du lieu
  giua QR / khuon mat / trang phuc cua tung nguoi.
<<<<<<< HEAD
=======

  Thanh phan chinh:
    1. MultiObjectTracker — thuat toan theo doi nhe, ket hop:
         - IoU Tracker (uu tien, chinh xac khi cac box gan nhau)
         - Centroid Tracker (fallback khi IoU=0, di chuyen nhanh)
       Moi nguoi xuat hien duoc cap 1 `track_id` duy nhat, duy
       tri xuyen suot cac frame ke ca khi tam thoi bi che khuat.

    2. TrackState — trang thai DOC LAP cho moi track_id:
         {id, student_id, name, qr_scanned, face_matched,
          uniform_status, is_stranger, status_time}

    3. Spatial Fusion helpers — gan QR / khuon mat / ket qua
       trang phuc vao dung track_id dua theo toa do bounding box
       (khong dua vao "nguoi nhan dien gan nhat" nhu truoc day,
       von de bi nham khi nhieu hoc sinh dung gan nhau).

  Dung:
    from tracker import MultiObjectTracker

    mot = MultiObjectTracker()
    mot.update(list_of_body_boxes)                  # (x, y, w, h)
    trk = mot.find_track_for_face(face_location)     # (top,right,bottom,left)
    trk = mot.find_track_for_qr(qr_rect)             # pyzbar Rect hoac (x,y,w,h)
    mot.link_face(trk, student_id, name, location)
    mot.link_qr(trk, student_id, name)
    mot.link_uniform(trk, status)
    if mot.ready_for_attendance(trk): ...
>>>>>>> ac4abce16ed9522215379031f144774db664083f
=============================================================
"""

import time
from typing import Dict, List, Optional, Tuple

BoxType = Tuple[int, int, int, int]   # (x, y, w, h)


<<<<<<< HEAD
def _iou(box_a: BoxType, box_b: BoxType) -> float:
=======
# =============================================================================
# HAM HINH HOC DUNG CHUNG
# =============================================================================
def _iou(box_a: BoxType, box_b: BoxType) -> float:
    """Intersection-over-Union giua 2 box dang (x, y, w, h)."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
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
<<<<<<< HEAD
=======
    """Kiem tra 1 diem co nam trong box hay khong (co bien do de bu
    sai so uoc luong cua HOG / fallback face->body)."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
    if box is None:
        return False
    px, py = point
    x, y, w, h = box
    mx, my = w * margin_ratio, h * margin_ratio
    return (x - mx) <= px <= (x + w + mx) and (y - my) <= py <= (y + h + my)


<<<<<<< HEAD
class TrackState:
=======
# =============================================================================
# TRANG THAI DOC LAP CHO MOI TRACK_ID
# =============================================================================
class TrackState:
    """
    Trang thai theo doi doc lap cho 1 nguoi (1 track_id) dang xuat hien
    trong camera. Duoc cap nhat lien tuc qua Spatial Fusion khi he thong
    phat hien QR / khuon mat / trang phuc trung voi vi tri cua track nay.
    """

>>>>>>> ac4abce16ed9522215379031f144774db664083f
    __slots__ = (
        "id", "body_box", "centroid",
        "student_id", "name",
        "qr_scanned", "face_matched",
        "uniform_status", "is_stranger",
<<<<<<< HEAD
        "is_spoof", "spoof_status", "last_uniform_check_frame",
        "captured_violations",
=======
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        "status_time", "last_seen", "hits",
        "face_location", "attendance_done",
    )

    def __init__(self, track_id: int, body_box: BoxType):
        self.id = track_id
        self.body_box = body_box
        self.centroid = _centroid(body_box)

<<<<<<< HEAD
=======
        # ── Danh tinh & trang thai diem danh (Spatial Fusion) ──
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        self.student_id: Optional[str] = None
        self.name: Optional[str] = None
        self.qr_scanned: bool = False
        self.face_matched: bool = False
<<<<<<< HEAD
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
=======
        self.uniform_status: Optional[str] = None   # OK/FAIL/UNCLEAR/SKIP
        self.is_stranger: bool = False
        self.status_time: float = time.time()

        # ── Trang thai noi bo cua tracker ──
        self.last_seen: float = time.time()
        self.hits: int = 1
        self.face_location = None   # (top, right, bottom, left)
        self.attendance_done: bool = False  # da diem danh (tranh commit lap)

    # -------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Xuat trang thai theo dung cau truc yeu cau:
        {id, student_id, name, qr_scanned, face_matched,
         uniform_status, is_stranger, status_time}"""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        return {
            "id":              self.id,
            "student_id":      self.student_id,
            "name":            self.name,
            "qr_scanned":      self.qr_scanned,
            "face_matched":    self.face_matched,
            "uniform_status":  self.uniform_status,
            "is_stranger":     self.is_stranger,
<<<<<<< HEAD
            "is_spoof":        self.is_spoof,
            "spoof_status":    self.spoof_status,
=======
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            "status_time":     self.status_time,
        }

    def reset_identity(self):
<<<<<<< HEAD
=======
        """Goi sau khi da diem danh xong hoac track qua cu -> lam sach
        de tranh mang trang thai cua nguoi cu sang nguoi dung vao vi tri do."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        self.student_id = None
        self.name = None
        self.qr_scanned = False
        self.face_matched = False
        self.uniform_status = None
        self.is_stranger = False
<<<<<<< HEAD
        self.is_spoof = False
        self.spoof_status = None
        self.last_uniform_check_frame = 0
        self.captured_violations.clear()
=======
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        self.status_time = time.time()
        self.attendance_done = False


<<<<<<< HEAD
class MultiObjectTracker:
=======
# =============================================================================
# MULTI-OBJECT TRACKER (IoU + Centroid, nhe, khong can GPU)
# =============================================================================
class MultiObjectTracker:
    """
    Bo theo doi da doi tuong nhe cho 3-8 nguoi dung truoc camera cung luc.

    Thuat toan (moi frame):
      1. Khop moi body_box moi phat hien voi cac track dang co bang IoU
         (uu tien - chinh xac khi nguoi dung gan/giao nhau).
      2. Voi cac track/box CHUA khop, thu khop tiep bang khoang cach
         centroid (fallback - xu ly truong hop di chuyen nhanh khien
         IoU = 0 giua 2 frame lien tiep).
      3. Track khop -> cap nhat vi tri, giu nguyen track_id (va toan bo
         trang thai QR/mat/trang phuc da gan truoc do).
      4. Track khong khop qua `max_disappeared` frame lien tiep -> xoa.
      5. Box moi khong khop track nao -> dang ky track_id moi.
    """

>>>>>>> ac4abce16ed9522215379031f144774db664083f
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
<<<<<<< HEAD
        self.max_tracks = max_tracks

    def update(self, body_boxes: List[BoxType]) -> Dict[int, TrackState]:
        body_boxes = list(body_boxes)[: self.max_tracks] if body_boxes else []
        now = time.time()

=======
        self.max_tracks = max_tracks   # gioi han 3-8 nguoi theo yeu cau

    # -------------------------------------------------------------------
    # CAP NHAT TRACKER VOI DETECTION MOI CUA FRAME HIEN TAI
    # -------------------------------------------------------------------
    def update(self, body_boxes: List[BoxType]) -> Dict[int, TrackState]:
        """
        Args:
            body_boxes: Danh sach (x, y, w, h) tu PersonDetector.detect()
                        cua frame hien tai.
        Returns:
            Dict {track_id: TrackState} cho cac track dang active.
        """
        body_boxes = list(body_boxes)[: self.max_tracks] if body_boxes else []
        now = time.time()

        # --- Khong phat hien ai trong frame nay ---
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        if not body_boxes:
            for tid in list(self.disappeared.keys()):
                self.disappeared[tid] += 1
                if self.disappeared[tid] > self.max_disappeared:
                    self.tracks.pop(tid, None)
                    self.disappeared.pop(tid, None)
            return self.tracks

<<<<<<< HEAD
=======
        # --- Chua co track nao -> dang ky tat ca ---
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        if not self.tracks:
            for box in body_boxes:
                self._register(box)
            return self.tracks

        track_ids = list(self.tracks.keys())
        unmatched_tracks = set(track_ids)
        unmatched_boxes = set(range(len(body_boxes)))
        matches: List[Tuple[int, int]] = []

<<<<<<< HEAD
=======
        # ── Buoc 1: Khop theo IoU (uu tien, chinh xac) ──
>>>>>>> ac4abce16ed9522215379031f144774db664083f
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

<<<<<<< HEAD
=======
        # ── Buoc 2: Fallback khop theo khoang cach centroid ──
>>>>>>> ac4abce16ed9522215379031f144774db664083f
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

<<<<<<< HEAD
=======
        # ── Cap nhat cac track da khop (giu nguyen track_id + state) ──
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        for tid, bi in matches:
            trk = self.tracks[tid]
            trk.body_box = body_boxes[bi]
            trk.centroid = _centroid(body_boxes[bi])
            trk.last_seen = now
            trk.hits += 1
            self.disappeared[tid] = 0

<<<<<<< HEAD
=======
        # ── Track khong xuat hien frame nay -> tang bo dem mat dau ──
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        for tid in unmatched_tracks:
            self.disappeared[tid] = self.disappeared.get(tid, 0) + 1
            if self.disappeared[tid] > self.max_disappeared:
                self.tracks.pop(tid, None)
                self.disappeared.pop(tid, None)

<<<<<<< HEAD
=======
        # ── Box moi (nguoi moi buoc vao khung hinh) -> track_id moi ──
>>>>>>> ac4abce16ed9522215379031f144774db664083f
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

<<<<<<< HEAD
    def find_track_for_point(self, point: Tuple[float, float]) -> Optional[TrackState]:
=======
    # -------------------------------------------------------------------
    # SPATIAL FUSION — GAN QR / KHUON MAT / TRANG PHUC VAO DUNG TRACK_ID
    # -------------------------------------------------------------------
    def find_track_for_point(self, point: Tuple[float, float]) -> Optional[TrackState]:
        """Tra ve track co body_box chua diem cho truoc va co centroid
        gan diem do nhat (xu ly truong hop nhieu box giao nhau)."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        best, best_d = None, float("inf")
        for trk in self.tracks.values():
            if _point_in_box(point, trk.body_box):
                d = _dist(point, trk.centroid)
                if d < best_d:
                    best, best_d = trk, d
        return best

    def find_track_for_face(self, face_location) -> Optional[TrackState]:
<<<<<<< HEAD
=======
        """
        face_location: (top, right, bottom, left) — dung dinh dang tra ve
        boi face_engine.FaceEngine.detect_locations()/recognize().

        Gan khuon mat vao dung track_id dua theo toa do tam khuon mat co
        nam trong body_box cua track hay khong (thay vi "nguoi nhan dien
        gan nhat" — cach cu de gan nham khi 2 hoc sinh dung sat nhau).
        """
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        top, right, bottom, left = face_location
        cx, cy = (left + right) / 2.0, (top + bottom) / 2.0
        return self.find_track_for_point((cx, cy))

    def find_track_for_qr(self, qr_rect) -> Optional[TrackState]:
<<<<<<< HEAD
=======
        """
        qr_rect: pyzbar `Rect(left, top, width, height)` hoac tuple
        (x, y, w, h).

        Gan ma QR vua quet duoc vao track_id GAN NHAT theo khong gian:
        uu tien track co body_box chua tam ma QR; neu khong co track nao
        chua tam QR (VD hoc sinh gio the ra xa than nguoi / goc camera
        lech), fallback sang track co centroid gan tam QR nhat.
        """
>>>>>>> ac4abce16ed9522215379031f144774db664083f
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

<<<<<<< HEAD
    @staticmethod
    def link_face(track: TrackState, student_id: Optional[str],
                  name: Optional[str], location) -> None:
=======
    # -------------------------------------------------------------------
    # CAP NHAT TRANG THAI DOC LAP CUA 1 TRACK
    # -------------------------------------------------------------------
    @staticmethod
    def link_face(track: TrackState, student_id: Optional[str],
                  name: Optional[str], location) -> None:
        """Gan ket qua nhan dien khuon mat vao track (theo toa do bbox)."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        track.face_location = location
        if student_id:
            track.student_id = student_id
            track.name = name
            track.face_matched = True
            track.is_stranger = False
        else:
<<<<<<< HEAD
=======
            # Khong khop ai trong danh sach -> nguoi la, van cap nhat vi tri
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            track.face_matched = False
            track.is_stranger = True
        track.status_time = time.time()

    @staticmethod
    def link_qr(track: TrackState, student_id: str, name: str) -> None:
<<<<<<< HEAD
        track.qr_scanned = True
=======
        """Gan ma QR vua quet duoc vao track (theo toa do gan nhat)."""
        track.qr_scanned = True
        # Chi ghi de danh tinh neu track chua co danh tinh tu khuon mat,
        # tranh QR cua nguoi dung canh ben ghi de len danh tinh da xac
        # thuc bang khuon mat cua track nay.
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        if not track.face_matched:
            track.student_id = student_id
            track.name = name
        track.status_time = time.time()

    @staticmethod
    def link_uniform(track: TrackState, status: str) -> None:
<<<<<<< HEAD
=======
        """Gan ket qua kiem tra trang phuc (OK/FAIL/UNCLEAR/SKIP) vao track."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        track.uniform_status = status
        track.status_time = time.time()

    @staticmethod
<<<<<<< HEAD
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

=======
    def ready_for_attendance(track: TrackState) -> bool:
        """
        Dieu kien diem danh DOC LAP cho 1 track:
          - Da khop the QR      (qr_scanned)
          - Da khop khuon mat   (face_matched)
          - Danh tinh QR va mat TRUNG NHAU (khong bi gan nham nguoi khac
            do dung gan nhau trong khung hinh)
          - Chua diem danh cho lan nay (attendance_done == False)
        """
        return bool(
            track.qr_scanned and track.face_matched
            and track.student_id and not track.attendance_done
        )

    # -------------------------------------------------------------------
    # TIEN ICH
    # -------------------------------------------------------------------
>>>>>>> ac4abce16ed9522215379031f144774db664083f
    def get_active_tracks(self) -> List[TrackState]:
        return list(self.tracks.values())

    def get_track(self, track_id: int) -> Optional[TrackState]:
        return self.tracks.get(track_id)

    def count(self) -> int:
        return len(self.tracks)

    def draw_tracks(self, frame, color: Tuple[int, int, int] = (255, 210, 0)):
<<<<<<< HEAD
=======
        """Ve khung + track_id + danh tinh (neu co) len frame — dung debug/HUD."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        import cv2
        for trk in self.tracks.values():
            x, y, w, h = trk.body_box
            box_color = color
<<<<<<< HEAD
            if trk.is_spoof:
                box_color = (0, 0, 255)
            elif trk.is_stranger:
=======
            if trk.is_stranger:
>>>>>>> ac4abce16ed9522215379031f144774db664083f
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
<<<<<<< HEAD
            if trk.spoof_status and trk.is_spoof:
                flags.append(trk.spoof_status)
=======
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            if flags:
                label += " [" + "/".join(flags) + "]"
            cv2.putText(frame, label, (x, max(12, y - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, box_color, 1)
        return frame
