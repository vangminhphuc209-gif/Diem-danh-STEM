#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CÀI ĐẶT TRẠM CAMERA ĐẶT Ở TRƯỜNG (chế độ từ xa)

Trạm này chạy AI nhận diện ngay trong mạng LAN của trường (cùng mạng với camera IP)
và gửi kết quả điểm danh lên máy chủ qua Internet (vd https://edusams.pro.vn).
Không cần CSDL máy chủ trên máy trạm.

Cách dùng:
    python tools/setup_school_station.py                       (hỏi từng bước)
    python tools/setup_school_station.py --server https://edusams.pro.vn --school 10 \
        --camera 1199:SECRET_KEY [--camera 1200:SECRET_KEY2]

Mã trạm (camera_id) và Secret Key lấy trên Web Dashboard > Quản lý Camera > Cấu hình trạm.
"""
import os
import sys
import json
import argparse
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

EDGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(EDGE_DIR, "data")
CONF_JSON = os.path.join(DATA_DIR, "cameras.json")
CONF_INI = os.path.join(DATA_DIR, "camera.conf")
DEFAULT_SERVER = "https://edusams.pro.vn"

sys.path.insert(0, EDGE_DIR)


def fetch_runtime_config(server, school_id, cam_id, secret):
    url = (f"{server}/api/v1/s/{school_id}/cameras/{cam_id}/runtime-config?"
           + urllib.parse.urlencode({"secret_key": secret}))
    req = urllib.request.Request(url, headers={"User-Agent": "StemEdgeSetup/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8")), None
    except urllib.error.HTTPError as e:
        msg = {403: "Secret Key không đúng", 404: "Không có trạm camera này ở trường đã nhập",
               502: "Máy chủ đang tắt (Cloudflare báo 502)", 530: "Máy chủ đang tắt (Cloudflare báo 530)"}
        return None, msg.get(e.code, f"Máy chủ trả lỗi HTTP {e.code}")
    except Exception as e:
        return None, f"Không kết nối được máy chủ: {e}"


def ask(prompt, default=None):
    suffix = f" [{default}]" if default else ""
    val = input(f"{prompt}{suffix}: ").strip()
    return val or (default or "")


def write_camera_conf(server, cam):
    lines = [
        "# camera.conf — Trạm camera đặt ở trường (sinh bởi setup_school_station.py)",
        "[camera]",
        f"school_id       = {cam['school_id']}",
        f"camera_id       = {cam['id']}",
        f"camera_name     = {cam['name']}",
        f"stream_type     = {cam['stream_type']}",
        f"stream_url      = {cam['stream_url']}",
        f"secret_key      = {cam['secret_key']}",
        f"server_url      = {server}",
        f"uniform_check   = {'true' if cam['uniform_check'] else 'false'}",
        "occlusion_check = true",
        "",
    ]
    with open(CONF_INI, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description="Cài đặt trạm camera đặt ở trường")
    ap.add_argument("--server", help=f"Địa chỉ máy chủ (mặc định {DEFAULT_SERVER})")
    ap.add_argument("--school", type=int, help="Mã trường (school_id)")
    ap.add_argument("--camera", action="append", default=[],
                    help="camera_id:secret_key (lặp lại cho nhiều camera)")
    args = ap.parse_args()
    interactive = not (args.school and args.camera)

    print("=" * 64)
    print("  CÀI ĐẶT TRẠM CAMERA ĐẶT Ở TRƯỜNG")
    print("  (Mã trạm + Secret Key: Web Dashboard > Quản lý Camera)")
    print("=" * 64)

    server = (args.server or (ask("Địa chỉ máy chủ", DEFAULT_SERVER) if interactive else DEFAULT_SERVER)).rstrip("/")
    if not server.startswith("http"):
        server = "https://" + server
    school_id = args.school or int(ask("Mã trường (school_id)", "10"))

    pairs = []
    for item in args.camera:
        cid, _, sec = item.partition(":")
        pairs.append((cid.strip(), sec.strip()))
    if interactive and not pairs:
        while True:
            cid = ask("Mã trạm camera (Enter để kết thúc)" if pairs else "Mã trạm camera (camera_id)")
            if not cid:
                break
            sec = ask(f"Secret Key của trạm #{cid}")
            pairs.append((cid, sec))

    if not pairs:
        print("[!] Chưa nhập camera nào.")
        return 1

    from net_discovery import check_camera_connection

    cameras = []
    for idx, (cid, sec) in enumerate(pairs):
        if not cid.isdigit() or not sec:
            print(f"[!] Bỏ qua '{cid}': cần dạng camera_id:secret_key")
            continue
        print(f"\n[*] Kiểm tra trạm #{cid} với máy chủ {server} ...")
        cfg, err = fetch_runtime_config(server, school_id, int(cid), sec)
        if err:
            print(f"    ❌ {err}")
            continue
        stream_url = str(cfg.get("stream_url") or "0").strip()
        cam = {
            "id": int(cid),
            "school_id": school_id,
            "camera_num": idx + 1,
            "name": cfg.get("camera_name") or f"Camera {cid}",
            "stream_type": cfg.get("stream_type") or "RTSP",
            "stream_url": stream_url,
            "server_stream_url": stream_url,
            "secret_key": sec,
            "uniform_check": bool(cfg.get("uniform_check", True)),
            "status": "ONLINE",
            "stream_port": 8081 + idx,
        }
        print(f"    ✅ Máy chủ xác nhận: {cam['name']}")
        if stream_url.lower().startswith("rtsp://"):
            res = check_camera_connection(stream_url)
            print(f"    {res.get('message')}")
            if res.get("status") != "success":
                print(f"    → {res.get('suggestion')}")
                print("    (Trạm vẫn được lưu; khi chạy sẽ tự dò IP mới của camera trong mạng LAN.)")
        cameras.append(cam)

    if not cameras:
        print("\n[!] Không có camera nào hợp lệ, chưa lưu cấu hình.")
        return 1

    os.makedirs(DATA_DIR, exist_ok=True)
    data = {
        "mode": "remote",
        "server_url": server,
        "school_id": school_id,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cameras": cameras,
    }
    with open(CONF_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    write_camera_conf(server, cameras[0])

    print("\n" + "=" * 64)
    print(f"  ✅ Đã lưu {len(cameras)} trạm camera vào edge/data/cameras.json")
    print("  Chạy trạm: chay_tram_truong.bat")
    print("=" * 64)
    return 0


if __name__ == "__main__":
    sys.exit(main())
