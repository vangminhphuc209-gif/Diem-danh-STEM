"""
app/services/remote_frame_store.py — Kho khung hình trực tiếp của trạm camera ở xa (remote station)

Trạm camera đặt ở trường (edge/supervisor.py chế độ "remote") không có cổng MJPEG trên
máy chủ, nên nó chủ động POST từng khung JPEG lên /cameras/{id}/frame. Kho này giữ khung
mới nhất trong bộ nhớ theo (school_id, camera_id) để live-stream / snapshot / live-ws phát lại.

Lưu ý: dữ liệu nằm trong RAM của tiến trình -> backend phải chạy 1 tiến trình (run.py / start.bat).
"""
import asyncio
import threading
import time
from typing import AsyncGenerator, Dict, Optional, Tuple

# Khung cũ hơn ngưỡng này coi như trạm đã ngừng đẩy (mất mạng / tắt máy)
FRESH_SECONDS = 15.0
# Kích thước tối đa 1 khung JPEG nhận từ trạm
MAX_FRAME_BYTES = 1_000_000
# FPS trạm nên đẩy khi đang có người xem / khi không có ai xem
VIEWING_FPS = 8
IDLE_FPS = 1
# Snapshot được coi là "đang xem" trong khoảng này (Dashboard thường poll snapshot)
VIEWER_HOLD_SECONDS = 10.0

_Key = Tuple[int, int]


class _Slot:
    __slots__ = ("data", "ts", "seq", "viewers", "last_view_ts")

    def __init__(self):
        self.data: bytes = b""
        self.ts: float = 0.0
        self.seq: int = 0
        self.viewers: int = 0
        self.last_view_ts: float = 0.0


class RemoteFrameStore:
    _slots: Dict[_Key, _Slot] = {}
    _lock = threading.Lock()

    @classmethod
    def _slot(cls, school_id: int, camera_id: int) -> _Slot:
        key = (int(school_id), int(camera_id))
        with cls._lock:
            slot = cls._slots.get(key)
            if slot is None:
                slot = cls._slots[key] = _Slot()
            return slot

    @classmethod
    def put(cls, school_id: int, camera_id: int, data: bytes) -> int:
        """Lưu khung mới nhất; trả về FPS mà trạm nên đẩy tiếp."""
        slot = cls._slot(school_id, camera_id)
        with cls._lock:
            slot.data = data
            slot.ts = time.time()
            slot.seq += 1
        return cls.wanted_fps(school_id, camera_id)

    @classmethod
    def wanted_fps(cls, school_id: int, camera_id: int) -> int:
        slot = cls._slot(school_id, camera_id)
        watching = slot.viewers > 0 or (time.time() - slot.last_view_ts) < VIEWER_HOLD_SECONDS
        return VIEWING_FPS if watching else IDLE_FPS

    @classmethod
    def latest(cls, school_id: int, camera_id: int, mark_view: bool = False) -> Optional[bytes]:
        """Khung mới nhất nếu còn tươi, ngược lại None."""
        slot = cls._slot(school_id, camera_id)
        with cls._lock:
            if mark_view:
                slot.last_view_ts = time.time()
            if slot.data and (time.time() - slot.ts) <= FRESH_SECONDS:
                return slot.data
        return None

    @classmethod
    def has_fresh(cls, school_id: int, camera_id: int) -> bool:
        return cls.latest(school_id, camera_id) is not None

    @classmethod
    def clear(cls):
        with cls._lock:
            cls._slots.clear()

    @classmethod
    async def iter_frames(cls, school_id: int, camera_id: int,
                          poll_interval: float = 0.05) -> AsyncGenerator[bytes, None]:
        """Sinh từng khung JPEG mới cho tới khi trạm ngừng đẩy quá FRESH_SECONDS."""
        slot = cls._slot(school_id, camera_id)
        with cls._lock:
            slot.viewers += 1
            slot.last_view_ts = time.time()
        last_seq = -1
        try:
            while True:
                with cls._lock:
                    seq, data, ts = slot.seq, slot.data, slot.ts
                if not data or (time.time() - ts) > FRESH_SECONDS:
                    return
                if seq != last_seq:
                    last_seq = seq
                    yield data
                await asyncio.sleep(poll_interval)
        finally:
            with cls._lock:
                slot.viewers = max(0, slot.viewers - 1)
                slot.last_view_ts = time.time()

    @classmethod
    async def mjpeg_generator(cls, school_id: int, camera_id: int) -> AsyncGenerator[bytes, None]:
        async for jpg in cls.iter_frames(school_id, camera_id):
            yield (
                b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n"
            )
