"""
test_rtsp.py — Chẩn đoán vì sao trạm không mở được luồng RTSP của camera.

Cách dùng (chạy trên máy trạm, cùng mạng với camera):
    backend\\venv\\Scripts\\python.exe edge\\tools\\test_rtsp.py <camera_id>
    backend\\venv\\Scripts\\python.exe edge\\tools\\test_rtsp.py "rtsp://admin:MATKHAU@IP:554/live"

Đọc luồng đã lưu trong edge/data/cameras.json (hoặc nhận URL trực tiếp), rồi:
  1. Gửi DESCRIBE có xác thực Digest -> biết chắc sai mật khẩu / sai đường dẫn / bị khóa.
  2. Thử mở bằng OpenCV và đọc 1 khung hình -> biết luồng có giải mã được không.
Mật khẩu không bao giờ được in ra.
"""
import hashlib
import json
import os
import re
import socket
import sys
from urllib.parse import unquote, urlsplit

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def mask(url: str) -> str:
    return re.sub(r"(rtsp://[^:/@]+:)[^@]+@", r"\1***@", url)


def load_url(arg: str) -> str:
    if arg.lower().startswith("rtsp://"):
        return arg
    with open(os.path.join(BASE, "data", "cameras.json"), encoding="utf-8") as f:
        for c in json.load(f).get("cameras", []):
            if str(c.get("id")) == arg:
                return str(c.get("stream_url", "")).strip()
    sys.exit(f"Khong tim thay camera id={arg} trong edge/data/cameras.json")


def rtsp_describe(url: str):
    # Dùng chung hàm của trạm: gửi Digest trên CÙNG kết nối TCP (camera EZVIZ từ chối nonce ở kết nối mới)
    sys.path.insert(0, BASE)
    from net_discovery import rtsp_describe as _describe
    code, text = _describe(url, timeout=6.0)
    if code is None:
        raise ConnectionError(text)
    return str(code), text


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    url = load_url(sys.argv[1])
    print("Luong:", mask(url))

    print("\n[1] Dang nhap RTSP (DESCRIBE + Digest)...")
    try:
        code, text = rtsp_describe(url)
    except Exception as e:
        print(f"    LOI KET NOI: {type(e).__name__}: {e}")
        print("    -> Camera khong o dia chi nay / cong 554 dong / khac mang.")
        return
    print(f"    Camera tra loi: RTSP {code}")
    if code == "200":
        codecs = re.findall(r"a=rtpmap:\d+\s+(\S+)", text)
        print(f"    OK - dung mat khau va duong dan. Codec: {', '.join(codecs) or '?'}")
        if any("265" in c.upper() or "HEVC" in c.upper() for c in codecs):
            print("    LUU Y: camera dang phat H.265 - nen doi sang H.264 trong ung dung EZVIZ neu khong mo duoc.")
    elif code == "401":
        print("    -> SAI TEN DANG NHAP / MAT KHAU, hoac camera dang TAM KHOA do nhap sai nhieu lan.")
        print("       Rut dien camera 10 giay de mo khoa, dung ma xac minh 6 chu tren nhan (chu IN HOA).")
        return
    elif code in ("403", "423"):
        print("    -> Camera TU CHOI / DANG KHOA. Rut dien camera 10 giay roi thu lai.")
        return
    elif code == "404":
        print("    -> SAI DUONG DAN. Thu /h264/ch1/main/av_stream hoac /Streaming/Channels/101")
        return
    else:
        print("\n".join(text.splitlines()[:6]))
        return

    print("\n[2] Mo luong bang OpenCV va doc 1 khung hinh...")
    os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")
    import cv2
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    ok, frame = (cap.read() if cap.isOpened() else (False, None))
    cap.release()
    if ok and frame is not None:
        print(f"    OK - doc duoc hinh {frame.shape[1]}x{frame.shape[0]}. Tram se chay binh thuong.")
    else:
        print("    KHONG DOC DUOC HINH du dang nhap dung.")
        print("    -> Thuong do bat 'Ma hoa hinh anh / Video Encryption' trong EZVIZ: tat no di.")
        print("       Hoac camera phat H.265: doi sang H.264 trong cai dat video cua camera.")


if __name__ == "__main__":
    main()
