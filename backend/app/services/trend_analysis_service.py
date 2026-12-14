"""
app/services/trend_analysis_service.py — Phân tích xu hướng vi phạm của học sinh.

Hai tầng:
  1. Thống kê (thuần Python, không cần AI): đếm trễ / vắng không phép / vi phạm
     đồng phục theo ngày, theo thứ trong tuần, theo tuần; chiều hướng tăng/giảm;
     chuỗi ngày vi phạm liên tiếp; và các "dấu hiệu" phát hiện bằng luật.
  2. AI (Gemini, tuỳ chọn): đọc bảng thống kê đã ẩn danh rồi viết nhận xét,
     giả thuyết nguyên nhân và đề xuất can thiệp theo đối tượng người đọc
     (giáo viên / phụ huynh / học sinh). Không có khoá API hoặc gọi lỗi thì
     dùng bản đề xuất theo luật.

Nguyên tắc dữ liệu: KHÔNG gửi tên, mã học sinh, ảnh hay số điện thoại cho AI —
chỉ gửi số liệu tổng hợp.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from app.config import GEMINI_API_KEY, GEMINI_MODEL

log = logging.getLogger("stem.trends")

WEEKDAYS_VI = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
AUDIENCES = ("TEACHER", "PARENT", "STUDENT")


# ─────────────────────────────────────────────────────────────────────────────
# 1. THỐNG KÊ
# ─────────────────────────────────────────────────────────────────────────────

def _load_daily_records(conn, school_id: int, student_ids: List[int], start: str, end: str) -> Dict[int, Dict[str, dict]]:
    """Gộp log điểm danh thành 1 bản ghi / học sinh / ngày.

    Một ngày được tính:
      - late:    có ít nhất một lượt VÀO trạng thái LATE
      - absent:  có log ABSENT và không có lượt vào hợp lệ (ON_TIME/LATE) trong ngày
      - excused: có log EXCUSED (nghỉ có phép — KHÔNG tính là vi phạm)
      - uniform: có ít nhất một lượt uniform_status = VIOLATION
    """
    if not student_ids:
        return {}
    placeholders = ",".join("?" for _ in student_ids)
    rows = conn.execute(
        f"""SELECT student_id, date_only, UPPER(COALESCE(direction,'IN')) AS direction,
                   status, uniform_status, COALESCE(late_minutes, 0) AS late_minutes
            FROM attendance_logs
            WHERE school_id=? AND student_id IN ({placeholders})
              AND date_only BETWEEN ? AND ?""",
        (school_id, *student_ids, start, end),
    ).fetchall()

    days: Dict[int, Dict[str, dict]] = defaultdict(dict)
    for r in rows:
        d = days[r["student_id"]].setdefault(r["date_only"], {
            "late": False, "absent_flag": False, "present": False,
            "excused": False, "uniform": False, "late_minutes": 0,
        })
        status = (r["status"] or "").upper()
        if status == "LATE" and r["direction"] == "IN":
            d["late"] = True
            d["late_minutes"] = max(d["late_minutes"], int(r["late_minutes"] or 0))
        if status in ("ON_TIME", "LATE") and r["direction"] == "IN":
            d["present"] = True
        if status == "ABSENT":
            d["absent_flag"] = True
        if status == "EXCUSED":
            d["excused"] = True
        if (r["uniform_status"] or "").upper() == "VIOLATION":
            d["uniform"] = True

    for per_student in days.values():
        for d in per_student.values():
            d["absent"] = d["absent_flag"] and not d["present"] and not d["excused"]
            d["violation"] = d["late"] or d["absent"] or d["uniform"]
    return days


def _trend_direction(first: int, second: int) -> str:
    """So sánh nửa đầu và nửa sau của kỳ phân tích."""
    if first == 0 and second == 0:
        return "NONE"
    if second >= first + 2 and second >= first * 1.5:
        return "INCREASING"
    if first >= second + 2 and first >= second * 1.5:
        return "DECREASING"
    return "STABLE"


TREND_LABEL_VI = {
    "NONE": "không có vi phạm",
    "INCREASING": "đang tăng",
    "DECREASING": "đang giảm",
    "STABLE": "ổn định",
}


def _summarize_student(day_map: Dict[str, dict], start: date, end: date) -> Dict[str, Any]:
    dates = sorted(day_map)
    late_days = [d for d in dates if day_map[d]["late"]]
    absent_days = [d for d in dates if day_map[d]["absent"]]
    uniform_days = [d for d in dates if day_map[d]["uniform"]]
    excused_days = [d for d in dates if day_map[d]["excused"]]
    violation_days = [d for d in dates if day_map[d]["violation"]]

    def weekday_counter(ds: List[str]) -> Dict[str, int]:
        c = Counter(datetime.strptime(d, "%Y-%m-%d").weekday() for d in ds)
        return {WEEKDAYS_VI[i]: c.get(i, 0) for i in range(7) if c.get(i, 0)}

    # Theo tuần (thứ Hai đầu tuần)
    weekly: Dict[str, Dict[str, int]] = {}
    cursor = start - timedelta(days=start.weekday())
    while cursor <= end:
        weekly[cursor.isoformat()] = {"late": 0, "absent": 0, "uniform": 0, "total": 0}
        cursor += timedelta(days=7)
    for d in dates:
        dd = datetime.strptime(d, "%Y-%m-%d").date()
        wk = (dd - timedelta(days=dd.weekday())).isoformat()
        bucket = weekly.setdefault(wk, {"late": 0, "absent": 0, "uniform": 0, "total": 0})
        rec = day_map[d]
        bucket["late"] += int(rec["late"])
        bucket["absent"] += int(rec["absent"])
        bucket["uniform"] += int(rec["uniform"])
        bucket["total"] += int(rec["violation"])

    # Xu hướng: chia kỳ phân tích làm 2 nửa
    mid = start + (end - start) / 2
    first_half = sum(1 for d in violation_days if datetime.strptime(d, "%Y-%m-%d").date() <= mid)
    second_half = len(violation_days) - first_half
    direction = _trend_direction(first_half, second_half)

    # Chuỗi ngày đi học liên tiếp có vi phạm (chỉ xét các ngày có dữ liệu)
    longest = current = 0
    for d in dates:
        if day_map[d]["violation"]:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    current_streak = 0
    for d in reversed(dates):
        if day_map[d]["violation"]:
            current_streak += 1
        else:
            break

    late_minutes = [day_map[d]["late_minutes"] for d in late_days if day_map[d]["late_minutes"] > 0]
    half = len(late_minutes) // 2
    late_minutes_trend = None
    if len(late_minutes) >= 4:
        a = sum(late_minutes[:half]) / half
        b = sum(late_minutes[half:]) / (len(late_minutes) - half)
        late_minutes_trend = round(b - a, 1)

    return {
        "days_with_data": len(dates),
        "counts": {
            "late": len(late_days),
            "absent_unexcused": len(absent_days),
            "uniform_violation": len(uniform_days),
            "excused": len(excused_days),
            "violation_days": len(violation_days),
        },
        "late_by_weekday": weekday_counter(late_days),
        "absent_by_weekday": weekday_counter(absent_days),
        "uniform_by_weekday": weekday_counter(uniform_days),
        "weekly": [{"week_start": k, **v} for k, v in sorted(weekly.items())],
        "trend": {
            "direction": direction,
            "label": TREND_LABEL_VI[direction],
            "first_half": first_half,
            "second_half": second_half,
        },
        "late_minutes": {
            "average": round(sum(late_minutes) / len(late_minutes), 1) if late_minutes else 0,
            "max": max(late_minutes) if late_minutes else 0,
            "change_recent_vs_earlier": late_minutes_trend,
        },
        "streak": {"longest": longest, "current": current_streak},
        "last_violation_date": violation_days[-1] if violation_days else None,
    }


def _detect_patterns(s: Dict[str, Any]) -> List[Dict[str, str]]:
    """Dấu hiệu phát hiện bằng luật — có căn cứ số liệu, dễ kiểm chứng."""
    patterns: List[Dict[str, str]] = []
    c = s["counts"]

    def weekday_focus(by_wd: Dict[str, int], total: int, kind: str, code: str):
        if total < 3:
            return
        wd, n = max(by_wd.items(), key=lambda x: x[1])
        if n >= 2 and n / total >= 0.4:
            patterns.append({
                "code": code,
                "severity": "MEDIUM",
                "text": f"{kind} tập trung vào {wd} ({n}/{total} lần).",
            })

    weekday_focus(s["late_by_weekday"], c["late"], "Đi trễ", "LATE_WEEKDAY_FOCUS")
    weekday_focus(s["absent_by_weekday"], c["absent_unexcused"], "Vắng không phép", "ABSENT_WEEKDAY_FOCUS")
    weekday_focus(s["uniform_by_weekday"], c["uniform_violation"], "Vi phạm đồng phục", "UNIFORM_WEEKDAY_FOCUS")

    if s["trend"]["direction"] == "INCREASING":
        patterns.append({
            "code": "INCREASING",
            "severity": "HIGH",
            "text": f"Số ngày vi phạm đang tăng: {s['trend']['first_half']} ngày ở nửa đầu kỳ → {s['trend']['second_half']} ngày ở nửa sau.",
        })
    elif s["trend"]["direction"] == "DECREASING":
        patterns.append({
            "code": "IMPROVING",
            "severity": "INFO",
            "text": f"Có tiến bộ: số ngày vi phạm giảm từ {s['trend']['first_half']} xuống {s['trend']['second_half']}.",
        })

    if s["streak"]["current"] >= 3:
        patterns.append({
            "code": "CURRENT_STREAK",
            "severity": "HIGH",
            "text": f"Đang vi phạm {s['streak']['current']} ngày học liên tiếp gần nhất.",
        })
    elif s["streak"]["longest"] >= 3:
        patterns.append({
            "code": "PAST_STREAK",
            "severity": "MEDIUM",
            "text": f"Từng có chuỗi {s['streak']['longest']} ngày học liên tiếp vi phạm.",
        })

    lm = s["late_minutes"]
    if lm["change_recent_vs_earlier"] is not None and lm["change_recent_vs_earlier"] >= 5:
        patterns.append({
            "code": "LATER_AND_LATER",
            "severity": "MEDIUM",
            "text": f"Thời gian trễ ngày càng dài (tăng khoảng {lm['change_recent_vs_earlier']} phút so với đầu kỳ).",
        })
    if c["late"] >= 3 and 0 < lm["average"] <= 5:
        patterns.append({
            "code": "SLIGHTLY_LATE",
            "severity": "LOW",
            "text": f"Thường chỉ trễ ít (trung bình {lm['average']} phút) — có thể do thói quen giờ giấc buổi sáng.",
        })

    if c["absent_unexcused"] >= 3:
        patterns.append({
            "code": "FREQUENT_ABSENCE",
            "severity": "HIGH",
            "text": f"Vắng không phép {c['absent_unexcused']} ngày trong kỳ.",
        })

    total_types = sum(1 for k in ("late", "absent_unexcused", "uniform_violation") if c[k] > 0)
    if total_types >= 2 and c["violation_days"] >= 4:
        patterns.append({
            "code": "MIXED_VIOLATIONS",
            "severity": "MEDIUM",
            "text": "Vi phạm nhiều loại khác nhau (trễ, vắng, đồng phục) — nên trao đổi trực tiếp để tìm nguyên nhân chung.",
        })
    return patterns


def _risk_level(s: Dict[str, Any], patterns: List[Dict[str, str]]) -> str:
    sev = {p["severity"] for p in patterns}
    v = s["counts"]["violation_days"]
    if "HIGH" in sev or v >= 8:
        return "HIGH"
    if "MEDIUM" in sev or v >= 4:
        return "MEDIUM"
    if v > 0:
        return "LOW"
    return "NONE"


def _period(days: int) -> tuple[date, date]:
    days = max(7, min(int(days), 365))
    end = date.today()
    return end - timedelta(days=days - 1), end


def compute_student_trends(conn, school_id: int, student_id: int, days: int = 60) -> Dict[str, Any]:
    start, end = _period(days)
    day_maps = _load_daily_records(conn, school_id, [student_id], start.isoformat(), end.isoformat())
    stats = _summarize_student(day_maps.get(student_id, {}), start, end)
    patterns = _detect_patterns(stats)
    return {
        "period": {"from": start.isoformat(), "to": end.isoformat(), "days": (end - start).days + 1},
        "stats": stats,
        "patterns": patterns,
        "risk_level": _risk_level(stats, patterns),
    }


def find_repeat_violators(
    conn,
    school_id: int,
    days: int = 30,
    min_violation_days: int = 3,
    class_ids: Optional[List[int]] = None,
) -> List[Dict[str, Any]]:
    """Danh sách học sinh vi phạm từ `min_violation_days` ngày trở lên trong kỳ."""
    start, end = _period(days)
    sql = """SELECT s.id, s.full_name, s.student_code, s.class_id, c.name AS class_name
             FROM students s LEFT JOIN classes c ON c.id = s.class_id
             WHERE s.school_id=? AND COALESCE(s.is_deleted,0)=0 AND COALESCE(s.is_active,1)=1"""
    params: list = [school_id]
    if class_ids is not None:
        if not class_ids:
            return []
        sql += f" AND s.class_id IN ({','.join('?' for _ in class_ids)})"
        params.extend(class_ids)
    students = conn.execute(sql, params).fetchall()
    if not students:
        return []

    day_maps = _load_daily_records(conn, school_id, [r["id"] for r in students], start.isoformat(), end.isoformat())
    result = []
    for st in students:
        dm = day_maps.get(st["id"])
        if not dm:
            continue
        stats = _summarize_student(dm, start, end)
        if stats["counts"]["violation_days"] < min_violation_days:
            continue
        patterns = _detect_patterns(stats)
        result.append({
            "student_id": st["id"],
            "full_name": st["full_name"],
            "student_code": st["student_code"],
            "class_name": st["class_name"],
            "counts": stats["counts"],
            "trend": stats["trend"],
            "streak": stats["streak"],
            "last_violation_date": stats["last_violation_date"],
            "patterns": patterns,
            "risk_level": _risk_level(stats, patterns),
        })
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "NONE": 3}
    result.sort(key=lambda x: (order[x["risk_level"]], -x["counts"]["violation_days"]))
    return result


# ─────────────────────────────────────────────────────────────────────────────
# 2. NHẬN XÉT BẰNG AI
# ─────────────────────────────────────────────────────────────────────────────

_AUDIENCE_GUIDE = {
    "TEACHER": (
        "Người đọc là giáo viên chủ nhiệm. Viết ngắn gọn, chuyên nghiệp. "
        "Đề xuất can thiệp theo bậc (nhắc nhở riêng → trao đổi phụ huynh → tư vấn tâm lý học đường) "
        "phù hợp mức độ, và soạn sẵn một tin nhắn gửi phụ huynh với giọng xây dựng, không trách móc."
    ),
    "PARENT": (
        "Người đọc là phụ huynh. Giải thích dễ hiểu, tôn trọng, không quy kết. "
        "Đưa ra gợi ý cụ thể phụ huynh có thể làm ở nhà và khi nào nên liên hệ giáo viên chủ nhiệm. "
        "Không cần soạn tin nhắn gửi phụ huynh (để chuỗi rỗng)."
    ),
    "STUDENT": (
        "Người đọc là học sinh trung học. Xưng 'bạn', giọng khích lệ, không phán xét. "
        "Ghi nhận điểm tiến bộ nếu có, đưa ra 2–3 mẹo nhỏ dễ làm, nhắc rằng có thể tìm thầy cô chủ nhiệm "
        "hoặc phòng tư vấn khi gặp khó khăn. Không cần soạn tin nhắn gửi phụ huynh (để chuỗi rỗng)."
    ),
}

_SYSTEM_RULES = (
    "Bạn là trợ lý phân tích nề nếp của một trường THPT tại Việt Nam. "
    "Chỉ dựa trên số liệu được cung cấp; không bịa thêm sự kiện. "
    "Nguyên nhân chỉ được nêu dưới dạng giả thuyết cần xác minh (dùng từ 'có thể'). "
    "Không đề xuất hình thức kỷ luật, không dùng từ ngữ xúc phạm hay gắn nhãn học sinh. "
    "Trả lời bằng tiếng Việt, đúng định dạng JSON được yêu cầu."
)

_JSON_SHAPE = {
    "summary": "2-3 câu tóm tắt xu hướng",
    "possible_causes": ["giả thuyết nguyên nhân, kèm căn cứ số liệu"],
    "recommendations": [{"step": "việc cần làm", "who": "ai thực hiện", "when": "khi nào"}],
    "parent_message_draft": "tin nhắn gửi phụ huynh hoặc chuỗi rỗng",
}

_cache: Dict[str, tuple[float, dict]] = {}
_CACHE_TTL = 6 * 3600


def _anonymized_payload(analysis: Dict[str, Any]) -> Dict[str, Any]:
    """Chỉ giữ số liệu tổng hợp — không có tên, mã, ảnh, SĐT."""
    s = analysis["stats"]
    return {
        "ky_phan_tich_ngay": analysis["period"]["days"],
        "so_ngay_co_du_lieu": s["days_with_data"],
        "so_lan": s["counts"],
        "tre_theo_thu": s["late_by_weekday"],
        "vang_theo_thu": s["absent_by_weekday"],
        "dong_phuc_theo_thu": s["uniform_by_weekday"],
        "theo_tuan": [{"tuan": w["week_start"], "tong": w["total"]} for w in s["weekly"]],
        "xu_huong": s["trend"],
        "phut_tre": s["late_minutes"],
        "chuoi_ngay_vi_pham": s["streak"],
        "dau_hieu": [p["text"] for p in analysis["patterns"]],
        "muc_do": analysis["risk_level"],
    }


def _build_prompt(payload: Dict[str, Any], audience: str) -> str:
    return (
        f"{_SYSTEM_RULES}\n\n{_AUDIENCE_GUIDE[audience]}\n\n"
        f"SỐ LIỆU (đã ẩn danh):\n{json.dumps(payload, ensure_ascii=False)}\n\n"
        f"Trả về JSON đúng cấu trúc:\n{json.dumps(_JSON_SHAPE, ensure_ascii=False)}"
    )


def rule_based_insight(analysis: Dict[str, Any], audience: str) -> Dict[str, Any]:
    """Bản nhận xét dự phòng khi không có AI."""
    s = analysis["stats"]
    c = s["counts"]
    if c["violation_days"] == 0:
        summary = "Không ghi nhận vi phạm nào trong kỳ phân tích."
    else:
        summary = (
            f"Trong {analysis['period']['days']} ngày qua có {c['violation_days']} ngày vi phạm "
            f"(trễ {c['late']}, vắng không phép {c['absent_unexcused']}, đồng phục {c['uniform_violation']}); "
            f"xu hướng {s['trend']['label']}."
        )
    codes = {p["code"] for p in analysis["patterns"]}
    causes = []
    if "LATE_WEEKDAY_FOCUS" in codes or "ABSENT_WEEKDAY_FOCUS" in codes:
        causes.append("Có thể liên quan đến lịch sinh hoạt hoặc việc đưa đón vào một ngày cố định trong tuần.")
    if "SLIGHTLY_LATE" in codes:
        causes.append("Có thể do thói quen ngủ muộn hoặc chuẩn bị buổi sáng chưa kịp.")
    if "INCREASING" in codes or "CURRENT_STREAK" in codes:
        causes.append("Có thể học sinh đang gặp khó khăn mới (gia đình, sức khoẻ, bạn bè) — cần trao đổi để xác minh.")

    level = analysis["risk_level"]
    if audience == "TEACHER":
        recs = [{"step": "Nhắc nhở riêng, hỏi han nguyên nhân", "who": "GVCN", "when": "Trong tuần này"}]
        if level in ("MEDIUM", "HIGH"):
            recs.append({"step": "Trao đổi với phụ huynh, thống nhất cách hỗ trợ", "who": "GVCN", "when": "Trong 3 ngày"})
        if level == "HIGH":
            recs.append({"step": "Giới thiệu gặp tư vấn tâm lý học đường", "who": "GVCN + tư vấn viên", "when": "Sau khi trao đổi phụ huynh"})
        msg = (
            "Kính gửi Quý phụ huynh, nhà trường ghi nhận gần đây em có một số ngày "
            f"chưa đảm bảo nề nếp ({summary}). Rất mong được trao đổi cùng gia đình để cùng hỗ trợ em. Trân trọng."
        ) if c["violation_days"] else ""
    elif audience == "PARENT":
        recs = [
            {"step": "Trò chuyện nhẹ nhàng với con về giờ giấc buổi sáng", "who": "Phụ huynh", "when": "Tối nay"},
            {"step": "Liên hệ giáo viên chủ nhiệm nếu con có khó khăn", "who": "Phụ huynh", "when": "Khi cần"},
        ]
        msg = ""
    else:
        recs = [
            {"step": "Chuẩn bị đồ dùng, đồng phục từ tối hôm trước", "who": "Bạn", "when": "Mỗi tối"},
            {"step": "Đặt báo thức sớm hơn 15 phút", "who": "Bạn", "when": "Từ ngày mai"},
            {"step": "Tìm thầy cô chủ nhiệm nếu có chuyện khó nói", "who": "Bạn", "when": "Bất cứ lúc nào"},
        ]
        msg = ""
    return {
        "source": "rule_based",
        "summary": summary,
        "possible_causes": causes,
        "recommendations": recs,
        "parent_message_draft": msg,
    }


def _call_gemini(prompt: str) -> Dict[str, Any]:
    from google import genai
    from google.genai import types

    api_key = GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")
    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.3,
        ),
    )
    data = json.loads(resp.text)
    if not isinstance(data, dict) or "summary" not in data:
        raise ValueError("AI trả về sai cấu trúc")
    return {
        "source": "gemini",
        "summary": str(data.get("summary", "")),
        "possible_causes": [str(x) for x in data.get("possible_causes", [])][:6],
        "recommendations": [r for r in data.get("recommendations", []) if isinstance(r, dict)][:6],
        "parent_message_draft": str(data.get("parent_message_draft", "") or ""),
    }


async def generate_ai_insight(analysis: Dict[str, Any], audience: str = "TEACHER") -> Dict[str, Any]:
    """Nhận xét bằng Gemini (có cache 6 giờ); lỗi hoặc thiếu khoá → bản theo luật."""
    audience = audience if audience in AUDIENCES else "TEACHER"
    # Không có vi phạm thì không tốn lượt gọi AI
    if analysis["stats"]["counts"]["violation_days"] == 0:
        return rule_based_insight(analysis, audience)
    if not (GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")):
        return rule_based_insight(analysis, audience)

    payload = _anonymized_payload(analysis)
    key = hashlib.sha256((audience + json.dumps(payload, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < _CACHE_TTL:
        return hit[1]

    try:
        loop = asyncio.get_running_loop()
        result = await asyncio.wait_for(
            loop.run_in_executor(None, _call_gemini, _build_prompt(payload, audience)),
            timeout=30,
        )
    except Exception as e:
        log.warning(f"[TRENDS] Gọi Gemini lỗi ({e}) — dùng nhận xét theo luật.")
        return rule_based_insight(analysis, audience)

    if len(_cache) > 500:
        _cache.clear()
    _cache[key] = (time.time(), result)
    return result
