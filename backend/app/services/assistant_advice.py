"""
app/services/assistant_advice.py — Gợi ý giải pháp để học sinh không đi muộn, không vi phạm nề nếp.

Dùng cho trợ lý AI:
  • Khi có AI: khối GỢI Ý THAM KHẢO được đưa vào lời nhắc để AI bám vào, không tự bịa.
  • Khi chưa có AI: trả thẳng nội dung này.

Lời khuyên là lời khuyên CHUNG, chỉ dựa vào chủ đề câu hỏi (đi muộn / đồng phục / vắng)
và người hỏi: học sinh (nói trực tiếp), phụ huynh (cách đồng hành), giáo viên (biện pháp
giáo dục tích cực). KHÔNG dùng dữ liệu điểm danh của học sinh nào. Không phán xét, không
đề xuất kỷ luật.
"""
from __future__ import annotations

import re
from typing import Dict, List

ADVICE_PATTERN = re.compile(
    r"giải pháp|lời khuyên|khuyên|gợi ý|biện pháp|khắc phục|cải thiện|tiến bộ|"
    r"(làm sao|làm thế nào|cách nào|cách) (để )?(con |em |mình |tôi |cháu )?(không|bớt|hết|đỡ|tránh|đi học đúng|dậy sớm|đúng giờ)|"
    r"hay (bị )?(đi )?(học )?(muộn|trễ|vắng|quên)|thường xuyên (bị )?(đi )?(muộn|trễ|vắng)|"
    r"bị trừ điểm nhiều|điểm nề nếp thấp|hay vi phạm|vi phạm nhiều|phải làm (gì|sao)|nên làm gì",
    re.IGNORECASE,
)


def is_advice_question(q: str) -> bool:
    return bool(ADVICE_PATTERN.search(q or ""))


def topics_of(q: str) -> List[str]:
    q = (q or "").lower()
    t = []
    if re.search(r"muộn|trễ|dậy|đúng giờ|sớm|báo thức|ngủ", q):
        t.append("late")
    if re.search(r"đồng phục|áo|quần|giày|dép|thẻ|khăn|phù hiệu", q):
        t.append("uniform")
    if re.search(r"vắng|nghỉ|bỏ học|trốn", q):
        t.append("absent")
    return t


# ─── Thư viện giải pháp chung ────────────────────────────────────────────────
TIPS: Dict[str, Dict[str, List[str]]] = {
    "late": {
        "STUDENT": [
            "Ngủ trước 22h30 và cất điện thoại ra xa giường 30 phút trước khi ngủ — thiếu ngủ là lý do rất hay gặp khiến dậy muộn.",
            "Đặt 2 báo thức cách nhau 5 phút, để điện thoại xa giường để buộc phải đứng dậy tắt.",
            "Tính ngược giờ: giờ vào lớp − thời gian đi đường − 15 phút dự phòng = giờ phải ra khỏi nhà/phòng.",
            "Chuẩn bị cặp sách, đồng phục, thẻ học sinh từ tối hôm trước.",
            "Ăn sáng nhanh gọn hoặc mang theo; tránh vừa ăn vừa lướt điện thoại.",
            "Nếu ở nội trú: rủ bạn cùng phòng nhắc nhau dậy, tắm rửa xen kẽ để không chờ nhau.",
            "Thử thách 2 tuần không đi muộn, tự đánh dấu mỗi ngày làm được; xem tiến bộ ở mục \"Nề Nếp Của Tôi\".",
        ],
        "PARENT": [
            "Cùng con thống nhất giờ đi ngủ và giờ cất điện thoại buổi tối (nên trước 22h30).",
            "Cùng con tính ngược giờ ra khỏi nhà: giờ vào lớp − thời gian đi đường − 15 phút dự phòng.",
            "Nhắc con chuẩn bị đồ dùng, đồng phục từ tối hôm trước.",
            "Nếu gia đình đưa đón: thống nhất giờ xuất phát cố định, đặc biệt vào ngày con hay muộn.",
            "Khen khi con tiến bộ (theo dõi ở mục \"Nề Nếp Của Con\"); tránh trách mắng trước mặt người khác.",
            "Nếu con muộn do lý do chính đáng (ốm, việc gia đình), hãy \"Nộp Đơn Xin Nghỉ Cho Con\" hoặc báo GVCN để được ghi nhận đúng.",
        ],
        "TEACHER": [
            "Trò chuyện riêng với em (không phê bình trước lớp) để tìm nguyên nhân: thiếu ngủ, đường xa, việc nhà, sức khoẻ…",
            "Cùng em đặt mục tiêu nhỏ (ví dụ: 1 tuần không muộn) và ghi nhận khi em đạt được.",
            "Phân công bạn cùng bàn/cùng phòng nội trú nhắc nhau buổi sáng.",
            "Trao đổi với phụ huynh để thống nhất giờ ngủ, giờ xuất phát.",
            "Nếu muộn tập trung một ngày trong tuần: hỏi về lịch sinh hoạt/đưa đón của ngày đó.",
        ],
    },
    "uniform": {
        "STUDENT": [
            "Treo sẵn bộ đồng phục cho hôm sau từ tối hôm trước; kiểm tra lịch đồng phục theo thứ trong tuần.",
            "Để thẻ học sinh/phù hiệu cố định trong một ngăn cặp, không chuyển qua lại.",
            "Có ít nhất 2 bộ đồng phục để xoay vòng khi giặt; nếu thiếu, báo GVCN để được hỗ trợ.",
        ],
        "PARENT": [
            "Giúp con chuẩn bị đủ đồng phục để xoay vòng khi giặt.",
            "Dán lịch đồng phục theo thứ ở chỗ dễ thấy trong nhà.",
            "Nếu gia đình khó khăn về đồng phục, liên hệ GVCN — nhà trường thường có hỗ trợ.",
        ],
        "TEACHER": [
            "Nhắc lịch đồng phục cuối mỗi buổi học, đặc biệt trước ngày có đồng phục đặc biệt.",
            "Kiểm tra xem em có thiếu đồng phục do hoàn cảnh không, để đề xuất hỗ trợ.",
        ],
    },
    "absent": {
        "STUDENT": [
            "Khi ốm hoặc có việc, nhờ phụ huynh nộp đơn xin nghỉ trước để không bị tính vắng không phép.",
            "Nếu có chuyện khó nói khiến bạn không muốn đến lớp, hãy tìm GVCN hoặc thầy cô tư vấn — bạn không phải tự giải quyết một mình.",
            "Hỏi bạn cùng lớp chép lại bài hôm vắng để không bị hổng kiến thức.",
        ],
        "PARENT": [
            "Khi con nghỉ, hãy \"Nộp Đơn Xin Nghỉ Cho Con\" trên trang web ngay trong ngày.",
            "Hỏi han nhẹ nhàng nếu con hay muốn nghỉ: chuyện học, bạn bè, sức khoẻ.",
            "Liên hệ GVCN sớm nếu con vắng nhiều để cùng hỗ trợ.",
        ],
        "TEACHER": [
            "Liên hệ phụ huynh ngay trong ngày khi em vắng không phép (có thể dùng \"📢 1-Chạm Báo Phụ Huynh Vắng\").",
            "Vắng nhiều ngày liền là dấu hiệu nguy cơ bỏ học: nên thăm hỏi gia đình và báo BGH, tư vấn tâm lý.",
        ],
    },
}

INTRO = {
    "STUDENT": "Mình gợi ý vài cách để bạn đi học đúng giờ và giữ nề nếp tốt:",
    "PARENT": "Một số cách Quý phụ huynh có thể đồng hành cùng con:",
    "TEACHER": "Gợi ý biện pháp giáo dục tích cực cho GVCN:",
}


def _aud(role: str) -> str:
    if role == "PARENT":
        return "PARENT"
    if role == "STUDENT":
        return "STUDENT"
    return "TEACHER"


def build_advice(question: str, role: str) -> str:
    """Soạn lời khuyên CHUNG theo chủ đề câu hỏi và vai trò người hỏi — không dùng dữ liệu của học sinh nào."""
    aud = _aud(role)
    topics = topics_of(question) or ["late", "uniform"]
    out: List[str] = [INTRO[aud]]
    n = 0
    for topic in dict.fromkeys(topics):
        for tip in TIPS[topic][aud][: (7 if len(topics) == 1 else 4)]:
            n += 1
            out.append(f"{n}. {tip}")
    if aud == "STUDENT":
        out.append("Đi muộn không có nghĩa bạn là học sinh kém — chỉ cần thay đổi một chút thói quen. "
                   "Nếu có điều gì khó khăn, hãy nói với thầy cô chủ nhiệm nhé.")
    elif aud == "PARENT":
        out.append("Nếu con có khó khăn kéo dài, Quý phụ huynh nên trao đổi với giáo viên chủ nhiệm để cùng hỗ trợ.")
    else:
        out.append("Nên trò chuyện riêng với em và phụ huynh để hiểu nguyên nhân trước khi chọn biện pháp; không áp dụng kỷ luật dựa trên gợi ý này.")
    return "\n".join(out)


ADVICE_PROMPT_RULE = (
    "9. Khi được hỏi GIẢI PHÁP / LỜI KHUYÊN để không đi muộn, không vi phạm nề nếp: đưa lời khuyên CHUNG dựa vào khối "
    "GỢI Ý THAM KHẢO, KHÔNG dựa vào và không nhắc tới số liệu của học sinh nào. Đưa 3–6 việc cụ thể, làm được ngay, "
    "giọng tích cực, khích lệ. Với học sinh: nói trực tiếp, thân thiện. Với phụ huynh: cách đồng hành cùng con. "
    "Với giáo viên: biện pháp giáo dục tích cực. Không đe doạ, không đề xuất kỷ luật. Gợi ý gặp GVCN hoặc tư vấn "
    "tâm lý học đường nếu khó khăn kéo dài."
)
