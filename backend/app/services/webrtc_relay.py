"""
app/services/webrtc_relay.py — Chuyển tiếp bắt tay WebRTC (SDP) giữa trình duyệt và trạm camera ở trường

Trạm ở trường (chế độ "remote") nằm sau NAT: máy chủ không gọi vào được go2rtc của trạm.
Vì vậy trạm chủ động hỏi máy chủ (long-poll) xem có người xem nào muốn mở WebRTC không:

    Trình duyệt --POST offer--> Máy chủ ──(hàng đợi)──> Trạm (long-poll /webrtc/pending)
    Trình duyệt <--answer------ Máy chủ <──────────────  Trạm (POST /webrtc/answer, lấy từ go2rtc)

Sau bước bắt tay, video H.264 gốc đi thẳng camera -> trình duyệt bằng WebRTC, không qua máy chủ.

Lưu ý: giống RemoteFrameStore, dữ liệu nằm trong RAM của tiến trình -> backend phải chạy 1 tiến trình.
"""
import asyncio
import secrets
import time
from collections import deque
from typing import Deque, Dict, Optional, Tuple

# Trạm được coi là "có hỗ trợ RAW" nếu đã long-poll trong khoảng này
STATION_SEEN_SECONDS = 40.0
# Thời gian tối đa chờ trạm trả lời 1 offer
ANSWER_TIMEOUT_SECONDS = 8.0
# Thời gian giữ 1 long-poll của trạm khi chưa có ai xem
POLL_WAIT_SECONDS = 25.0
# Giới hạn kích thước SDP và số offer chờ trên mỗi camera
MAX_SDP_BYTES = 16_000
MAX_PENDING_PER_CAMERA = 4

_Key = Tuple[int, int]


class RelayUnavailable(Exception):
    """Trạm không chạy kênh RAW (chưa cập nhật / chưa bật go2rtc)."""


class RelayTimeout(Exception):
    """Trạm không trả lời kịp."""


class RelayFailed(Exception):
    """Trạm trả lời lỗi (go2rtc không mở được luồng camera)."""


class _Request:
    __slots__ = ("id", "stream_type", "sdp", "future", "created")

    def __init__(self, stream_type: str, sdp: str, future: asyncio.Future):
        self.id = secrets.token_urlsafe(12)
        self.stream_type = stream_type
        self.sdp = sdp
        self.future = future
        self.created = time.time()


class _Camera:
    __slots__ = ("queue", "event", "last_poll")

    def __init__(self):
        self.queue: Deque[_Request] = deque()
        self.event = asyncio.Event()
        self.last_poll = 0.0


class WebRtcRelay:
    _cams: Dict[_Key, _Camera] = {}
    _requests: Dict[str, Tuple[_Key, _Request]] = {}

    @classmethod
    def _cam(cls, school_id: int, camera_id: int) -> _Camera:
        key = (int(school_id), int(camera_id))
        cam = cls._cams.get(key)
        if cam is None:
            cam = cls._cams[key] = _Camera()
        return cam

    @classmethod
    def station_online(cls, school_id: int, camera_id: int) -> bool:
        cam = cls._cams.get((int(school_id), int(camera_id)))
        return bool(cam and (time.time() - cam.last_poll) < STATION_SEEN_SECONDS)

    # ── Phía trình duyệt ────────────────────────────────────────────────────
    @classmethod
    async def submit_offer(cls, school_id: int, camera_id: int, stream_type: str, sdp: str,
                           timeout: Optional[float] = None) -> str:
        """Đưa offer xuống trạm và chờ SDP answer. Ném RelayUnavailable / RelayTimeout / RelayFailed."""
        if not cls.station_online(school_id, camera_id):
            raise RelayUnavailable()
        key = (int(school_id), int(camera_id))
        cam = cls._cam(school_id, camera_id)
        # Bỏ các offer đã hết hạn còn nằm trong hàng đợi
        while cam.queue and cam.queue[0].future.done():
            cam.queue.popleft()
        if len(cam.queue) >= MAX_PENDING_PER_CAMERA:
            raise RelayTimeout()

        fut = asyncio.get_running_loop().create_future()
        req = _Request(stream_type, sdp, fut)
        cam.queue.append(req)
        cls._requests[req.id] = (key, req)
        cam.event.set()
        try:
            result = await asyncio.wait_for(asyncio.shield(fut), timeout or ANSWER_TIMEOUT_SECONDS)
        except asyncio.TimeoutError:
            raise RelayTimeout()
        finally:
            if not fut.done():
                fut.cancel()
            cls._requests.pop(req.id, None)
        if not result:
            raise RelayFailed()
        return result

    # ── Phía trạm camera ────────────────────────────────────────────────────
    @classmethod
    async def next_offer(cls, school_id: int, camera_id: int,
                         wait: Optional[float] = None) -> Optional[dict]:
        """Long-poll của trạm: trả offer kế tiếp, hoặc None nếu hết thời gian chờ."""
        cam = cls._cam(school_id, camera_id)
        deadline = time.time() + (wait if wait is not None else POLL_WAIT_SECONDS)
        while True:
            cam.last_poll = time.time()
            while cam.queue:
                req = cam.queue.popleft()
                if not req.future.done():
                    return {"id": req.id, "stream_type": req.stream_type, "sdp": req.sdp}
            remaining = deadline - time.time()
            if remaining <= 0:
                return None
            cam.event.clear()
            try:
                await asyncio.wait_for(cam.event.wait(), remaining)
            except asyncio.TimeoutError:
                cam.last_poll = time.time()
                return None

    @classmethod
    def deliver_answer(cls, school_id: int, camera_id: int, req_id: str, sdp: Optional[str]) -> bool:
        """Trạm gửi SDP answer (hoặc None nếu lỗi). Trả False nếu offer không còn ai chờ."""
        entry = cls._requests.get(req_id or "")
        if not entry or entry[0] != (int(school_id), int(camera_id)):
            return False
        req = entry[1]
        if req.future.done():
            return False
        req.future.set_result(sdp or None)
        return True

    @classmethod
    def clear(cls):
        cls._cams.clear()
        cls._requests.clear()
