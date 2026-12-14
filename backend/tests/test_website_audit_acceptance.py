"""
tests/test_website_audit_acceptance.py — Black-box acceptance tests for SPEC.md Section 5 & Section 7.
"""
import asyncio
import re
import time
import uuid
from datetime import date, datetime, timedelta
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi import HTTPException

from app.core.security import create_access_token, generate_salt, hash_password
from app.database import get_db


def _parse_any_timestamp(val: str) -> datetime:
    """Verify notification createdAt is parseable as ISO-8601 (or valid datetime)."""
    assert isinstance(val, str) and val.strip(), f"Missing/empty timestamp: {val!r}"
    norm = val.strip()
    if norm.endswith("Z"):
        norm = norm[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(norm)
    except ValueError:
        # Reject unparseable formats like "%H:%M %d/%m/%Y" unless explicitly ISO
        pytest.fail(f"Timestamp is not JS/ISO-8601 parseable: {val!r}")


# ---------------------------------------------------------------------------
# 1. Auth: POST /api/v1/auth/register returns refresh_token + refresh works
# ---------------------------------------------------------------------------

def test_register_returns_refresh_token_and_rotates(client):
    uid = uuid.uuid4().hex[:8]
    username = f"par_acc_{uid}"
    phone = f"094{int(uuid.uuid4().int % 10000000):07d}"

    res = client.post("/api/v1/auth/register", json={
        "school_id": 1,
        "username": username,
        "password": "Password123!",
        "full_name": f"Phụ Huynh Acceptance {uid}",
        "phone": phone,
        "role": "PARENT",
    })
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["status"] == "success"
    assert isinstance(data.get("access_token"), str) and data["access_token"]
    assert isinstance(data.get("refresh_token"), str) and data["refresh_token"]

    old_refresh = data["refresh_token"]

    # Refresh must succeed and rotate refresh_token
    res_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert res_ref.status_code == 200, res_ref.text
    ref_data = res_ref.json()
    assert isinstance(ref_data.get("access_token"), str) and ref_data["access_token"]
    assert isinstance(ref_data.get("refresh_token"), str) and ref_data["refresh_token"]
    assert ref_data["refresh_token"] != old_refresh

    # New access token must authenticate /api/v1/auth/me
    res_me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {ref_data['access_token']}"},
    )
    assert res_me.status_code == 200, res_me.text
    assert res_me.json()["user"]["username"] == username

    # Reusing the rotated-out old refresh token must fail
    res_reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert res_reuse.status_code in (401, 403), res_reuse.text


# ---------------------------------------------------------------------------
# 2. Honor Board: exact schema, parity & fast execution (no N+1 explosion)
# ---------------------------------------------------------------------------

def test_honor_board_schema_parity_and_performance(client):
    school_id = 8891
    conn = get_db()
    uid = uuid.uuid4().hex[:6]
    try:
        conn.execute("DELETE FROM attendance_logs WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM discipline_scores WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM students WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM classes WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM users WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM schools WHERE id=?", (school_id,))

        conn.execute(
            "INSERT INTO schools (id, school_code, name, province_city, status) VALUES (?, ?, ?, 'Hà Nội', 'ACTIVE')",
            (school_id, f"honor-test-{uid}", "THPT Honor Test"),
        )

        class_ids = []
        for cname in ("10A1", "10A2"):
            cur = conn.execute(
                "INSERT INTO classes (school_id, name, grade_level, academic_year, is_active) VALUES (?, ?, 10, '2025-2026', 1)",
                (school_id, cname),
            )
            class_ids.append(cur.lastrowid)

        salt = generate_salt()
        pw = hash_password("Student@123", salt)
        cur_u = conn.execute(
            """
            INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, login_approved)
            VALUES (?, ?, ?, ?, 'Học Sinh Honor 1', 'STUDENT', 'ACTIVE', 1)
            """,
            (school_id, f"honor_stu_{uid}", pw, salt),
        )
        stu_user_id = cur_u.lastrowid

        today = date.today()
        student_ids = []
        for idx in range(30):
            cid = class_ids[idx % 2]
            u_link = stu_user_id if idx == 0 else None
            cur_s = conn.execute(
                """
                INSERT INTO students (user_id, school_id, class_id, student_code, full_name, current_points, is_active)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (u_link, school_id, cid, f"HS88-{idx:03d}", f"Student {idx}", 100 + idx),
            )
            student_ids.append(cur_s.lastrowid)

        # Student 0: 5 consecutive clean days ending today -> streak == 5
        # Student 1: 6 days with a uniform VIOLATION 2 days ago -> streak == 2
        # Remaining students: 15 days of logs to exercise scale without N+1 slowdown
        logs = []
        for idx, sid in enumerate(student_ids):
            days_count = 5 if idx == 0 else (6 if idx == 1 else 15)
            for d in range(days_count):
                day_str = (today - timedelta(days=d)).isoformat()
                uniform = "VIOLATION" if (idx == 1 and d == 2) else "OK"
                logs.append((sid, school_id, f"{day_str} 07:05:00", day_str, "ON_TIME", uniform))

        conn.executemany(
            """
            INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, status, uniform_status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            logs,
        )
        conn.commit()
    finally:
        conn.close()

    try:
        # Anonymous check + timing
        t0 = time.perf_counter()
        res = client.get(f"/api/v1/s/{school_id}/honor")
        elapsed = time.perf_counter() - t0
        assert res.status_code == 200, res.text
        assert elapsed < 1.5, f"Honor endpoint too slow ({elapsed:.3f}s), suspected N+1 regression"

        body = res.json()
        assert body["status"] == "success"
        data = body["data"]
        assert set(["my_streak", "streak_leaders", "points_leaders", "class_rankings"]).issubset(data.keys())
        assert data["my_streak"] is None
        assert len(data["streak_leaders"]) > 0
        assert len(data["points_leaders"]) > 0
        assert len(data["class_rankings"]) == 2

        # Authenticated STUDENT check for my_streak
        stu_token = create_access_token({
            "sub": str(stu_user_id),
            "user_id": stu_user_id,
            "school_id": school_id,
            "role": "STUDENT",
        })
        t1 = time.perf_counter()
        res_stu = client.get(
            f"/api/v1/s/{school_id}/honor",
            headers={"Authorization": f"Bearer {stu_token}"},
        )
        elapsed_stu = time.perf_counter() - t1
        assert res_stu.status_code == 200, res_stu.text
        assert elapsed_stu < 1.5, f"Authenticated honor endpoint too slow ({elapsed_stu:.3f}s)"

        stu_data = res_stu.json()["data"]
        assert isinstance(stu_data["my_streak"], dict)
        streak_val = stu_data["my_streak"].get("streak", stu_data["my_streak"].get("current_streak"))
        assert streak_val == 5, f"Expected 5-day clean streak, got {stu_data['my_streak']}"

        # Verify broken-streak student did not get full 6 days
        stu1_entries = [x for x in stu_data["streak_leaders"] if x.get("student_code") == "HS88-001"]
        if stu1_entries:
            s1_streak = stu1_entries[0].get("streak", stu1_entries[0].get("current_streak"))
            assert s1_streak == 2, f"Expected violation to break streak at 2, got {stu1_entries[0]}"
    finally:
        conn = get_db()
        try:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("DELETE FROM attendance_logs WHERE school_id=?", (school_id,))
            conn.execute("DELETE FROM discipline_scores WHERE school_id=?", (school_id,))
            conn.execute("DELETE FROM students WHERE school_id=?", (school_id,))
            conn.execute("DELETE FROM classes WHERE school_id=?", (school_id,))
            conn.execute("DELETE FROM users WHERE school_id=?", (school_id,))
            conn.execute("DELETE FROM schools WHERE id=?", (school_id,))
            conn.commit()
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# 3. Notifications: composite string IDs, read persistence, read-all, roles
# ---------------------------------------------------------------------------

def test_notifications_composite_id_persistence_read_all_and_roles(client, auth_header):
    uid = uuid.uuid4().hex[:6]
    conn = get_db()
    stu_user_id = None
    par_user_id = None
    stu_id = None
    cam_id = 8851
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO camera_stations
                (id, school_id, camera_num, name, location, stream_type, stream_url, secret_key, status)
            VALUES (?, 1, 88, 'Cam Notif Test', 'Sân trường', 'WEBCAM', '0', 'sec-notif-8851', 'ONLINE')
            """,
            (cam_id,),
        )
        salt = generate_salt()
        pw = hash_password("NotifPass@123", salt)

        cur_su = conn.execute(
            """
            INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, login_approved)
            VALUES (1, ?, ?, ?, 'Học Sinh Notif', 'STUDENT', 'ACTIVE', 1)
            """,
            (f"stu_notif_{uid}", pw, salt),
        )
        stu_user_id = cur_su.lastrowid

        cur_pu = conn.execute(
            """
            INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, login_approved)
            VALUES (1, ?, ?, ?, 'Phụ Huynh Notif', 'PARENT', 'ACTIVE', 1)
            """,
            (f"par_notif_{uid}", pw, salt),
        )
        par_user_id = cur_pu.lastrowid

        cur_s = conn.execute(
            """
            INSERT INTO students (user_id, school_id, student_code, full_name, is_active)
            VALUES (?, 1, ?, 'Học Sinh Notif', 1)
            """,
            (stu_user_id, f"HSNF-{uid}"),
        )
        stu_id = cur_s.lastrowid

        conn.execute(
            """
            INSERT INTO parent_student_links (parent_user_id, student_id, school_id, relation_name, verified_status)
            VALUES (?, ?, 1, 'Phụ huynh', 'VERIFIED')
            """,
            (par_user_id, stu_id),
        )
        today_str = date.today().isoformat()
        conn.execute(
            """
            INSERT INTO attendance_logs (student_id, school_id, timestamp, date_only, status, uniform_status)
            VALUES (?, 1, ?, ?, 'LATE', 'VIOLATION')
            """,
            (stu_id, f"{today_str} 07:35:00", today_str),
        )
        conn.commit()
    finally:
        conn.close()

    try:
        # Generate a real composite security notification (e.g., "sec_<id>") via public camera endpoint
        res_occ = client.post(
            f"/api/v1/s/1/cameras/{cam_id}/test-occlusion-alert",
            headers=auth_header,
        )
        assert res_occ.status_code == 200, res_occ.text

        # Admin fetches notifications
        res_list = client.get("/api/v1/notifications", headers=auth_header)
        assert res_list.status_code == 200, res_list.text
        body = res_list.json()
        assert body["status"] == "success"
        items = body["data"]
        assert isinstance(items, list) and len(items) > 0

        for item in items:
            if "createdAt" in item and item["createdAt"] is not None:
                _parse_any_timestamp(item["createdAt"])

        # Explicit composite string ID must return 200 (never 422)
        res_sec12 = client.put("/api/v1/notifications/sec_12/read", headers=auth_header)
        assert res_sec12.status_code == 200, res_sec12.text
        assert res_sec12.json()["status"] == "success"

        # Pick a composite/unread item from feed, mark read, and verify persistence
        target = next((n for n in items if not n.get("isRead")), items[0])
        target_id = str(target["id"])
        res_read = client.put(f"/api/v1/notifications/{target_id}/read", headers=auth_header)
        assert res_read.status_code == 200, res_read.text

        res_after = client.get("/api/v1/notifications", headers=auth_header)
        assert res_after.status_code == 200
        matched = [n for n in res_after.json()["data"] if str(n["id"]) == target_id]
        assert matched and matched[0]["isRead"] is True, f"Read status did not persist for {target_id}: {matched}"

        # Mark all read and verify persistence
        res_all = client.put("/api/v1/notifications/read-all", headers=auth_header)
        assert res_all.status_code == 200, res_all.text

        res_after_all = client.get("/api/v1/notifications", headers=auth_header)
        assert res_after_all.status_code == 200
        for item in res_after_all.json()["data"]:
            assert item["isRead"] is True, f"Item remained unread after read-all: {item}"

        # STUDENT and PARENT notifications should be populated and have parseable timestamps
        for role, uid_val in (("STUDENT", stu_user_id), ("PARENT", par_user_id)):
            tok = create_access_token({
                "sub": str(uid_val),
                "user_id": uid_val,
                "school_id": 1,
                "role": role,
            })
            res_role = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {tok}"})
            assert res_role.status_code == 200, res_role.text
            role_body = res_role.json()
            assert role_body["status"] == "success"
            role_items = role_body["data"]
            assert isinstance(role_items, list) and len(role_items) >= 1, (
                f"Expected populated notifications for {role} with LATE/VIOLATION attendance log"
            )
            for item in role_items:
                if "createdAt" in item and item["createdAt"] is not None:
                    _parse_any_timestamp(item["createdAt"])
    finally:
        conn = get_db()
        try:
            conn.execute("PRAGMA foreign_keys = OFF")
            if stu_id:
                conn.execute("DELETE FROM attendance_logs WHERE student_id=?", (stu_id,))
                conn.execute("DELETE FROM parent_student_links WHERE student_id=?", (stu_id,))
                conn.execute("DELETE FROM students WHERE id=?", (stu_id,))
            if stu_user_id:
                conn.execute("DELETE FROM users WHERE id=?", (stu_user_id,))
            if par_user_id:
                conn.execute("DELETE FROM users WHERE id=?", (par_user_id,))
            conn.execute("DELETE FROM camera_stations WHERE id=?", (cam_id,))
            conn.commit()
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# 4. WebSocket: _connections cleanup on disconnect and unexpected error
# ---------------------------------------------------------------------------

def test_websocket_live_cleans_up_connections_on_disconnect_and_error(client, admin_token):
    from app.routers import websocket as ws_router

    school_id = 1
    before_count = len(ws_router._connections.get(school_id, []))

    with client.websocket_connect(f"/ws/{school_id}/live?token={admin_token}") as ws:
        assert len(ws_router._connections.get(school_id, [])) == before_count + 1
        ws.send_text("ping")

    # After normal disconnect, connection must be removed from _connections
    assert len(ws_router._connections.get(school_id, [])) == before_count

    # Unexpected exception in receive_text must still clean up _connections via finally
    err_school_id = 9897

    class _BoomWebSocket:
        def __init__(self):
            self.client = MagicMock()
            self.client.host = "127.0.0.1"
            self.accepted = False
            self.closed = False

        async def accept(self):
            self.accepted = True

        async def receive_text(self):
            raise RuntimeError("simulated transport failure")

        async def send_text(self, _data):
            pass

        async def send_json(self, _data):
            pass

        async def close(self, code=1000, reason=""):
            self.closed = True

    fake_ws = _BoomWebSocket()
    asyncio.run(ws_router.websocket_live(fake_ws, err_school_id, token=admin_token))
    assert len(ws_router._connections.get(err_school_id, [])) == 0


# ---------------------------------------------------------------------------
# 5. camera_stream_service: non-200 handling and MAX_FRAME_BUFFER cap
# ---------------------------------------------------------------------------

def test_camera_stream_service_non_200_and_buffer_cap(monkeypatch):
    from app.services import camera_stream_service as css
    svc = css.CameraStreamService

    assert hasattr(css, "MAX_FRAME_BUFFER")
    assert isinstance(css.MAX_FRAME_BUFFER, int)
    assert 0 < css.MAX_FRAME_BUFFER <= 16 * 1024 * 1024

    class _FakeResp:
        def __init__(self, status_code, chunks=None, content=b""):
            self.status_code = status_code
            self._chunks = chunks or []
            self.content = content

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def aiter_raw(self, chunk_size=4096):
            for ch in self._chunks:
                yield ch

    class _FakeClient:
        def __init__(self, resp):
            self._resp = resp

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def aclose(self):
            return None

        async def get(self, url, **kwargs):
            return self._resp

        def stream(self, method, url, **kwargs):
            return self._resp

    # 5a. fetch_camera_snapshot non-200 must raise HTTPException >= 400 (never empty 200 payload)
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: _FakeClient(_FakeResp(502, content=b"Bad Gateway")))

    async def _run_snapshot():
        with pytest.raises(HTTPException) as exc_info:
            await svc.fetch_camera_snapshot(9999)
        assert exc_info.value.status_code >= 400

    asyncio.run(_run_snapshot())

    # 5b. mjpeg_stream_generator non-200 must finish cleanly without yielding bogus frames
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: _FakeClient(_FakeResp(503)))

    async def _collect_mjpeg():
        frames = []
        async for frame in svc.mjpeg_stream_generator(9999):
            frames.append(frame)
        return frames

    assert asyncio.run(_collect_mjpeg()) == []

    # 5c. fetch_camera_snapshot with endless non-JPEG garbage exceeding MAX_FRAME_BUFFER must abort with 502/503
    monkeypatch.setattr(css, "MAX_FRAME_BUFFER", 1024)
    garbage_chunks = [b"X" * 512 for _ in range(10)]
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: _FakeClient(_FakeResp(200, chunks=garbage_chunks)))

    async def _run_over_buffer_snapshot():
        # Note: /snapshot returns 200 if res.status_code==200, so make /snapshot return 404 to exercise /stream buffer cap
        class _MixedClient(_FakeClient):
            async def get(self, url, **kwargs):
                return _FakeResp(404)

        monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: _MixedClient(_FakeResp(200, chunks=garbage_chunks)))
        with pytest.raises(HTTPException) as exc_info:
            await svc.fetch_camera_snapshot(9999)
        assert exc_info.value.status_code >= 400

    asyncio.run(_run_over_buffer_snapshot())

    # 5d. proxy_camera_websocket non-200 & over-buffer must exit cleanly without sending corrupt data
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: _FakeClient(_FakeResp(502)))

    class _DummyWS:
        def __init__(self):
            self.accepted = False
            self.sent = []
            self.closed = False

        async def accept(self):
            self.accepted = True

        async def send_bytes(self, data):
            self.sent.append(data)

        async def close(self, code=1000, reason=""):
            self.closed = True

    dummy_ws = _DummyWS()
    asyncio.run(svc.proxy_camera_websocket(dummy_ws, 1, 1))
    assert dummy_ws.accepted is True
    assert dummy_ws.sent == []

    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: _FakeClient(_FakeResp(200, chunks=garbage_chunks)))
    dummy_ws2 = _DummyWS()
    asyncio.run(svc.proxy_camera_websocket(dummy_ws2, 1, 1))
    assert dummy_ws2.sent == []


# ---------------------------------------------------------------------------
# 6. Static & SPA endpoints served by FastAPI with HTTP 200
# ---------------------------------------------------------------------------

def test_fastapi_static_and_pwa_routes_return_200(client):
    for path in (
        "/app/index.html",
        "/config.js",
        "/sw.js",
        "/manifest.webmanifest",
        "/assets/js/biometric-scanner.js",
        "/assets/css/biometric-scanner.css",
    ):
        res = client.get(path)
        assert res.status_code == 200, f"{path} returned {res.status_code}"

    root_res = client.get("/")
    assert root_res.status_code == 200
    ctype = root_res.headers.get("content-type", "")
    if "text/html" in ctype:
        asset_urls = set(re.findall(r'(?:src|href)=["\'](/assets/[^"\'?#]+)', root_res.text))
        for asset_url in asset_urls:
            a_res = client.get(asset_url)
            assert a_res.status_code == 200, f"Referenced asset {asset_url} in / returned {a_res.status_code}"
