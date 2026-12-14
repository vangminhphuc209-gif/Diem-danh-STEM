#!/usr/bin/env python3
# =============================================================================
#  NET_DISCOVERY.PY — TỰ ĐỘNG DÒ TÌM & CHẨN ĐOÁN CAMERA IP TRONG MẠNG LAN
#  Hỗ trợ phát hiện IP Camera Hikvision / Dahua / ONVIF khi đổi mạng WiFi/Router
# =============================================================================
import os
import re
import socket
import ipaddress
import subprocess
import concurrent.futures
import time
from urllib.parse import urlsplit
from typing import List, Dict, Optional, Tuple

_FORBIDDEN_CAMERA_HOSTS = {
    "localhost",
    "metadata.google.internal",
    "metadata",
    "instance-data",
    "postgres",
    "stem_postgres",
    "redis",
    "stem_redis",
    "backend",
    "stem_backend",
}
_FORBIDDEN_CAMERA_PORTS = {22, 25, 3306, 5432, 6379, 8000, 9200, 11211, 27017}


def validate_safe_camera_url(stream_url: str) -> None:
    """
    Chống lỗ hổng SSRF & dò quét cổng dịch vụ nội bộ trên Cloud VPS:
      - Chỉ cho phép chỉ số webcam cục bộ ('0', '1', ...) hoặc giao thức rtsp/rtsps/http/https.
      - Chặn tuyệt đối Cloud Instance Metadata (169.254.169.254, 100.100.100.200, metadata.google.internal).
      - Chặn Loopback (127.0.0.0/8, ::1, localhost), 0.0.0.0, Multicast và các container nội bộ (postgres, redis).
      - Chặn kết nối vào các cổng quản trị / cơ sở dữ liệu nhạy cảm của VPS (SSH 22, Postgres 5432, Redis 6379...).
    Raise ValueError nếu phát hiện đích đến không an toàn.
    """
    raw = str(stream_url or "").strip().strip("\"'")
    if not raw or raw.isdigit():
        return

    scheme_match = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*)://", raw)
    if not scheme_match:
        raise ValueError("Đường dẫn camera phải là chỉ số webcam (0, 1) hoặc URL bắt đầu bằng rtsp://, http://, https://.")
    scheme = scheme_match.group(1).lower()
    if scheme not in ("rtsp", "rtsps", "http", "https"):
        raise ValueError(f"Giao thức '{scheme}://' bị chặn vì lý do an ninh.")

    # Hỗ trợ cả mật khẩu chứa ký tự '@' chưa mã hóa trong URL RTSP
    rest = raw.split("://", 1)[1]
    authority = rest.split("/", 1)[0].split("?", 1)[0]
    hostport = authority.rsplit("@", 1)[-1]
    if hostport.startswith("["):
        # IPv6 literal [::1]:554
        if "]" not in hostport:
            raise ValueError("Địa chỉ IPv6 không hợp lệ.")
        host, after = hostport[1:].split("]", 1)
        port_str = after[1:] if after.startswith(":") else ""
    elif ":" in hostport:
        host, port_str = hostport.rsplit(":", 1)
    else:
        host, port_str = hostport, ""

    host_clean = host.strip().lower()
    if not host_clean:
        raise ValueError("Thiếu địa chỉ IP hoặc tên miền camera.")
    if host_clean in _FORBIDDEN_CAMERA_HOSTS or host_clean.endswith(".internal"):
        raise ValueError("Địa chỉ đích bị chặn bởi chính sách bảo mật chống SSRF trên VPS.")

    default_port = 554 if scheme in ("rtsp", "rtsps") else (443 if scheme == "https" else 80)
    try:
        port = int(port_str) if port_str else default_port
    except ValueError as exc:
        raise ValueError("Cổng kết nối camera không hợp lệ.") from exc
    if port < 1 or port > 65535 or port in _FORBIDDEN_CAMERA_PORTS:
        raise ValueError(f"Cổng {port} thuộc dịch vụ hệ thống bảo mật trên VPS, không được phép kết nối làm camera.")

    def _check_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
        if (
            ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_unspecified
            or ip_obj.is_multicast
            or str(ip_obj) == "100.100.100.200"
        ):
            raise ValueError("Địa chỉ IP nội bộ/metadata của máy chủ VPS bị chặn truy cập (SSRF Protection).")

    try:
        _check_ip(ipaddress.ip_address(host_clean))
    except ValueError as ve:
        if "SSRF" in str(ve):
            raise
        # Nếu là hostname, phân giải DNS để chặn DNS Rebinding trỏ về 127.0.0.1 / 169.254.169.254
        try:
            infos = socket.getaddrinfo(host_clean, None)
            for info in infos:
                _check_ip(ipaddress.ip_address(info[4][0]))
        except ValueError:
            raise
        except socket.gaierror:
            pass

# Known Camera MAC OUI prefixes (Chữ cái đầu địa chỉ MAC của hãng camera)
CAMERA_OUI_MAP = {
    "64:24:4D": "Hikvision",
    "BC:5E:CD": "Hikvision",
    "C0:56:E3": "Hikvision",
    "AC:CC:8E": "Hikvision",
    "10:DA:43": "Hikvision",
    "EC:A8:6B": "Hikvision",
    "48:EA:63": "Dahua",
    "3C:EF:8C": "Dahua",
    "E0:50:8B": "Dahua",
    "9C:14:63": "Dahua",
    "A4:14:37": "Dahua",
    "00:12:12": "Imou/Dahua",
    "00:1A:79": "Ezviz/Hikvision",
    "00:0F:7D": "Ezviz/Hikvision",
    "B0:F9:63": "Uniview",
    "00:0B:82": "Grandstream",
}


def get_local_ip() -> str:
    """Lấy địa chỉ IP cục bộ chính xác của máy chủ (bỏ qua localhost 127.0.0.1)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Không cần kết nối internet thật, chỉ để OS chọn interface ra ngoài
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def get_local_ipv4_list() -> List[str]:
    """
    Liệt kê TẤT CẢ địa chỉ IPv4 cục bộ (mọi card mạng: Wi-Fi, cáp LAN...).
    Máy chủ thường cắm cáp vào mạng camera nhưng ra Internet bằng Wi-Fi/điểm phát,
    nên không thể chỉ dựa vào card mặc định (get_local_ip).
    """
    ips: List[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    default_ip = get_local_ip()
    if default_ip not in ips:
        ips.insert(0, default_ip)
    # Bỏ loopback và APIPA (169.254.x.x = card không nhận được IP từ router)
    return [ip for ip in ips if not ip.startswith("127.") and not ip.startswith("169.254.")]


def get_local_subnet_prefixes() -> List[str]:
    """Các dải /24 (vd '192.168.1') của mọi card mạng đang có IP hợp lệ."""
    prefixes: List[str] = []
    for ip in get_local_ipv4_list():
        parts = ip.split(".")
        if len(parts) == 4:
            pre = ".".join(parts[:3])
            if pre not in prefixes:
                prefixes.append(pre)
    return prefixes


def get_local_network_info() -> Dict:
    """Lấy thông tin mạng hiện tại của máy chủ: IP, dải mạng subnet."""
    local_ip = get_local_ip()
    parts = local_ip.split(".")
    if len(parts) == 4 and parts[0] != "127":
        subnet_prefix = f"{parts[0]}.{parts[1]}.{parts[2]}"
    else:
        subnet_prefix = "192.168.1"
    return {
        "local_ip": local_ip,
        "subnet_prefix": subnet_prefix,
        "is_loopback": (local_ip == "127.0.0.1")
    }


def parse_rtsp_url(url: str) -> Dict:
    """Phân tích cú pháp RTSP URL: username, password, host, port, path."""
    clean_url = str(url).strip().strip('"\'')
    if not clean_url.startswith("rtsp://"):
        return {"valid": False, "raw": clean_url}

    pattern = r"rtsp://(?:(?P<user>[^:@]+)(?::(?P<pass>[^@]+))?@)?(?P<host>[^:/]+)(?::(?P<port>\d+))?(?P<path>/.*)?"
    m = re.match(pattern, clean_url)
    if not m:
        return {"valid": False, "raw": clean_url}

    d = m.groupdict()
    return {
        "valid": True,
        "raw": clean_url,
        "user": d.get("user") or "",
        "password": d.get("pass") or "",
        "host": d.get("host") or "",
        "port": int(d.get("port") or 554),
        "path": d.get("path") or "/",
    }


def get_arp_table() -> List[Dict]:
    """Đọc bảng ARP cục bộ để lấy danh sách thiết bị đang hoạt động (cực nhanh < 5ms)."""
    devices = []
    # 1. Thử đọc trực tiếp /proc/net/arp trên Linux
    arp_file = "/proc/net/arp"
    if os.path.isfile(arp_file):
        try:
            with open(arp_file, "r") as f:
                lines = f.readlines()[1:]
            for line in lines:
                parts = line.split()
                if len(parts) >= 4:
                    ip = parts[0]
                    flags = parts[2]
                    mac = parts[3].upper()
                    if flags != "0x0" and mac != "00:00:00:00:00:00":
                        devices.append({"ip": ip, "mac": mac})
            if devices:
                return devices
        except Exception:
            pass

    # 2. Fallback qua lệnh `arp -n` hoặc `arp -a`
    try:
        cmd = ["arp", "-n"] if os.name != "nt" else ["arp", "-a"]
        out = subprocess.check_output(cmd, timeout=1.5, stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
        for line in out.splitlines():
            ip_m = re.search(r"(\d+\.\d+\.\d+\.\d+)", line)
            mac_m = re.search(r"([0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2})", line)
            if ip_m and mac_m:
                devices.append({
                    "ip": ip_m.group(1),
                    "mac": mac_m.group(1).replace("-", ":").upper()
                })
    except Exception:
        pass

    return devices


def identify_brand_by_mac(mac: str) -> str:
    """Nhận diện hãng sản xuất camera dựa vào 3 byte đầu địa chỉ MAC (OUI)."""
    if not mac:
        return "Camera IP"
    mac_prefix = mac[:8].upper()
    return CAMERA_OUI_MAP.get(mac_prefix, "Camera IP (RTSP/ONVIF)")


def probe_rtsp_port(ip: str, port: int = 554, timeout: float = 0.8) -> Tuple[bool, float, str]:
    """Kiểm tra cổng RTSP có mở không và đo độ trễ mạng."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    t0 = time.perf_counter()
    try:
        err = s.connect_ex((ip, port))
        latency = (time.perf_counter() - t0) * 1000
        if err == 0:
            # Thử gửi gói OPTIONS RTSP
            try:
                req = f"OPTIONS rtsp://{ip}:{port}/ RTSP/1.0\r\nCSeq: 1\r\nUser-Agent: EduSAMS-Discovery\r\n\r\n"
                s.send(req.encode())
                s.settimeout(0.6)
                resp = s.recv(1024).decode("latin-1", errors="ignore")
                server_name = "Camera RTSP"
                for line in resp.splitlines():
                    if line.lower().startswith("server:"):
                        server_name = line.split(":", 1)[1].strip()
                        break
                s.close()
                return True, latency, server_name
            except Exception:
                s.close()
                return True, latency, "Camera RTSP"
        s.close()
        return False, latency, ""
    except Exception:
        try:
            s.close()
        except Exception:
            pass
        return False, 0.0, ""


def check_camera_connection(rtsp_url: str) -> Dict:
    """
    Chẩn đoán chi tiết tình trạng kết nối tới Camera RTSP:
    - Kiểm tra chống SSRF (chặn loopback / cloud metadata 169.254.169.254)
    - Kiểm tra dải mạng subnet (có bị lệch mạng không)
    - Kiểm tra thông mạng & mở cổng 554
    - Đưa ra khuyến nghị khắc phục bằng tiếng Việt rõ ràng.
    """
    try:
        validate_safe_camera_url(rtsp_url)
    except ValueError as sec_err:
        return {
            "status": "error",
            "error_type": "SSRF_BLOCKED",
            "message": str(sec_err),
            "suggestion": "Vui lòng chỉ nhập địa chỉ IP thực tế của Camera IP trong mạng trường học."
        }
    parsed = parse_rtsp_url(rtsp_url)
    if not parsed["valid"]:
        return {
            "status": "error",
            "message": "Đường dẫn RTSP không đúng định dạng (phải bắt đầu bằng rtsp://).",
            "suggestion": "Ví dụ chuẩn: rtsp://admin:matkhau@192.168.1.2:554/Streaming/Channels/101"
        }

    net_info = get_local_network_info()
    cam_ip = parsed["host"]
    cam_port = parsed["port"]
    local_ip = net_info["local_ip"]
    local_prefix = net_info["subnet_prefix"]

    # 1. Kiểm tra lệch dải mạng (Subnet mismatch)
    cam_parts = cam_ip.split(".")
    cam_prefix = f"{cam_parts[0]}.{cam_parts[1]}.{cam_parts[2]}" if len(cam_parts) == 4 else ""

    all_prefixes = get_local_subnet_prefixes()
    subnet_match = (cam_prefix in all_prefixes) if cam_prefix else False

    # 2. Kiểm tra bắt tay TCP cổng 554
    is_open, latency_ms, server_info = probe_rtsp_port(cam_ip, cam_port, timeout=1.5)

    if is_open:
        # Cổng 554 mở chưa đủ: phải đăng nhập RTSP thật (DESCRIBE) mới biết đúng mật khẩu / đường dẫn.
        # Chỉ gửi 1 lần đăng nhập mỗi lần bấm kiểm tra để camera EZVIZ/Hikvision không bị khóa.
        code, _ = rtsp_describe(rtsp_url, timeout=4.0)
        base = {"cam_ip": cam_ip, "cam_port": cam_port, "local_ip": local_ip,
                "latency_ms": round(latency_ms, 1), "server_info": server_info, "rtsp_code": code}
        if code == 401:
            return {**base,
                "status": "error",
                "error_type": "AUTH_FAILED",
                "message": f"🔒 Camera {cam_ip} TỪ CHỐI tên đăng nhập / mật khẩu RTSP (lỗi 401).",
                "suggestion": "Kiểm tra lại mật khẩu trong đường dẫn (phân biệt HOA/thường). Camera EZVIZ: dùng mật khẩu "
                              "thiết bị bạn đã đặt, hoặc mã xác minh 6 chữ trên nhãn nếu chưa đổi. Nếu chắc chắn đúng mà "
                              "vẫn lỗi: camera đang tạm khóa do nhập sai nhiều lần -> rút điện camera 15 giây rồi thử lại."
            }
        if code == 404:
            return {**base,
                "status": "error",
                "error_type": "PATH_NOT_FOUND",
                "message": f"❓ Đăng nhập được nhưng camera báo SAI ĐƯỜNG DẪN luồng (lỗi 404).",
                "suggestion": "Thử đường dẫn khác sau cổng 554: EZVIZ dùng /h264_stream hoặc /ch1/main, "
                              "Hikvision dùng /Streaming/Channels/101."
            }
        if code != 200:
            return {**base,
                "status": "error",
                "error_type": "RTSP_NO_RESPONSE",
                "message": f"⚠️ Cổng {cam_port} mở nhưng camera không trả lời RTSP đúng chuẩn"
                           + (f" (mã {code})." if code else "."),
                "suggestion": "Kiểm tra lại cổng/đường dẫn RTSP, hoặc bật RTSP trong app của camera."
            }
        return {**base,
            "status": "success",
            "cam_ip": cam_ip,
            "cam_port": cam_port,
            "latency_ms": round(latency_ms, 1),
            "local_ip": local_ip,
            "server_info": server_info,
            "message": f"✅ Kết nối & đăng nhập RTSP thành công! (Phản hồi: {latency_ms:.1f}ms - {server_info})",
            "suggestion": "Trạm camera đã sẵn sàng nhận diện và phát luồng trực tiếp."
        }

    # Không kết nối được cổng 554
    if not subnet_match and cam_prefix:
        return {
            "status": "error",
            "cam_ip": cam_ip,
            "cam_port": cam_port,
            "local_ip": local_ip,
            "error_type": "SUBNET_MISMATCH",
            "message": f"⚠️ Lệch dải mạng! Máy chủ đang ở mạng {', '.join(p + '.x' for p in all_prefixes) or local_prefix + '.x'} (IP: {', '.join(get_local_ipv4_list()) or local_ip}), nhưng Camera đang ở '{cam_prefix}.x' (IP: {cam_ip}).",
            "suggestion": "Bạn vừa đổi WiFi hoặc đổi router cho máy chủ. Hãy bấm nút '🔍 Quét tìm Camera' bên dưới để hệ thống tự động tìm IP mới của camera trong mạng hiện tại!"
        }

    return {
        "status": "error",
        "cam_ip": cam_ip,
        "cam_port": cam_port,
        "local_ip": local_ip,
        "error_type": "PORT_CLOSED_OR_OFFLINE",
        "message": f"⚠️ Không thể kết nối tới IP {cam_ip}:{cam_port} (Không có phản hồi).",
        "suggestion": "Kiểm tra: 1) Camera có cắm nguồn chưa? 2) Camera đã kết nối vào cùng WiFi với máy chủ chưa? 3) Thử bấm 'Quét tìm Camera' để cập nhật lại IP."
    }


def discover_cameras(timeout_per_ip: float = 1.0) -> List[Dict]:
    """
    Quét tự động toàn bộ mạng LAN cục bộ để tìm tất cả Camera RTSP đang hoạt động:
    1. Ưu tiên kiểm tra các IP trong bảng ARP (nhanh < 100ms).
    2. Quét song song 32 luồng trên dải /24 của máy chủ để không bỏ sót thiết bị mới.
    """
    local_ips = set(get_local_ipv4_list())
    prefixes = get_local_subnet_prefixes() or [get_local_network_info()["subnet_prefix"]]
    found_cams = {}

    # Bước 1: Quét nhanh danh sách ARP
    arp_entries = get_arp_table()
    arp_map = {item["ip"]: item["mac"] for item in arp_entries}

    def _test_target(ip: str):
        if ip in local_ips:
            return None
        is_open, lat, srv = probe_rtsp_port(ip, 554, timeout=timeout_per_ip)
        if is_open:
            mac = arp_map.get(ip, "")
            brand = identify_brand_by_mac(mac) if mac else (srv if srv != "Camera RTSP" else "Camera IP")
            return {
                "ip": ip,
                "port": 554,
                "mac": mac,
                "brand": brand,
                "latency_ms": round(lat, 1),
                "channels": [
                    {"channel": 101, "name": "Kênh chính 1080p Full HD", "path": "/Streaming/Channels/101"},
                    {"channel": 102, "name": "Kênh phụ Sub-stream siêu mượt", "path": "/Streaming/Channels/102"}
                ]
            }
        return None

    # Quét ưu tiên các IP trong ARP trước (những máy thực sự đang truyền gói tin)
    for ip in arp_map.keys():
        if any(ip.startswith(pre + ".") for pre in prefixes):
            res = _test_target(ip)
            if res:
                found_cams[ip] = res

    # Nếu chưa thấy camera nào hoặc muốn quét kỹ toàn dải /24
    if not found_cams:
        all_ips = [f"{pre}.{i}" for pre in prefixes for i in range(1, 255) if f"{pre}.{i}" not in local_ips]
        with concurrent.futures.ThreadPoolExecutor(max_workers=64) as executor:
            futures = {executor.submit(_test_target, ip): ip for ip in all_ips}
            for fut in concurrent.futures.as_completed(futures):
                try:
                    res = fut.result()
                    if res:
                        found_cams[res["ip"]] = res
                except Exception:
                    pass

    return list(found_cams.values())


def get_mac_for_ip(ip: str) -> str:
    """Tra địa chỉ MAC của một IP trong bảng ARP (rỗng nếu chưa có)."""
    for item in get_arp_table():
        if item["ip"] == ip:
            return item["mac"]
    return ""


def replace_rtsp_host(url: str, new_ip: str) -> str:
    """Thay IP trong RTSP URL, giữ nguyên tài khoản / mật khẩu / cổng / đường dẫn."""
    parsed = parse_rtsp_url(url)
    if not parsed.get("valid"):
        return url
    user_part = ""
    if parsed["user"]:
        user_part = parsed["user"] + (f":{parsed['password']}" if parsed["password"] else "") + "@"
    return f"rtsp://{user_part}{new_ip}:{parsed['port']}{parsed['path']}"


def rtsp_describe(rtsp_url: str, timeout: float = 5.0) -> Tuple[Optional[int], str]:
    """
    Gửi RTSP DESCRIBE (tự xác thực Digest/Basic bằng user:pass trong URL).
    Trả về (mã trạng thái, nội dung phản hồi): 200 OK, 401 sai mật khẩu / camera tạm khóa, 404 sai đường dẫn.
    Không in mật khẩu. (None, lỗi) nếu không kết nối được.
    """
    import hashlib
    import base64
    from urllib.parse import urlsplit, unquote
    try:
        p = urlsplit(rtsp_url)
        host, port = p.hostname, p.port or 554
        user, pwd = unquote(p.username or ""), unquote(p.password or "")
        clean = f"rtsp://{host}:{port}{p.path or '/'}" + (f"?{p.query}" if p.query else "")
    except Exception as e:
        return None, f"URL khong hop le: {e}"

    # Camera EZVIZ/Hikvision chỉ chấp nhận nonce Digest trên ĐÚNG kết nối TCP đã cấp nó
    # -> gửi lần đăng nhập thứ 2 trên cùng socket (giống VLC/FFmpeg), không mở kết nối mới.
    sock = None
    cseq = [1]

    def _send(extra: str = "") -> str:
        cseq[0] += 1
        sock.sendall((f"DESCRIBE {clean} RTSP/1.0\r\nCSeq: {cseq[0]}\r\nAccept: application/sdp\r\n"
                      f"User-Agent: EdusamsEdge\r\n{extra}\r\n").encode())
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = sock.recv(4096)
            if not chunk:
                break
            data += chunk
        hdr, _, body = data.partition(b"\r\n\r\n")
        m = re.search(rb"Content-Length:\s*(\d+)", hdr, re.I)
        need = int(m.group(1)) if m else 0
        while len(body) < need:
            chunk = sock.recv(4096)
            if not chunk:
                break
            body += chunk
        return (hdr + b"\r\n\r\n" + body).decode(errors="replace")

    def _code(text: str) -> Optional[int]:
        m = re.match(r"RTSP/1\.\d\s+(\d{3})", text)
        return int(m.group(1)) if m else None

    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.settimeout(timeout)
        first = _send()
        code = _code(first)
        if code != 401 or not user:
            return code, first
        m = re.search(r'Digest realm="([^"]*)",\s*nonce="([^"]*)"', first)
        if m:
            realm, nonce = m.groups()
            ha1 = hashlib.md5(f"{user}:{realm}:{pwd}".encode()).hexdigest()
            ha2 = hashlib.md5(f"DESCRIBE:{clean}".encode()).hexdigest()
            resp = hashlib.md5(f"{ha1}:{nonce}:{ha2}".encode()).hexdigest()
            auth = (f'Authorization: Digest username="{user}", realm="{realm}", nonce="{nonce}", '
                    f'uri="{clean}", response="{resp}"\r\n')
        else:
            auth = "Authorization: Basic " + base64.b64encode(f"{user}:{pwd}".encode()).decode() + "\r\n"
        second = _send(auth)
        return _code(second), second
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass


def relocate_camera_url(rtsp_url: str, known_mac: str = "") -> Optional[str]:
    """
    Camera mất kết nối (thường do router cấp lại IP mới): tìm IP mới của chính camera đó.
    1. Nếu biết MAC của camera -> tra bảng ARP để lấy IP mới (chính xác tuyệt đối).
    2. Quét các dải mạng cục bộ; chỉ tự đổi khi:
       - tìm thấy thiết bị có đúng MAC đó, hoặc
       - chưa biết MAC và trong mạng chỉ có DUY NHẤT 1 camera RTSP (tránh nhận nhầm camera khác).
    Trả về URL mới, hoặc None nếu không chắc chắn.
    """
    parsed = parse_rtsp_url(rtsp_url)
    if not parsed.get("valid"):
        return None
    old_ip = parsed["host"]
    port = parsed["port"]
    mac = (known_mac or "").upper().replace("-", ":")

    if mac:
        for item in get_arp_table():
            if item["mac"] == mac and item["ip"] != old_ip:
                ok, _, _ = probe_rtsp_port(item["ip"], port, timeout=1.0)
                if ok:
                    return replace_rtsp_host(rtsp_url, item["ip"])

    cams = [c for c in discover_cameras(timeout_per_ip=0.6) if c["ip"] != old_ip]
    if mac:
        arp_map = {i["ip"]: i["mac"] for i in get_arp_table()}
        for c in cams:
            if (c.get("mac") or arp_map.get(c["ip"], "")) == mac:
                return replace_rtsp_host(rtsp_url, c["ip"])
        return None
    if len(cams) == 1:
        return replace_rtsp_host(rtsp_url, cams[0]["ip"])
    return None


# Aliases for convenience & compatibility
discover_rtsp_cameras = discover_cameras
test_camera_connection = check_camera_connection



if __name__ == "__main__":
    print("=" * 60)
    print("  NET_DISCOVERY — KIỂM TRA & TỰ ĐỘNG QUÉT CAMERA IP")
    print("=" * 60)
    print(f"  IP Máy chủ   : {', '.join(get_local_ipv4_list())}")
    print(f"  Dải mạng LAN : {', '.join(p + '.0/24' for p in get_local_subnet_prefixes())}")
    print("  Đang quét tìm camera RTSP trong mạng...")
    cams = discover_cameras()
    if cams:
        print(f"\n  ✅ ĐÃ TÌM THẤY {len(cams)} CAMERA TRONG MẠNG:")
        for c in cams:
            print(f"    - IP: {c['ip']}:{c['port']} | Hãng: {c['brand']} | MAC: {c['mac']} | Ping: {c['latency_ms']}ms")
            print(f"      Gợi ý URL: rtsp://admin:matkhau@{c['ip']}:554/Streaming/Channels/101")
    else:
        print("\n  ⚠️ Không tìm thấy camera RTSP nào trên dải mạng này.")
        print("     Hãy kiểm tra nguồn camera hoặc kết nối WiFi.")
    print("=" * 60)
