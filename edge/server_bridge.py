# -*- coding: utf-8 -*-
"""
=============================================================
  STEM CAMERA EDGE — SERVER BRIDGE (HEARTBEAT & SYNC)
  edge/server_bridge.py
  
  Chức năng:
  - Tự động gửi Heartbeat Ping định kỳ lên Máy Chủ Trường Học
    để hiển thị trạng thái 🟢 ONLINE trên Web Dashboard.
  - Đồng bộ sự kiện điểm danh & vi phạm theo thời gian thực.
=============================================================
"""

import time
import json
import threading
import urllib.request
import urllib.error
from datetime import datetime

try:
    from config import SERVER_API_URL, SCHOOL_ID, CAMERA_ID, CAMERA_SECRET
except ImportError:
    SERVER_API_URL = "http://localhost:8000"
    SCHOOL_ID      = 1
    CAMERA_ID      = 1
    CAMERA_SECRET  = ""


class ServerBridge:
    def __init__(self, api_url=None, school_id=None, camera_id=None, secret_key=None):
        self.api_url    = (api_url or SERVER_API_URL).rstrip('/')
        self.school_id  = school_id or SCHOOL_ID
        self.camera_id  = camera_id or CAMERA_ID
        self.secret_key = secret_key or CAMERA_SECRET
        self.is_running = True
        self.is_online  = False
        self.current_stream_url = None
        self.current_stream_type = None
        self.on_config_change = None

        # Start heartbeat thread
        self.heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True, name="EdgeServerHeartbeat")
        self.heartbeat_thread.start()

    def fetch_runtime_config(self):
        """Zero-Touch Provisioning: Tự động lấy cấu hình camera (RTSP URL / Webcam) mới nhất từ Server."""
        if not self.secret_key or not self.school_id or not self.camera_id:
            return None
        url = f"{self.api_url}/api/v1/s/{self.school_id}/cameras/{self.camera_id}/runtime-config?secret_key={self.secret_key}"
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode('utf-8'))
                    self.current_stream_url = data.get("stream_url")
                    self.current_stream_type = data.get("stream_type")
                    return data
        except Exception as e:
            print(f"[SERVER BRIDGE] ⚠️ Không thể lấy runtime config từ Server: {e}")
        return None

    def _heartbeat_loop(self):
        """Send heartbeat to keep camera ONLINE on dashboard, with exponential backoff on network drop."""
        time.sleep(1) # initial short delay
        current_delay = 8.0
        MAX_DELAY = 120.0

        while self.is_running:
            if not self.secret_key or not self.school_id or not self.camera_id:
                time.sleep(5)
                continue

            url = f"{self.api_url}/api/v1/s/{self.school_id}/cameras/{self.camera_id}/ping"
            try:
                # Gửi secret_key qua JSON body thay vì query URL (H-3)
                body = json.dumps({"secret_key": self.secret_key}).encode("utf-8")
                req  = urllib.request.Request(url, data=body, method="POST")
                req.add_header("Content-Type", "application/json")
                with urllib.request.urlopen(req, timeout=4) as resp:
                    if resp.status == 200:
                        raw = resp.read().decode("utf-8")
                        data = json.loads(raw) if raw else {}
                        server_stream_url = data.get("stream_url")
                        server_stream_type = data.get("stream_type")

                        if not self.is_online:
                            self.is_online = True
                            print(f"[SERVER BRIDGE] 🟢 Đã kết nối Máy Chủ Trường #{self.school_id} (Camera #{self.camera_id}) -> ONLINE")

                        # Tự động phát hiện khi Admin đổi RTSP Link trên Web Dashboard
                        if server_stream_url and self.current_stream_url and server_stream_url != self.current_stream_url:
                            print(f"\n[SERVER BRIDGE] 🔄 PHÁT HIỆN ADMIN VỪA ĐỔI CẤU HÌNH CAMERA TRÊN WEB!")
                            print(f"               Link cũ: {self.current_stream_url}")
                            print(f"               Link mới: {server_stream_url} ({server_stream_type})")
                            self.current_stream_url = server_stream_url
                            self.current_stream_type = server_stream_type
                            if self.on_config_change:
                                try:
                                    self.on_config_change(server_stream_url, server_stream_type)
                                except Exception as _e:
                                    print(f"[SERVER BRIDGE] Lỗi gọi hook đổi cấu hình: {_e}")

                        current_delay = 8.0 # Reset backoff
            except Exception as e:
                if self.is_online:
                    self.is_online = False
                    print(f"[SERVER BRIDGE] 🔴 Mất kết nối Máy Chủ Trường ({e}) -> Đang thử lại sau {int(current_delay)}s...")
                # Exponential backoff (M-5)
                current_delay = min(current_delay * 1.5, MAX_DELAY)

            time.sleep(current_delay)


    def sync_attendance(self, student_code: str, status="ON_TIME", uniform_status="OK", spoof_status="REAL", check_type="FACE_AI", confidence_score: float = 0.95, proof_image_url=None, proof_image_base64=None, violation_reason=None, direction="IN"):
        """Push real-time attendance log to school server with direction, confidence score and violation snapshots."""
        if not self.secret_key or not self.school_id:
            return

        def _do_post():
            url = f"{self.api_url}/api/v1/s/{self.school_id}/attendance/sync"
            payload = {
                "station_secret_key": self.secret_key,
                "student_code":       student_code,
                "timestamp":          datetime.now().isoformat(),
                "direction":          direction,
                "check_type":         check_type,
                "status":             status,
                "uniform_status":     uniform_status,
                "spoof_status":       spoof_status,
                "confidence_score":   round(float(confidence_score), 4),
                "proof_image_url":    proof_image_url,
                "proof_image_base64": proof_image_base64,
                "violation_reason":   violation_reason
            }
            try:
                data = json.dumps(payload).encode('utf-8')
                req  = urllib.request.Request(url, data=data, method="POST")
                req.add_header("Content-Type", "application/json")
                with urllib.request.urlopen(req, timeout=4) as resp:
                    if resp.status == 200:
                        print(f"  [SERVER BRIDGE] ⚡ Đã đồng bộ điểm danh {student_code} [{direction}] lên Web Dashboard ({status}).")
            except Exception as e:
                print(f"  [SERVER BRIDGE] ⚠️ Không thể gửi điểm danh lên Server: {e}")

        threading.Thread(target=_do_post, daemon=True).start()


# Global Singleton instance
_bridge_instance = None

def get_server_bridge(api_url=None, school_id=None, camera_id=None, secret_key=None, force_reload=False):
    global _bridge_instance
    if _bridge_instance is None or force_reload:
        _bridge_instance = ServerBridge(api_url, school_id, camera_id, secret_key)
    return _bridge_instance
