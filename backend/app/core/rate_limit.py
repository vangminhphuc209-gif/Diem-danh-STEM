"""
app/core/rate_limit.py — In-memory Token Bucket Rate Limiter
Không cần Redis — dùng collections.deque cho mỗi IP+endpoint key.
Rate limits:
  - POST /api/v1/auth/login           → 5 req / 60s
  - POST /api/v1/s/*/attendance/sync  → 200 req / 60s
  - Default mọi API khác              → 120 req / 60s
"""
import time
import os
import ipaddress
import threading
from collections import deque
from fastapi import Request, HTTPException

_lock   = threading.Lock()
_buckets: dict[str, deque] = {}
_MAX_BUCKETS = 10_000


def _get_bucket(key: str) -> deque:
    if len(_buckets) >= _MAX_BUCKETS:
        # Evict empty or oldest buckets to prevent unbounded memory growth
        now = time.time()
        stale = [k for k, dq in _buckets.items() if not dq or dq[-1] < now - 300]
        for k in stale[: len(_buckets) // 2 + 1]:
            _buckets.pop(k, None)
        if len(_buckets) >= _MAX_BUCKETS:
            _buckets.clear()
    if key not in _buckets:
        _buckets[key] = deque()
    return _buckets[key]


def check_rate_limit(key: str, max_calls: int, window_seconds: int = 60) -> None:
    """Raise HTTP 429 if the key exceeds max_calls within window_seconds."""
    if os.getenv("DISABLE_RATE_LIMIT", "false").lower() == "true":
        return
    now = time.time()
    with _lock:
        bucket = _get_bucket(key)
        # Evict old timestamps
        while bucket and bucket[0] < now - window_seconds:
            bucket.popleft()
        if len(bucket) >= max_calls:
            raise HTTPException(
                status_code=429,
                detail=f"Quá nhiều yêu cầu. Vui lòng thử lại sau {window_seconds} giây."
            )
        bucket.append(now)


_TRUSTED_PROXY_NETS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
)


def _is_trusted_proxy(ip_str: str) -> bool:
    """Only trust X-Forwarded-For when the direct peer is loopback or RFC1918/ULA private network."""
    if not ip_str:
        return False
    try:
        addr = ipaddress.ip_address(ip_str)
        return any(addr in net for net in _TRUSTED_PROXY_NETS)
    except ValueError:
        return False


def get_client_ip(request: Request) -> str:
    """Extract real client IP, trusting X-Forwarded-For only from a trusted proxy."""
    peer_ip = request.client.host if request.client else ""
    if _is_trusted_proxy(peer_ip):
        xff = request.headers.get("X-Forwarded-For")
        if xff:
            return xff.split(",")[0].strip()
    return peer_ip or "unknown"


def is_https_request(request: Request) -> bool:
    """
    Xác định kết nối từ người dùng bên ngoài có đi qua HTTPS hay không
    (TLS trực tiếp, Cloudflare cf-visitor, hoặc Nginx Reverse Proxy tin cậy trên VPS).
    """
    if request.url.scheme == "https":
        return True
    visitor = request.headers.get("cf-visitor", "").replace(" ", "").lower()
    if '"scheme":"https"' in visitor:
        return True
    peer_ip = request.client.host if request.client else ""
    if _is_trusted_proxy(peer_ip):
        xfp = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        if xfp == "https":
            return True
    return False


_fail_buckets: dict[str, deque] = {}


def check_account_lockout(key: str, max_failures: int = 5, window_seconds: int = 300) -> None:
    """Raise HTTP 429 if an account/OTP target has too many consecutive failures."""
    if os.getenv("DISABLE_RATE_LIMIT", "false").lower() == "true":
        return
    now = time.time()
    with _lock:
        bucket = _fail_buckets.get(key)
        if not bucket:
            return
        while bucket and bucket[0] < now - window_seconds:
            bucket.popleft()
        if len(bucket) >= max_failures:
            raise HTTPException(
                status_code=429,
                detail=f"Tài khoản hoặc mã xác thực bị tạm khóa do nhập sai quá {max_failures} lần. Vui lòng thử lại sau {window_seconds // 60} phút."
            )


def record_auth_failure(key: str, window_seconds: int = 300) -> int:
    """Record a failed login/OTP attempt and return recent failure count."""
    now = time.time()
    with _lock:
        if len(_fail_buckets) >= _MAX_BUCKETS:
            _fail_buckets.clear()
        bucket = _fail_buckets.setdefault(key, deque())
        while bucket and bucket[0] < now - window_seconds:
            bucket.popleft()
        bucket.append(now)
        return len(bucket)


def clear_auth_failures(key: str) -> None:
    """Clear failure history after a successful authentication."""
    with _lock:
        _fail_buckets.pop(key, None)
