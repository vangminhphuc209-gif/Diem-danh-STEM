# -*- coding: utf-8 -*-
"""
backend/app/routers/discipline_criteria.py
TIÊU CHÍ CHẤM ĐIỂM THI ĐUA NỀ NẾP & TRỪ ĐIỂM
SỞ GD&ĐT LAI CHÂU — TRƯỜNG PTDTNT THPT TỈNH LAI CHÂU
Áp dụng: Phần I.1 (Chuyên cần & Giờ giấc) và Phần I.2 (Trang phục, Tác phong & Giao tiếp)
"""

LAICHAU_DISCIPLINE_CRITERIA = [
    {
        "category_id": "I.1",
        "category_name": "I.1 Chuyên cần và giờ giấc (10 điểm)",
        "max_score": 10.0,
        "items": [
            {
                "code": "I.1.1",
                "title": "Đi học, vào tiết hoặc tập trung muộn dưới 5 phút",
                "points": 0.5,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.1.2",
                "title": "Đi muộn từ 5 phút trở lên",
                "points": 1.0,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.1.3",
                "title": "Nghỉ học có lý do nhưng không thực hiện đúng thủ tục xin phép",
                "points": 1.0,
                "unit": "học sinh/buổi"
            },
            {
                "code": "I.1.4",
                "title": "Nghỉ học không phép",
                "points": 3.0,
                "unit": "học sinh/buổi",
                "blocks_excellent": True
            },
            {
                "code": "I.1.5",
                "title": "Bỏ tiết, trốn tiết (có mặt ở trường nhưng không vào học)",
                "points": 3.0,
                "unit": "học sinh/tiết",
                "blocks_excellent": True
            },
            {
                "code": "I.1.6",
                "title": "Tự ý rời khỏi lớp trong giờ học",
                "points": 1.0,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.1.7",
                "title": "Không tham gia chào cờ, sinh hoạt lớp hoặc hoạt động bắt buộc",
                "points": 2.0,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.1.8",
                "title": "Giả mạo lý do, giấy xin phép hoặc nhờ người khác điểm danh",
                "points": 5.0,
                "unit": "học sinh/lần",
                "blocks_excellent": True
            }
        ]
    },
    {
        "category_id": "I.2",
        "category_name": "I.2 Trang phục, tác phong và giao tiếp (8 điểm)",
        "max_score": 8.0,
        "items": [
            {
                "code": "I.2.1",
                "title": "Không mặc đúng đồng phục theo quy định",
                "points": 1.0,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.2.2",
                "title": "Không đeo thẻ học sinh",
                "points": 0.5,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.2.3",
                "title": "Đầu tóc, trang phục, trang sức không phù hợp",
                "points": 1.0,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.2.4",
                "title": "Nói tục, chửi bậy, có lời nói hoặc hành vi thiếu văn hóa",
                "points": 2.0,
                "unit": "học sinh/lần"
            },
            {
                "code": "I.2.5",
                "title": "Thiếu lễ phép; không chấp hành yêu cầu chính đáng của giáo viên, nhân viên",
                "points": 3.0,
                "unit": "học sinh/lần (3-5đ)"
            },
            {
                "code": "I.2.6",
                "title": "Xúc phạm danh dự, nhân phẩm; có hành vi kỳ thị người khác",
                "points": 5.0,
                "unit": "học sinh/lần (5-10đ)"
            }
        ]
    }
]


def evaluate_class_ranking(discipline_score: float, violations_list: list) -> dict:
    """
    Xếp loại thi đua tuần chuẩn theo Mục VIII văn bản trường PTDTNT THPT Tỉnh Lai Châu:
      - 95 - 100 : Xuất sắc
      - 85 - 94  : Tốt
      - 70 - 84  : Khá
      - 50 - 69  : Trung bình
      - Dưới 50  : Chưa đạt
    Kèm điều kiện loại trừ:
      - Nghỉ học không phép / bỏ tiết / trốn tiết: Không xếp loại Xuất sắc.
    """
    has_moderate = False
    mod_reasons = []

    for v in violations_list:
        txt = (v.get("violation_details") or v.get("penalty_reason") or "").lower()
        if any(k in txt for k in ["nghỉ học không phép", "bỏ tiết", "trốn tiết", "giả mạo"]):
            has_moderate = True
            mod_reasons.append(v.get("violation_details") or "Nghỉ học không phép / Bỏ tiết")

    score = max(0.0, min(100.0, round(float(discipline_score), 1)))

    if score >= 95.0:
        if has_moderate:
            rank_title = "Tốt"
            badge = "TỐT (Hạ từ Xuất sắc do có HS nghỉ không phép/bỏ tiết)"
            is_demoted = True
            reason = "Có học sinh vi phạm chuyên cần (Nghỉ không phép / Bỏ tiết)"
        else:
            rank_title = "Xuất sắc"
            badge = "XUẤT SẮC"
            is_demoted = False
            reason = "Đạt tiêu chuẩn thi đua Xuất sắc"
    elif score >= 85.0:
        rank_title = "Tốt"
        badge = "TỐT"
        is_demoted = False
        reason = "Đạt tiêu chuẩn thi đua Tốt"
    elif score >= 70.0:
        rank_title = "Khá"
        badge = "KHÁ"
        is_demoted = False
        reason = "Đạt tiêu chuẩn thi đua Khá"
    elif score >= 50.0:
        rank_title = "Trung bình"
        badge = "TRUNG BÌNH"
        is_demoted = False
        reason = "Mức độ thực hiện nề nếp Trung bình"
    else:
        rank_title = "Chưa đạt"
        badge = "CHƯA ĐẠT"
        is_demoted = False
        reason = "Vi phạm nhiều lỗi, chưa đạt nề nếp thi đua"

    return {
        "score": score,
        "rank_title": rank_title,
        "rank_badge": badge,
        "is_demoted": is_demoted,
        "demoted_reason": reason
    }
