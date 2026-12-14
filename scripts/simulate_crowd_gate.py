# -*- coding: utf-8 -*-
"""
scripts/simulate_crowd_gate.py — Mô phỏng 20 học sinh đi qua camera cổng trường CÙNG LÚC.

Kịch bản giống trạm camera thật (edge) gửi lên máy chủ:
  1. Tạo (hoặc dùng lại) một TRƯỜNG MÔ PHỎNG riêng: 1 lớp, 20 học sinh, 1 trạm camera,
     1 tài khoản Hiệu trưởng demo để xem Dashboard. KHÔNG đụng dữ liệu trường thật.
  2. Đẩy khung hình "camera cổng" động lên /cameras/{id}/frame để Dashboard xem trực tiếp
     cảnh 20 em đi qua cổng.
  3. Bắn đồng thời 20 sự kiện điểm danh lên /attendance/sync (như trạm AI chốt danh tính),
     kèm ảnh minh chứng, một số em sai đồng phục / đi trễ / quét thẻ QR, 1 người lạ,
     và gửi trùng lặp vài em để kiểm tra chống điểm danh 2 lần.
  4. Đo độ trễ từng yêu cầu, kiểm tra lại cơ sở dữ liệu và in báo cáo.

Cách chạy (từ thư mục gốc dự án, máy chủ backend đang chạy):
    backend\\venv\\Scripts\\python.exe scripts\\simulate_crowd_gate.py
    backend\\venv\\Scripts\\python.exe scripts\\simulate_crowd_gate.py --students 30 --base-url http://127.0.0.1:8000
    backend\\venv\\Scripts\\python.exe scripts\\simulate_crowd_gate.py --cleanup     # xóa toàn bộ dữ liệu mô phỏng
"""
import argparse
import asyncio
import base64
import io
import json
import os
import random
import secrets
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
os.chdir(BACKEND)                     # để config.py đọc đúng .env / data của backend
sys.path.insert(0, str(BACKEND))
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import httpx                                           # noqa: E402
from PIL import Image, ImageDraw, ImageFont            # noqa: E402

from app.database import get_db, init_db               # noqa: E402
from app.core.security import generate_salt, hash_password  # noqa: E402

SCHOOL_CODE = "mo-phong-cong-truong"
SCHOOL_NAME = "Trường THPT Mô Phỏng Cổng AI"
DEMO_HEADMASTER = "demo_bgh_mophong"
CLASS_NAMES = ["10A1", "10A2", "11B1", "12C1"]

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Lò", "Hà", "Giàng", "Vàng", "Lường"]
DEM = ["Minh", "Thu", "Gia", "Ngọc", "Đức", "Thảo", "Văn", "Thị", "Quốc", "Hải", "Khánh", "Bảo"]
TEN = ["Anh", "Huy", "Linh", "Trang", "Nam", "Mai", "Long", "Hương", "Tùng", "Lan", "Phúc", "Vy",
       "Sơn", "Hà", "Khoa", "Nhi", "Dũng", "Yến", "Tâm", "Hiếu", "Chi", "Quân", "My", "Thắng"]


# ─────────────────────────────────────────────────────────────────────────────
# 1. DỮ LIỆU TRƯỜNG MÔ PHỎNG
# ─────────────────────────────────────────────────────────────────────────────
def seed_demo_school(n_students: int):
    init_db()
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM schools WHERE school_code=?", (SCHOOL_CODE,)).fetchone()
        if row:
            school_id = row["id"]
        else:
            school_id = conn.execute(
                "INSERT INTO schools (school_code, name, short_name, province_city, status, rules_config) "
                "VALUES (?, ?, 'Mô phỏng', 'Lai Châu', 'ACTIVE', ?)",
                (SCHOOL_CODE, SCHOOL_NAME, json.dumps({
                    "morning_from": "06:30", "morning_on_time": "07:15", "morning_late_until": "07:30",
                    "uniform_check": True,
                })),
            ).lastrowid

        # Lớp học
        class_ids = []
        for i, cname in enumerate(CLASS_NAMES):
            c = conn.execute("SELECT id FROM classes WHERE school_id=? AND name=?", (school_id, cname)).fetchone()
            class_ids.append(c["id"] if c else conn.execute(
                "INSERT INTO classes (school_id, name, grade_level, is_active) VALUES (?, ?, ?, 1)",
                (school_id, cname, 10 + i // 2),
            ).lastrowid)

        # Học sinh (tên cố định theo seed để chạy lại vẫn giống nhau)
        rnd = random.Random(2026)
        for i in range(n_students):
            code = f"MP-{i + 1:03d}"
            if conn.execute("SELECT 1 FROM students WHERE school_id=? AND student_code=?", (school_id, code)).fetchone():
                continue
            name = f"{rnd.choice(HO)} {rnd.choice(DEM)} {rnd.choice(TEN)}"
            conn.execute(
                "INSERT INTO students (school_id, class_id, student_code, full_name, qr_token, current_points, is_active) "
                "VALUES (?, ?, ?, ?, ?, 100, 1)",
                (school_id, class_ids[i % len(class_ids)], code, name, f"QR-MP-{secrets.token_hex(8)}"),
            )

        # Trạm camera cổng
        cam = conn.execute("SELECT id, secret_key FROM camera_stations WHERE school_id=? ORDER BY id LIMIT 1",
                           (school_id,)).fetchone()
        if cam:
            cam_id, secret = cam["id"], cam["secret_key"]
        else:
            secret = "sim-" + secrets.token_hex(16)
            cam_id = conn.execute(
                "INSERT INTO camera_stations (school_id, camera_num, name, location, stream_type, stream_url, "
                "secret_key, status, direction) VALUES (?, 1, 'Cổng chính (Mô phỏng)', 'Cổng A1', 'HTTP_CAM', "
                "'remote', ?, 'ONLINE', 'IN')",
                (school_id, secret),
            ).lastrowid

        # Tài khoản Hiệu trưởng demo để mở Dashboard
        demo_pw = None
        if not conn.execute("SELECT 1 FROM users WHERE username=?", (DEMO_HEADMASTER,)).fetchone():
            demo_pw = "MoPhong@" + secrets.token_hex(3)
            salt = generate_salt()
            conn.execute(
                "INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status, "
                "verified_status, login_approved) VALUES (?, ?, ?, ?, 'BGH Mô Phỏng', 'HEADMASTER', 'ACTIVE', "
                "'VERIFIED', 1)",
                (school_id, DEMO_HEADMASTER, hash_password(demo_pw, salt), salt),
            )

        conn.commit()
        students = [dict(r) for r in conn.execute(
            "SELECT s.id, s.student_code, s.full_name, s.qr_token, c.name AS class_name FROM students s "
            "LEFT JOIN classes c ON c.id=s.class_id WHERE s.school_id=? AND s.is_active=1 "
            "ORDER BY s.student_code LIMIT ?", (school_id, n_students))]
        return school_id, cam_id, secret, students, demo_pw
    finally:
        conn.close()


def reset_today(school_id: int, date_only: str):
    """Xóa lượt điểm danh hôm nay của trường mô phỏng để mỗi lần chạy đều 'sạch'."""
    conn = get_db()
    try:
        conn.execute("DELETE FROM attendance_logs WHERE school_id=? AND date_only=?", (school_id, date_only))
        conn.execute("DELETE FROM security_alerts WHERE school_id=? AND date_only=?", (school_id, date_only))
        conn.execute("UPDATE students SET current_points=100 WHERE school_id=?", (school_id,))
        conn.commit()
    finally:
        conn.close()


def cleanup():
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM schools WHERE school_code=?", (SCHOOL_CODE,)).fetchone()
        if not row:
            print("Không có dữ liệu mô phỏng nào để xóa.")
            return
        sid = row["id"]
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in ("attendance_logs", "security_alerts", "students", "classes", "camera_stations", "users"):
            try:
                conn.execute(f"DELETE FROM {table} WHERE school_id=?", (sid,))
            except Exception as e:
                print(f"  (bỏ qua {table}: {e})")
        conn.execute("DELETE FROM schools WHERE id=?", (sid,))
        conn.commit()
        print(f"Đã xóa toàn bộ dữ liệu trường mô phỏng (school_id={sid}).")
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# 2. ẢNH: khung hình camera cổng + ảnh minh chứng
# ─────────────────────────────────────────────────────────────────────────────
def _font(size):
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


FONT_S, FONT_M, FONT_L = _font(15), _font(20), _font(28)


def jpeg_bytes(img, quality=70):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return buf.getvalue()


def render_gate_frame(walkers, t, done_codes, title_time):
    """Vẽ cảnh cổng trường 1280x720: học sinh đi từ trái sang phải, khung xanh khi đã điểm danh."""
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (34, 41, 54))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 470, W, H], fill=(62, 70, 82))                  # sân / lối đi
    for x in range(0, W, 80):
        d.line([(x, 470), (x - 60, H)], fill=(74, 82, 95), width=2)
    d.rectangle([590, 120, 690, 470], outline=(120, 130, 145), width=6)   # khung cổng
    d.text((598, 92), "CỔNG A1", font=FONT_M, fill=(200, 210, 225))

    for w in walkers:
        x = w["x0"] + w["speed"] * t
        if x < -80 or x > W + 80:
            continue
        y = w["y"]
        scale = 0.75 + (y - 300) / 600
        bw, bh = int(70 * scale), int(190 * scale)
        shirt = (230, 235, 240) if w["uniform_ok"] else (196, 60, 60)
        d.ellipse([x - bw * 0.28, y - bh * 0.62, x + bw * 0.28, y - bh * 0.30], fill=(232, 196, 160))   # đầu
        d.rectangle([x - bw / 2, y - bh * 0.30, x + bw / 2, y + bh * 0.10], fill=shirt)                  # áo
        d.rectangle([x - bw / 2.4, y + bh * 0.10, x + bw / 2.4, y + bh * 0.38], fill=(30, 50, 95))       # quần
        recognized = w["code"] in done_codes
        if w.get("stranger"):
            color, label = (230, 60, 60), "NGƯỜI LẠ"
        elif recognized:
            color, label = ((60, 210, 110) if w["uniform_ok"] else (240, 170, 40)), f'{w["name"]} • {w["code"]}'
        else:
            color, label = (170, 180, 195), "Đang xác minh..."
        fx0, fy0 = x - bw * 0.36, y - bh * 0.70
        d.rectangle([fx0, fy0, x + bw * 0.36, y - bh * 0.24], outline=color, width=3)
        tw = d.textlength(label, font=FONT_S)
        d.rectangle([fx0, fy0 - 22, fx0 + tw + 10, fy0], fill=color)
        d.text((fx0 + 5, fy0 - 20), label, font=FONT_S, fill=(15, 20, 30))

    d.rectangle([0, 0, W, 46], fill=(8, 13, 26))
    d.text((16, 8), f"MÔ PHỎNG CAMERA CỔNG • {title_time}", font=FONT_M, fill=(56, 189, 248))
    d.text((W - 330, 8), f"Đã điểm danh: {len(done_codes)}/{sum(1 for w in walkers if not w.get('stranger'))}",
           font=FONT_M, fill=(52, 211, 153))
    return img


def proof_image_b64(stu, uniform_ok):
    img = Image.new("RGB", (320, 240), (24, 32, 48))
    d = ImageDraw.Draw(img)
    d.ellipse([110, 30, 210, 130], fill=(232, 196, 160))
    d.rectangle([90, 130, 230, 240], fill=(230, 235, 240) if uniform_ok else (196, 60, 60))
    d.rectangle([0, 0, 320, 28], fill=(8, 13, 26))
    d.text((8, 5), f'{stu["student_code"]} • {stu["full_name"]}', font=FONT_S, fill=(56, 189, 248))
    return "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes(img, 60)).decode()


# ─────────────────────────────────────────────────────────────────────────────
# 3. KỊCH BẢN MÔ PHỎNG
# ─────────────────────────────────────────────────────────────────────────────
async def push_frames(client, base, school_id, cam_id, secret, walkers, done_codes, stop_evt, stats):
    t0 = time.perf_counter()
    while not stop_evt.is_set():
        t = time.perf_counter() - t0
        img = render_gate_frame(walkers, t, done_codes, datetime.now().strftime("%H:%M:%S"))
        try:
            r = await client.post(f"{base}/api/v1/s/{school_id}/cameras/{cam_id}/frame",
                                  content=jpeg_bytes(img), headers={"X-Camera-Secret": secret,
                                                                    "Content-Type": "image/jpeg"})
            stats["frames_ok" if r.status_code == 200 else "frames_err"] += 1
        except Exception:
            stats["frames_err"] += 1
        await asyncio.sleep(1 / 6)


async def send_sync(client, base, school_id, payload, delay, results, done_codes, tag):
    await asyncio.sleep(delay)
    t = time.perf_counter()
    try:
        r = await client.post(f"{base}/api/v1/s/{school_id}/attendance/sync", json=payload)
        ms = (time.perf_counter() - t) * 1000
        body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text}
        ok = r.status_code == 200
        if ok and payload.get("student_code") and body.get("status") not in ("not_found", "security_alert"):
            done_codes.add(payload["student_code"])
        results.append({"tag": tag, "code": payload.get("student_code"), "http": r.status_code,
                        "ms": ms, "resp": body.get("status"), "check": body.get("check_status") or body.get("attendance_status"),
                        "detail": body.get("violation_details") or body.get("message") or body.get("detail")})
    except Exception as e:
        results.append({"tag": tag, "code": payload.get("student_code"), "http": 0,
                        "ms": (time.perf_counter() - t) * 1000, "resp": "ERROR", "check": None, "detail": str(e)})


async def run_simulation(args):
    date_only = datetime.now().strftime("%Y-%m-%d")
    school_id, cam_id, secret, students, demo_pw = seed_demo_school(args.students)
    reset_today(school_id, date_only)
    n = len(students)
    rnd = random.Random(args.seed)

    # Phân vai: ~15% sai đồng phục, ~15% đi trễ (đợt sau 07:15), 2 em quét thẻ QR
    idx = list(range(n))
    rnd.shuffle(idx)
    uniform_bad = set(idx[: max(1, n * 15 // 100)])
    late = set(idx[max(1, n * 15 // 100): max(2, n * 30 // 100)])
    qr_users = set(idx[max(2, n * 30 // 100): max(2, n * 30 // 100) + 2])
    dup_targets = idx[:3]                       # gửi trùng để kiểm tra chống điểm danh 2 lần

    walkers = []
    for i, s in enumerate(students):
        walkers.append({"code": s["student_code"], "name": s["full_name"].split()[-1],
                        "x0": -60 - rnd.uniform(0, 420), "y": rnd.uniform(380, 640),
                        "speed": rnd.uniform(110, 170), "uniform_ok": i not in uniform_bad})
    walkers.append({"code": "STRANGER", "name": "?", "x0": -300, "y": 520, "speed": 130,
                    "uniform_ok": True, "stranger": True})

    print(f"\n🏫 {SCHOOL_NAME} (school_id={school_id}) • camera #{cam_id} • {n} học sinh")
    print(f"   Máy chủ: {args.base_url}")
    if demo_pw:
        print(f"   👤 Tài khoản xem Dashboard: {DEMO_HEADMASTER} / {demo_pw}  (hãy lưu lại, chỉ in 1 lần)")
    print(f"   🎥 Mở camera trực tiếp: {args.base_url}/app/index.html?school_id={school_id}&view=view-cameras")
    if args.watch > 0:
        print(f"   ⏳ Chờ {args.watch}s để bạn mở Dashboard trước khi đoàn học sinh tới cổng...")

    results, done_codes = [], set()
    frame_stats = {"frames_ok": 0, "frames_err": 0}
    stop_evt = asyncio.Event()
    limits = httpx.Limits(max_connections=60, max_keepalive_connections=30)
    async with httpx.AsyncClient(timeout=20, limits=limits) as client:
        try:
            await client.get(f"{args.base_url}/health/live", timeout=5)
        except Exception as e:
            print(f"\n❌ Không kết nối được máy chủ {args.base_url}: {e}")
            return 2

        frame_task = asyncio.create_task(
            push_frames(client, args.base_url, school_id, cam_id, secret, walkers, done_codes, stop_evt, frame_stats))
        await asyncio.sleep(args.watch)

        print(f"\n🚶 {n} học sinh tới cổng cùng lúc (trong cửa sổ {args.window:.1f}s)...")
        tasks = []
        t_start = time.perf_counter()
        for i, s in enumerate(students):
            uniform_ok = i not in uniform_bad
            hh, mm = (7, rnd.randint(16, 24)) if i in late else (7, rnd.randint(2, 14))
            payload = {
                "station_secret_key": secret,
                "student_code": s["student_code"],
                "timestamp": f"{date_only}T{hh:02d}:{mm:02d}:{rnd.randint(0, 59):02d}",
                "direction": "IN",
                "check_type": "QR_SCAN" if i in qr_users else "FACE_AI",
                "uniform_status": "OK" if uniform_ok else "VIOLATION",
                "spoof_status": "PASSED",
                "confidence_score": round(rnd.uniform(0.86, 0.99), 3),
                "proof_image_base64": proof_image_b64(s, uniform_ok),
            }
            if i in qr_users:
                payload["student_qr_token"] = s["qr_token"]
            if not uniform_ok:
                payload["violation_reason"] = "Không mặc đồng phục / thiếu phù hiệu"
            delay = rnd.uniform(0, args.window)
            tasks.append(send_sync(client, args.base_url, school_id, payload, delay, results, done_codes, "check-in"))
            if i in dup_targets:   # camera bắt lại cùng em đó 0.5s sau → phải bị chặn trùng
                dup = dict(payload, proof_image_base64=None)
                tasks.append(send_sync(client, args.base_url, school_id, dup, delay + 0.5, results, done_codes, "trùng lặp"))
        tasks.append(send_sync(client, args.base_url, school_id, {
            "station_secret_key": secret, "student_code": "STRANGER", "status": "STRANGER",
            "timestamp": f"{date_only}T07:10:30", "violation_reason": "Người lạ không có trong CSDL",
        }, rnd.uniform(0, args.window), results, done_codes, "người lạ"))

        await asyncio.gather(*tasks)
        wall = time.perf_counter() - t_start
        await asyncio.sleep(max(0.0, args.linger))
        stop_evt.set()
        await frame_task

    # ── 4. KIỂM TRA LẠI CƠ SỞ DỮ LIỆU ──
    conn = get_db()
    try:
        logs = [dict(r) for r in conn.execute(
            "SELECT s.student_code, a.status, a.uniform_status, a.check_type, a.timestamp, a.points_deducted "
            "FROM attendance_logs a JOIN students s ON s.id=a.student_id "
            "WHERE a.school_id=? AND a.date_only=? AND a.direction='IN'", (school_id, date_only))]
        alerts = conn.execute("SELECT COUNT(*) FROM security_alerts WHERE school_id=? AND date_only=?",
                              (school_id, date_only)).fetchone()[0]
    finally:
        conn.close()

    checkins = [r for r in results if r["tag"] == "check-in"]
    lat = sorted(r["ms"] for r in checkins)
    per_code = {}
    for lg in logs:
        per_code[lg["student_code"]] = per_code.get(lg["student_code"], 0) + 1
    dups_in_db = {c: k for c, k in per_code.items() if k > 1}
    missing = [s["student_code"] for s in students if s["student_code"] not in per_code]

    print("\n" + "─" * 92)
    print(f"{'Mã HS':<9}{'Loại':<11}{'HTTP':<6}{'Trễ (ms)':>9}  {'Kết quả':<20}{'Ghi chú'}")
    print("─" * 92)
    for r in sorted(results, key=lambda x: (x["code"] or "", x["tag"])):
        note = (str(r["detail"] or "")[:40])
        print(f"{(r['code'] or '-'):<9}{r['tag']:<11}{r['http']:<6}{r['ms']:>9.0f}  {str(r['resp'] or r['check']):<20}{note}")
    print("─" * 92)

    on_time = sum(1 for lg in logs if lg["status"] == "ON_TIME")
    late_n = sum(1 for lg in logs if lg["status"] == "LATE")
    viol = sum(1 for lg in logs if lg["uniform_status"] == "VIOLATION")
    dup_blocked = sum(1 for r in results if r["tag"] == "trùng lặp" and r["resp"] == "already_checked_in")
    errors = [r for r in results if r["http"] != 200]

    print("\n📊 KẾT QUẢ MÔ PHỎNG")
    print(f"   • Gửi {len(checkins)} lượt điểm danh đồng thời trong {wall:.2f}s "
          f"(thông lượng ≈ {len(checkins) / wall:.1f} lượt/giây)")
    if lat:
        p95 = lat[min(len(lat) - 1, int(round(0.95 * (len(lat) - 1))))]
        print(f"   • Độ trễ máy chủ: trung vị {statistics.median(lat):.0f} ms • p95 {p95:.0f} ms • tối đa {lat[-1]:.0f} ms")
    print(f"   • Đã lưu vào CSDL: {len(per_code)}/{n} học sinh  "
          f"(Đúng giờ {on_time} • Đi trễ {late_n} • Sai đồng phục {viol})")
    print(f"   • Chống điểm danh 2 lần: {dup_blocked}/{len(dup_targets)} lượt trùng bị chặn • "
          f"bản ghi trùng trong CSDL: {len(dups_in_db)}")
    print(f"   • Cảnh báo người lạ: {alerts}")
    print(f"   • Khung hình camera đẩy lên Dashboard: {frame_stats['frames_ok']} OK, {frame_stats['frames_err']} lỗi")

    passed = not errors and not missing and not dups_in_db and dup_blocked == len(dup_targets) and alerts >= 1
    if errors:
        print(f"   ⚠️ {len(errors)} yêu cầu lỗi: " + "; ".join(f"{e['code']}:{e['http']} {e['detail']}" for e in errors[:5]))
    if missing:
        print(f"   ⚠️ Thiếu trong CSDL: {missing}")
    print(f"\n{'✅ ĐẠT' if passed else '❌ CHƯA ĐẠT'} — mô phỏng {n} học sinh qua cổng cùng lúc.\n")

    out = ROOT / "scripts" / "simulate_crowd_gate_last_run.json"
    out.write_text(json.dumps({"school_id": school_id, "students": n, "wall_seconds": wall,
                               "results": results, "db_logs": logs, "alerts": alerts,
                               "passed": passed}, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if passed else 1


def main():
    ap = argparse.ArgumentParser(description="Mô phỏng nhiều học sinh qua camera cổng trường cùng lúc.")
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--students", type=int, default=20)
    ap.add_argument("--window", type=float, default=3.0, help="Số giây cả đoàn đi qua cổng (mặc định 3s)")
    ap.add_argument("--watch", type=float, default=0.0, help="Chờ N giây trước khi đoàn tới (để mở Dashboard xem)")
    ap.add_argument("--linger", type=float, default=4.0, help="Tiếp tục phát khung hình N giây sau khi điểm danh xong")
    ap.add_argument("--seed", type=int, default=20)
    ap.add_argument("--cleanup", action="store_true", help="Xóa toàn bộ dữ liệu trường mô phỏng")
    args = ap.parse_args()
    if args.cleanup:
        cleanup()
        return 0
    return asyncio.run(run_simulation(args))


if __name__ == "__main__":
    sys.exit(main())
