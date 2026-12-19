"""
tests/test_webrtc_relay.py — Chuyển tiếp bắt tay WebRTC (luồng RAW) giữa Dashboard và trạm camera ở trường
"""
import threading

import pytest

from app.database import get_db
from app.services import webrtc_relay
from app.services.remote_frame_store import RemoteFrameStore
from app.services.webrtc_relay import WebRtcRelay

SCHOOL_ID = 1
CAM_ID = 7702
SECRET = "remote-cam-secret-7702-xyz"
BASE = f"/api/v1/s/{SCHOOL_ID}/cameras/{CAM_ID}"
OFFER = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\nm=video 9 UDP/TLS/RTP/SAVPF 96\r\n"
ANSWER = "v=0\r\no=go2rtc 3 4 IN IP4 192.168.1.8\r\ns=-\r\nm=video 8555 UDP/TLS/RTP/SAVPF 96\r\n"
STATION = {"X-Camera-Secret": SECRET}


@pytest.fixture(autouse=True)
def remote_camera(monkeypatch):
    conn = get_db()
    try:
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (1, 'thpt-test', 'THPT Test', 'ACTIVE')")
        conn.execute("""
            INSERT OR REPLACE INTO camera_stations (id, school_id, camera_num, name, location, stream_type, stream_url, secret_key, status)
            VALUES (?, ?, 8, 'Camera RAW', 'Cổng', 'RTSP', 'rtsp://x', ?, 'ONLINE')
        """, (CAM_ID, SCHOOL_ID, SECRET))
        conn.commit()
    finally:
        conn.close()
    monkeypatch.setattr(webrtc_relay, "POLL_WAIT_SECONDS", 0.3)
    monkeypatch.setattr(webrtc_relay, "ANSWER_TIMEOUT_SECONDS", 3.0)
    WebRtcRelay.clear()
    RemoteFrameStore.clear()
    yield
    WebRtcRelay.clear()
    RemoteFrameStore.clear()


def _offer(client, auth_header, stream_type="raw"):
    return client.post(f"{BASE}/webrtc?stream_type={stream_type}", content=OFFER,
                       headers={**auth_header, "Content-Type": "application/sdp"})


def test_station_endpoints_require_secret(client):
    assert client.get(f"{BASE}/webrtc/pending").status_code == 401
    assert client.get(f"{BASE}/webrtc/pending", headers={"X-Camera-Secret": "sai"}).status_code == 403
    assert client.post(f"{BASE}/webrtc/answer", json={"id": "x", "sdp": ANSWER},
                       headers={"X-Camera-Secret": "sai"}).status_code == 403
    assert not WebRtcRelay.station_online(SCHOOL_ID, CAM_ID)


def test_pending_returns_204_when_nobody_watching(client):
    res = client.get(f"{BASE}/webrtc/pending", headers=STATION)
    assert res.status_code == 204
    assert WebRtcRelay.station_online(SCHOOL_ID, CAM_ID)


def test_offer_requires_viewer_auth(client):
    res = client.post(f"{BASE}/webrtc?stream_type=raw", content=OFFER,
                      headers={"Content-Type": "application/sdp"})
    assert res.status_code == 401


def test_full_relay_flow_returns_station_answer(client, auth_header):
    client.get(f"{BASE}/webrtc/pending", headers=STATION)   # trạm đã online

    result = {}
    viewer = threading.Thread(target=lambda: result.setdefault("res", _offer(client, auth_header)))
    viewer.start()

    offer = None
    for _ in range(20):
        res = client.get(f"{BASE}/webrtc/pending", headers=STATION)
        if res.status_code == 200:
            offer = res.json()
            break
    assert offer and offer["stream_type"] == "raw" and offer["sdp"] == OFFER

    ack = client.post(f"{BASE}/webrtc/answer", json={"id": offer["id"], "sdp": ANSWER}, headers=STATION)
    assert ack.status_code == 200
    viewer.join(timeout=5)

    res = result["res"]
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/sdp")
    assert res.text == ANSWER

    # Gửi lại answer cho offer đã xong -> 410
    again = client.post(f"{BASE}/webrtc/answer", json={"id": offer["id"], "sdp": ANSWER}, headers=STATION)
    assert again.status_code == 410


def test_station_error_returns_502(client, auth_header):
    client.get(f"{BASE}/webrtc/pending", headers=STATION)
    result = {}
    viewer = threading.Thread(target=lambda: result.setdefault("res", _offer(client, auth_header)))
    viewer.start()
    offer = None
    for _ in range(20):
        res = client.get(f"{BASE}/webrtc/pending", headers=STATION)
        if res.status_code == 200:
            offer = res.json()
            break
    assert offer
    client.post(f"{BASE}/webrtc/answer", json={"id": offer["id"], "error": "rtsp refused"}, headers=STATION)
    viewer.join(timeout=5)
    assert result["res"].status_code == 502


def test_station_silent_returns_504(client, auth_header, monkeypatch):
    monkeypatch.setattr(webrtc_relay, "ANSWER_TIMEOUT_SECONDS", 0.3)
    client.get(f"{BASE}/webrtc/pending", headers=STATION)
    assert _offer(client, auth_header).status_code == 504


def test_remote_station_without_relay_falls_back_404(client, auth_header):
    # Trạm đang đẩy ảnh nhưng chưa có kênh RAW (bản cũ / chưa chạy go2rtc) -> Dashboard về live-ws
    RemoteFrameStore.put(SCHOOL_ID, CAM_ID, b"\xff\xd8fake\xff\xd9")
    assert _offer(client, auth_header).status_code == 404


def test_remote_station_ai_stream_is_not_relayed(client, auth_header):
    client.get(f"{BASE}/webrtc/pending", headers=STATION)
    assert _offer(client, auth_header, stream_type="ai").status_code == 404


def test_oversize_offer_rejected(client, auth_header):
    big = "v=0\r\n" + "a=x\r\n" * (webrtc_relay.MAX_SDP_BYTES // 4)
    res = client.post(f"{BASE}/webrtc?stream_type=raw", content=big,
                      headers={**auth_header, "Content-Type": "application/sdp"})
    assert res.status_code == 413
