"""
tests/test_remote_camera_frames.py — Trạm camera ở xa đẩy khung JPEG lên máy chủ để xem trực tiếp
"""
import asyncio
import logging

import pytest

from app.database import get_db
from app.services import remote_frame_store
from app.services.remote_frame_store import RemoteFrameStore

SCHOOL_ID = 1
CAM_ID = 7701
SECRET = "remote-cam-secret-7701-xyz"
FRAME_URL = f"/api/v1/s/{SCHOOL_ID}/cameras/{CAM_ID}/frame"
JPEG = b"\xff\xd8\xff\xe0" + b"fake-jpeg-body" * 20 + b"\xff\xd9"


@pytest.fixture(autouse=True)
def remote_camera():
    conn = get_db()
    try:
        conn.execute("INSERT OR IGNORE INTO schools (id, school_code, name, status) VALUES (1, 'thpt-test', 'THPT Test', 'ACTIVE')")
        conn.execute("""
            INSERT OR REPLACE INTO camera_stations (id, school_id, camera_num, name, location, stream_type, stream_url, secret_key, status)
            VALUES (?, ?, 9, 'Camera Trường Xa', 'Cổng', 'RTSP', 'rtsp://x', ?, 'ONLINE')
        """, (CAM_ID, SCHOOL_ID, SECRET))
        conn.commit()
    finally:
        conn.close()
    RemoteFrameStore.clear()
    yield
    RemoteFrameStore.clear()


def _push(client, data=JPEG, secret=SECRET, url=FRAME_URL):
    headers = {"Content-Type": "image/jpeg"}
    if secret is not None:
        headers["X-Camera-Secret"] = secret
    return client.post(url, content=data, headers=headers)


def test_push_frame_requires_valid_secret(client):
    assert _push(client, secret=None).status_code == 401
    assert _push(client, secret="wrong").status_code == 403
    assert _push(client, url=f"/api/v1/s/{SCHOOL_ID}/cameras/999999/frame").status_code == 404
    assert RemoteFrameStore.latest(SCHOOL_ID, CAM_ID) is None


def test_push_frame_rejects_non_jpeg_and_oversize(client, monkeypatch):
    assert _push(client, data=b"not a jpeg").status_code == 400
    big = b"\xff\xd8" + b"0" * (remote_frame_store.MAX_FRAME_BYTES + 10)
    assert _push(client, data=big).status_code == 413
    assert RemoteFrameStore.latest(SCHOOL_ID, CAM_ID) is None


def test_push_frame_then_snapshot_serves_it(client, auth_header):
    res = _push(client)
    assert res.status_code == 200
    assert res.json()["want_fps"] == remote_frame_store.IDLE_FPS

    snap = client.get(f"/api/v1/s/{SCHOOL_ID}/cameras/{CAM_ID}/snapshot", headers=auth_header)
    assert snap.status_code == 200
    assert snap.headers["content-type"] == "image/jpeg"
    assert snap.content == JPEG

    # Có người đang xem snapshot -> máy chủ yêu cầu trạm đẩy nhanh hơn
    assert _push(client).json()["want_fps"] == remote_frame_store.VIEWING_FPS


def test_snapshot_requires_viewer_auth(client):
    _push(client)
    res = client.get(f"/api/v1/s/{SCHOOL_ID}/cameras/{CAM_ID}/snapshot")
    assert res.status_code == 401


def test_live_stream_serves_remote_mjpeg(client, auth_header, monkeypatch):
    # Khung "hết tươi" sau 0.3s -> luồng MJPEG tự kết thúc để test không treo
    monkeypatch.setattr(remote_frame_store, "FRESH_SECONDS", 0.3)
    _push(client)
    res = client.get(f"/api/v1/s/{SCHOOL_ID}/cameras/{CAM_ID}/live-stream", headers=auth_header)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("multipart/x-mixed-replace")
    assert b"--frame\r\nContent-Type: image/jpeg" in res.content
    assert JPEG in res.content


def test_live_ws_serves_remote_frames(client, auth_header, monkeypatch):
    monkeypatch.setattr(remote_frame_store, "FRESH_SECONDS", 0.3)
    _push(client)
    token = auth_header["Authorization"].removeprefix("Bearer ")
    with client.websocket_connect(f"/api/v1/s/{SCHOOL_ID}/cameras/{CAM_ID}/live-ws?token={token}") as ws:
        assert ws.receive_bytes() == JPEG


def test_webrtc_skipped_for_remote_station(client, auth_header):
    _push(client)
    res = client.post(f"/api/v1/s/{SCHOOL_ID}/cameras/{CAM_ID}/webrtc", content=b"v=0", headers=auth_header)
    assert res.status_code == 404


def test_stale_frame_is_not_served(monkeypatch):
    RemoteFrameStore.put(SCHOOL_ID, CAM_ID, JPEG)
    assert RemoteFrameStore.has_fresh(SCHOOL_ID, CAM_ID)
    monkeypatch.setattr(remote_frame_store, "FRESH_SECONDS", -1)
    assert RemoteFrameStore.latest(SCHOOL_ID, CAM_ID) is None


def test_iter_frames_tracks_viewers(monkeypatch):
    monkeypatch.setattr(remote_frame_store, "FRESH_SECONDS", 0.2)
    RemoteFrameStore.put(SCHOOL_ID, CAM_ID, JPEG)

    async def consume():
        got = []
        async for jpg in RemoteFrameStore.iter_frames(SCHOOL_ID, CAM_ID, poll_interval=0.01):
            got.append(jpg)
            assert RemoteFrameStore._slot(SCHOOL_ID, CAM_ID).viewers == 1
        return got

    frames = asyncio.run(consume())
    assert frames == [JPEG]
    assert RemoteFrameStore._slot(SCHOOL_ID, CAM_ID).viewers == 0


def test_secret_not_logged(client, caplog):
    caplog.set_level(logging.DEBUG)
    _push(client)
    _push(client, secret="wrong-secret-should-not-leak")
    assert SECRET not in caplog.text
    assert "wrong-secret-should-not-leak" not in caplog.text
