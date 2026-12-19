# -*- coding: utf-8 -*-
"""
Generator for 4-page Electronic Poster (KHKT 2026-2027)
Complies strictly with Phu luc VII (CV 4706/SGDDT-KTQLCLGD dated 23/10/2026):
- Exactly 4 slides (16:9 widescreen, 13.333 x 7.5 in)
- Slide 1: Muc tieu + Phuong phap nghien cuu
- Slide 2: Qua trinh thuc hien
- Slide 3: Ket qua thuc nghiem
- Slide 4: Y nghia / Ket luan + Huong phat trien
- NO school name, NO student name, NO unit name
- NO URLs, NO links, NO QR codes
- NO unrelated logos/graphics, NO human faces
- Full citation below every chart, diagram, and table
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.chart.data import CategoryChartData
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml

# ---------------------------------------------------------------------------
# Color Palette (Modern STEM / Edge AI / High Contrast)
# ---------------------------------------------------------------------------
PRIMARY = RGBColor(0x0F, 0x3D, 0x3E)       # Deep Forest Teal (anchor)
PRIMARY_DARK = RGBColor(0x09, 0x28, 0x29)  # Deeper Teal
TEAL = RGBColor(0x0F, 0x76, 0x6E)          # Secondary Teal
TEAL_MID = RGBColor(0x14, 0x8F, 0x85)      # Medium Teal
MINT_BG = RGBColor(0xE6, 0xF4, 0xF1)       # Soft Mint card fill
MINT_BORDER = RGBColor(0xB8, 0xDE, 0xD8)   # Subtle Mint border
LIGHT_GRAY = RGBColor(0xF4, 0xF7, 0xF6)    # Subtle neutral fill
BORDER_GRAY = RGBColor(0xCB, 0xD5, 0xE1)   # Card/Table divider
AMBER = RGBColor(0xD9, 0x77, 0x06)         # Accent Amber Gold
AMBER_BG = RGBColor(0xFE, 0xF3, 0xC7)      # Soft Amber tint
AMBER_BORDER = RGBColor(0xF5, 0xC4, 0x69)  # Soft Amber border
CORAL = RGBColor(0xC2, 0x41, 0x0C)         # Not met / Alert accent
CORAL_BG = RGBColor(0xFF, 0xED, 0xE5)      # Soft Coral tint
SLATE = RGBColor(0x64, 0x74, 0x8B)         # Inconclusive / muted
TEXT_DARK = RGBColor(0x1E, 0x29, 0x3B)     # Main body text
TEXT_MUTED = RGBColor(0x47, 0x55, 0x69)    # Captions / secondary text
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_HEAD = "Cambria"
FONT_BODY = "Calibri"

PROJECT_TITLE = (
    "EduSAMS – Hệ thống điểm danh thông minh thông qua nhận diện khuôn mặt "
    "và kiểm tra việc thực hiện nội quy của học sinh"
)
FIELD_LABEL = "LĨNH VỰC: MÁY TÍNH"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color=WHITE):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_color=None, line_color=None, line_pt=0.75,
             rounded=False, radius=0.04):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded and len(shp.adjustments) > 0:
        shp.adjustments[0] = radius
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_circle(slide, x, y, d, fill_color, text="", font_size=12, text_color=WHITE, bold=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    shp.line.fill.background()
    shp.shadow.inherit = False
    if text:
        tf = shp.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = text
        r.font.name = FONT_BODY
        r.font.size = Pt(font_size)
        r.font.bold = bold
        r.font.color.rgb = text_color
    return shp


def add_text(slide, x, y, w, h, text, font_name=FONT_BODY, size=11, color=TEXT_DARK,
             bold=False, italic=False, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
             line_spacing=1.15, margin=0):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def add_rich_text(slide, x, y, w, h, paragraphs_spec, valign=MSO_ANCHOR.TOP, margin=0):
    """
    paragraphs_spec: list of dicts:
      {"runs": [(text, size, color, bold, italic, font_name?)...],
       "align": PP_ALIGN.LEFT, "space_after": 3, "line_spacing": 1.15}
    """
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    for i, ps in enumerate(paragraphs_spec):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ps.get("align", PP_ALIGN.LEFT)
        p.space_after = Pt(ps.get("space_after", 2))
        p.line_spacing = ps.get("line_spacing", 1.15)
        for run_spec in ps["runs"]:
            txt, size, color, bold, italic = run_spec[:5]
            fname = run_spec[5] if len(run_spec) > 5 else FONT_BODY
            r = p.add_run()
            r.text = txt
            r.font.name = fname
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color
    return tb


def add_header_footer(slide, page_num, section_subtitle):
    set_slide_bg(slide, WHITE)
    # Header banner
    add_rect(slide, 0, 0, 13.333, 1.00, fill_color=PRIMARY)
    add_text(
        slide, 0.5, 0.14, 9.7, 0.72, PROJECT_TITLE,
        font_name=FONT_HEAD, size=18.5, color=WHITE, bold=True,
        valign=MSO_ANCHOR.MIDDLE, line_spacing=1.12
    )
    # Right badge: Field
    badge = add_rect(slide, 10.55, 0.20, 2.28, 0.30, fill_color=AMBER, rounded=True, radius=0.35)
    tf = badge.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = FIELD_LABEL
    r.font.name = FONT_BODY
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = WHITE

    add_text(
        slide, 10.35, 0.55, 2.48, 0.30,
        f"Trang {page_num}/4  ·  {section_subtitle}",
        font_name=FONT_BODY, size=10, color=MINT_BG, bold=False,
        align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE
    )

    # Subtle bottom footer line + text
    add_rect(slide, 0.5, 7.12, 12.333, 0.012, fill_color=BORDER_GRAY)
    add_text(
        slide, 0.5, 7.16, 8.5, 0.24,
        "EduSAMS  ·  Lĩnh vực: Máy tính  ·  Poster điện tử dự thi",
        size=8.5, color=TEXT_MUTED, italic=False, valign=MSO_ANCHOR.MIDDLE
    )
    add_text(
        slide, 10.5, 7.16, 2.333, 0.24,
        f"Trang {page_num} / 4",
        size=8.5, color=TEXT_MUTED, bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE
    )


def add_section_heading(slide, x, y, num_str, title_str, w=5.6):
    add_circle(slide, x, y + 0.02, 0.40, AMBER, text=num_str, font_size=12, text_color=WHITE)
    add_text(
        slide, x + 0.50, y, w - 0.50, 0.44, title_str,
        font_name=FONT_HEAD, size=20.5, color=PRIMARY, bold=True, valign=MSO_ANCHOR.MIDDLE
    )


def add_arrow_right(slide, x, y, w=0.22, h=0.22, color=AMBER):
    shp = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_arrow_down(slide, x, y, w=0.18, h=0.16, color=AMBER):
    shp = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def set_cell_border(cell, top=None, bottom=None, left=None, right=None):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for tag, spec in [("a:lnL", left), ("a:lnR", right), ("a:lnT", top), ("a:lnB", bottom)]:
        existing = tcPr.find(qn(tag))
        if existing is not None:
            tcPr.remove(existing)
        if spec is None:
            el = parse_xml(f'<{tag} xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="0"><a:noFill/></{tag}>')
        else:
            color_hex, w_emu = spec
            el = parse_xml(
                f'<{tag} xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="{w_emu}" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{color_hex}"/></a:solidFill>'
                f'<a:prstDash val="solid"/></{tag}>'
            )
        tcPr.append(el)


def style_cell(cell, text, size=9.2, bold=False, italic=False, color=TEXT_DARK,
               bg=None, align=PP_ALIGN.LEFT, pad_lr=0.07, pad_tb=0.03):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(pad_lr)
    cell.margin_right = Inches(pad_lr)
    cell.margin_top = Inches(pad_tb)
    cell.margin_bottom = Inches(pad_tb)
    if bg is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
    else:
        cell.fill.background()
    p = cell.text_frame.paragraphs[0]
    p.alignment = align
    p.line_spacing = 1.08
    r = p.add_run()
    r.text = text
    r.font.name = FONT_BODY
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color


def add_caption(slide, x, y, w, text, align=PP_ALIGN.LEFT):
    add_text(
        slide, x, y, w, 0.24, text,
        size=8.3, color=TEXT_MUTED, italic=True, align=align, line_spacing=1.05
    )


# ---------------------------------------------------------------------------
# SLIDE 1: MUC TIEU & PHUONG PHAP NGHIEN CUU
# ---------------------------------------------------------------------------
def build_slide_1(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_footer(slide, 1, "Mục tiêu & Phương pháp")

    # Left Column: 01 Mục tiêu (x=0.5, w=5.65)
    add_section_heading(slide, 0.5, 1.22, "01", "Mục tiêu nghiên cứu", w=5.65)

    add_text(slide, 0.5, 1.76, 5.65, 0.26, "Vấn đề thực tiễn cần giải quyết",
             size=12, color=TEAL, bold=True)

    problems = [
        ("1", "Điểm danh, kiểm tra trang phục thủ công",
         "Cờ đỏ và giám thị quan sát bằng mắt tại cổng: tốn công sức, dễ bỏ sót giờ cao điểm, "
         "thiếu nhất quán và không lưu ảnh minh chứng khi cần đối soát."),
        ("2", "Thiết bị chấm công truyền thống đơn năng",
         "Thẻ từ, vân tay dễ gây ùn tắc, có thể quẹt hộ và không hỗ trợ kiểm tra nội quy trang phục "
         "hoặc cảnh báo người lạ."),
        ("3", "Giải pháp Camera AI đám mây chưa phù hợp",
         "Chi phí thuê bao định kỳ cao, phụ thuộc kết nối Internet và đưa ảnh khuôn mặt học sinh "
         "lên máy chủ bên thứ ba."),
    ]
    py = 2.08
    for num, head, desc in problems:
        add_rect(slide, 0.5, py, 5.65, 0.90, fill_color=LIGHT_GRAY, line_color=BORDER_GRAY,
                 line_pt=0.6, rounded=True, radius=0.06)
        add_circle(slide, 0.66, py + 0.25, 0.38, TEAL, text=num, font_size=12)
        add_rich_text(slide, 1.18, py + 0.09, 4.80, 0.72, [
            {"runs": [(head, 11.2, PRIMARY, True, False)], "space_after": 2, "line_spacing": 1.1},
            {"runs": [(desc, 9.8, TEXT_DARK, False, False)], "space_after": 0, "line_spacing": 1.12},
        ], valign=MSO_ANCHOR.MIDDLE)
        py += 1.00

    # Research question box
    add_rect(slide, 0.5, 5.14, 5.65, 0.92, fill_color=AMBER_BG, line_color=AMBER_BORDER,
             line_pt=1.0, rounded=True, radius=0.06)
    add_rich_text(slide, 0.68, 5.20, 5.30, 0.80, [
        {"runs": [
            ("Câu hỏi nghiên cứu:  ", 10.8, PRIMARY, True, False),
            ("Có thể xây dựng một hệ thống chạy hoàn toàn trên máy tính phổ thông (không GPU, "
             "không dịch vụ AI đám mây) để tự động điểm danh khuôn mặt, chống giả mạo và kiểm tra "
             "trang phục theo lịch tuần hay không?", 10.3, TEXT_DARK, False, True)
        ], "line_spacing": 1.16}
    ], valign=MSO_ANCHOR.MIDDLE)

    # Quantitative targets (3x2 grid)
    add_text(slide, 0.5, 6.14, 5.65, 0.24, "Mục tiêu định lượng đặt ra",
             size=11, color=TEAL, bold=True)
    targets = [
        ("≥ 20 FPS", "Tốc độ luồng AI"),
        ("< 100 ms", "Độ trễ / khung"),
        ("≥ 95 %", "Định danh đúng"),
        ("≥ 90 %", "Trang phục đúng"),
        ("Chặn 2D", "Giả mạo ảnh/màn"),
        ("100 %", "Đồng bộ bù LAN"),
    ]
    for idx, (val, lbl) in enumerate(targets):
        col = idx % 3
        row = idx // 3
        tx = 0.5 + col * 1.92
        ty = 6.40 + row * 0.34
        add_rect(slide, tx, ty, 1.80, 0.29, fill_color=MINT_BG, line_color=TEAL,
                 line_pt=0.8, rounded=True, radius=0.30)
        add_rich_text(slide, tx + 0.04, ty, 1.72, 0.29, [
            {"runs": [
                (f"{val}  ", 9.0, PRIMARY, True, False),
                (lbl, 7.8, TEXT_MUTED, False, False),
            ], "align": PP_ALIGN.CENTER}
        ], valign=MSO_ANCHOR.MIDDLE)

    # Subtle vertical divider
    add_rect(slide, 6.40, 1.25, 0.014, 5.65, fill_color=BORDER_GRAY)

    # Right Column: 02 Phương pháp nghiên cứu (x=6.65, w=6.18)
    add_section_heading(slide, 6.65, 1.22, "02", "Phương pháp nghiên cứu", w=6.18)

    # Architecture diagram (4 blocks)
    arch_blocks = [
        ("Camera IP", "Cổng trường\n(luồng RTSP)", MINT_BG, PRIMARY, MINT_BORDER),
        ("Trạm xử lý biên", "Máy tính phổ thông\n(chỉ dùng CPU)", PRIMARY, WHITE, PRIMARY),
        ("Máy chủ LAN", "FastAPI + SQLite\n(lưu cục bộ)", MINT_BG, PRIMARY, MINT_BORDER),
        ("Người dùng", "Web quản lý &\nỨng dụng phụ huynh", MINT_BG, PRIMARY, MINT_BORDER),
    ]
    bx = 6.65
    bw = 1.38
    bh = 0.94
    by = 1.82
    for i, (title, sub, bg, fg, bdr) in enumerate(arch_blocks):
        add_rect(slide, bx, by, bw, bh, fill_color=bg, line_color=bdr, line_pt=1.0,
                 rounded=True, radius=0.08)
        sub_c = MINT_BG if bg == PRIMARY else TEXT_MUTED
        add_rich_text(slide, bx + 0.06, by + 0.08, bw - 0.12, bh - 0.16, [
            {"runs": [(title, 10.2, fg, True, False)], "align": PP_ALIGN.CENTER, "space_after": 3},
            {"runs": [(sub, 8.6, sub_c, False, False)], "align": PP_ALIGN.CENTER, "line_spacing": 1.12},
        ], valign=MSO_ANCHOR.MIDDLE)
        if i < 3:
            add_arrow_right(slide, bx + bw + 0.025, by + 0.37, w=0.17, h=0.20, color=AMBER)
        bx += bw + 0.22

    add_caption(slide, 6.65, 2.80, 6.18,
                "Hình 1. Sơ đồ khối kiến trúc hệ thống được tạo bởi Microsoft PowerPoint và do học sinh tự thiết kế.")

    # 5 processing modules on Edge Station
    add_text(slide, 6.65, 3.08, 6.18, 0.26, "5 mô-đun xử lý chính trên trạm biên (CPU)",
             size=12, color=TEAL, bold=True)

    modules = [
        ("Nhận diện khuôn mặt:", "YuNet phát hiện mặt, SFace trích vector đặc trưng; so khớp cosine "
                                 "kèm luật Top1 − Top2 ≥ 0,12 và bỏ phiếu qua nhiều khung hình."),
        ("Chống giả mạo 2D:", "MiniFASNetV2 phân biệt khuôn mặt thật với ảnh in, màn hình điện thoại; "
                              "tự điều chỉnh ngưỡng khi camera chuyển hồng ngoại ban đêm."),
        ("Kiểm tra trang phục:", "YOLOv8n-pose định vị vai–hông; kết hợp phân tích màu HSV (áo đơn sắc) "
                                 "và MobileNetV2 TFLite tự huấn luyện (trang phục dân tộc)."),
        ("Giám sát ống kính:", "Phát hiện tình trạng che khuất camera và gửi cảnh báo kèm ảnh minh chứng."),
        ("Lưu đệm ngoại tuyến:", "Hàng đợi SQLite lưu bản ghi + ảnh khi mất mạng, tự đồng bộ bù theo lô."),
    ]
    add_rect(slide, 6.65, 3.36, 6.18, 2.18, fill_color=LIGHT_GRAY, line_color=BORDER_GRAY,
             line_pt=0.6, rounded=True, radius=0.05)
    add_rich_text(
        slide, 6.82, 3.44, 5.84, 2.02,
        [
            {"runs": [("▪  ", 9.6, AMBER, True, False),
                      (k + " ", 9.7, PRIMARY, True, False),
                      (v, 9.5, TEXT_DARK, False, False)],
             "space_after": 4.5, "line_spacing": 1.12}
            for k, v in modules
        ],
        valign=MSO_ANCHOR.MIDDLE
    )

    # Mini Hybrid Uniform Flow Diagram
    add_text(slide, 6.65, 5.62, 6.18, 0.22, "Quy trình kiểm tra trang phục kết hợp theo lịch tuần",
             size=10.5, color=TEAL, bold=True)
    # 3 day branches + output
    branches = [
        ("Thứ 2", "MobileNetV2\n(Dân tộc)", PRIMARY, WHITE),
        ("Thứ 3, 5, 6", "Phân tích HSV\n(Đồng phục)", TEAL, WHITE),
        ("Thứ 4, 7", "Tự do\n(Bỏ qua)", SLATE, WHITE),
    ]
    fx = 6.65
    for day, method, bg, fg in branches:
        add_rect(slide, fx, 5.88, 1.42, 0.50, fill_color=bg, rounded=True, radius=0.10)
        add_rich_text(slide, fx + 0.04, 5.90, 1.34, 0.46, [
            {"runs": [(day, 8.6, AMBER_BG if bg != SLATE else WHITE, True, False)], "align": PP_ALIGN.CENTER, "space_after": 1},
            {"runs": [(method, 7.9, fg, False, False)], "align": PP_ALIGN.CENTER, "line_spacing": 1.05},
        ], valign=MSO_ANCHOR.MIDDLE)
        fx += 1.50
    add_arrow_right(slide, 11.15, 6.03, w=0.18, h=0.20, color=AMBER)
    add_rect(slide, 11.37, 5.88, 1.46, 0.50, fill_color=MINT_BG, line_color=TEAL, line_pt=0.9,
             rounded=True, radius=0.10)
    add_rich_text(slide, 11.41, 5.90, 1.38, 0.46, [
        {"runs": [("OK / FAIL / UNCLEAR", 8.2, PRIMARY, True, False)], "align": PP_ALIGN.CENTER, "space_after": 1},
        {"runs": [("Kèm ảnh minh chứng", 7.6, TEXT_MUTED, False, False)], "align": PP_ALIGN.CENTER},
    ], valign=MSO_ANCHOR.MIDDLE)
    add_caption(slide, 6.65, 6.43, 6.18,
                "Hình 2. Sơ đồ luồng kiểm tra trang phục được tạo bởi Microsoft PowerPoint và do học sinh tự thiết kế.")

    # Evaluation method note
    add_rect(slide, 6.65, 6.68, 6.18, 0.34, fill_color=MINT_BG, line_color=MINT_BORDER,
             line_pt=0.7, rounded=True, radius=0.18)
    add_rich_text(slide, 6.80, 6.69, 5.88, 0.32, [
        {"runs": [
            ("Đánh giá: ", 8.8, PRIMARY, True, False),
            ("đo 10 tiêu chí định lượng trên dữ liệu thật; phép thử bỏ-một-ảnh (LOO); "
             "mô phỏng ngắt mạng 2 phút & che ống kính.", 8.7, TEXT_DARK, False, False)
        ], "line_spacing": 1.05}
    ], valign=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# SLIDE 2: QUA TRINH THUC HIEN
# ---------------------------------------------------------------------------
def build_slide_2(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_footer(slide, 2, "Quá trình thực hiện")

    add_section_heading(slide, 0.5, 1.22, "03", "Quá trình thực hiện", w=12.0)

    # 5-step horizontal timeline
    steps = [
        ("1", "Khảo sát thực trạng",
         "Quan sát việc điểm danh, kiểm tra trang phục và giờ đóng cổng; xác định yêu cầu kỹ thuật.", TEAL),
        ("2", "Thiết kế & chọn phương án",
         "So sánh giải pháp bằng ma trận trọng số: xử lý tại biên, HSV cho áo đơn sắc, học sâu cho dân tộc.", TEAL),
        ("3", "Thu thập dữ liệu",
         "Ảnh khuôn mặt đăng ký (6 góc/HS, có phiếu đồng ý); 224 ảnh trang phục gốc để huấn luyện.", TEAL),
        ("4", "Chế tạo & lắp đặt",
         "Lập trình trạm camera, máy chủ LAN, web & app; lắp camera IP tại cổng kiểm soát.", TEAL),
        ("5", "Thử nghiệm & cải tiến",
         "Vận hành thật tại cổng, ghi log, sửa lỗi nhiều vòng; đo 10 tiêu chí ngày 08/12/2026.", AMBER),
    ]
    # Connecting bar behind circles
    add_rect(slide, 1.65, 2.02, 9.95, 0.04, fill_color=MINT_BORDER)

    sx = 0.5
    sw = 2.30
    gap = 0.208
    for num, title, desc, c_color in steps:
        cx = sx + sw / 2 - 0.21
        add_circle(slide, cx, 1.83, 0.42, c_color, text=num, font_size=13)
        add_rect(slide, sx, 2.36, sw, 1.28, fill_color=MINT_BG if c_color == TEAL else AMBER_BG,
                 line_color=MINT_BORDER if c_color == TEAL else AMBER_BORDER,
                 line_pt=0.8, rounded=True, radius=0.06)
        add_rich_text(slide, sx + 0.14, 2.46, sw - 0.28, 1.08, [
            {"runs": [(title, 11.2, PRIMARY, True, False)], "align": PP_ALIGN.LEFT, "space_after": 4, "line_spacing": 1.1},
            {"runs": [(desc, 9.5, TEXT_DARK, False, False)], "align": PP_ALIGN.LEFT, "line_spacing": 1.14},
        ], valign=MSO_ANCHOR.TOP)
        sx += sw + gap

    add_caption(slide, 0.5, 3.69, 12.33,
                "Hình 3. Sơ đồ quy trình thiết kế kỹ thuật 5 bước được tạo bởi Microsoft PowerPoint và do học sinh tự thực hiện.")

    # Bottom Left: Iterative Improvements Table
    add_text(slide, 0.5, 3.98, 7.65, 0.25, "Các vòng cải tiến kỹ thuật khi chạy thực tế tại cổng",
             size=12.5, color=TEAL, bold=True)

    rows_data = [
        ("Vấn đề phát hiện khi chạy thật", "Giải pháp khắc phục"),
        ("Nhiều HS qua cổng cùng lúc: nhận nhầm, trùng",
         "Theo dõi từng đối tượng; chỉ chốt tên khi đủ 6 phiếu qua nhiều khung"),
        ("Camera hồng ngoại ban đêm: báo nhầm giả mạo",
         "Tự động đổi ngưỡng khi ảnh mất màu; bổ sung kiểm tra viền ảnh in"),
        ("Khung hình trống tự điểm danh / báo lỗi",
         "Chỉ kích hoạt chốt khi có người thật và khuôn mặt ổn định"),
        ("Áo trắng đồng phục bị báo sai màu",
         "Hiệu chỉnh ngưỡng HSV; áp dụng lịch đồng phục theo thứ và buổi"),
        ("Lệch múi giờ trạm – máy chủ: tính muộn sai",
         "Thống nhất chuẩn giờ Việt Nam (UTC+7) trên toàn hệ thống"),
    ]
    tbl_shape = slide.shapes.add_table(len(rows_data), 2, Inches(0.5), Inches(4.28), Inches(7.70), Inches(2.26))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(3.38)
    tbl.columns[1].width = Inches(4.32)
    row_heights = [0.34, 0.39, 0.39, 0.39, 0.39, 0.39]
    for r_idx, (c0, c1) in enumerate(rows_data):
        tbl.rows[r_idx].height = Inches(row_heights[r_idx])
        is_hdr = r_idx == 0
        bg = PRIMARY if is_hdr else (WHITE if r_idx % 2 == 1 else LIGHT_GRAY)
        fg = WHITE if is_hdr else TEXT_DARK
        style_cell(tbl.cell(r_idx, 0), c0, size=9.0 if not is_hdr else 9.4,
                   bold=is_hdr, color=fg, bg=bg, pad_lr=0.09, pad_tb=0.03)
        style_cell(tbl.cell(r_idx, 1), c1, size=9.0 if not is_hdr else 9.4,
                   bold=is_hdr, color=fg, bg=bg, pad_lr=0.09, pad_tb=0.03)
        for col_i in (0, 1):
            set_cell_border(
                tbl.cell(r_idx, col_i),
                top=("CBD5E1", 6350), bottom=("CBD5E1", 6350),
                left=("CBD5E1", 6350), right=("CBD5E1", 6350)
            )
    add_caption(slide, 0.5, 6.72, 7.70,
                "Bảng 1. Tổng hợp các vòng cải tiến kỹ thuật từ nhật ký vận hành thực tế do học sinh tự thực hiện.")

    # Bottom Right: Gate Camera Mounting Schematic (VECTOR, NO FACES!)
    add_text(slide, 8.48, 3.98, 4.35, 0.25, "Mô phỏng bố trí trạm camera tại cổng",
             size=12.5, color=TEAL, bold=True)

    panel = add_rect(slide, 8.48, 4.28, 4.35, 1.68, fill_color=LIGHT_GRAY,
                     line_color=BORDER_GRAY, line_pt=0.9, rounded=True, radius=0.06)

    # Gate pillar (left)
    add_rect(slide, 8.70, 4.58, 0.26, 1.14, fill_color=PRIMARY)
    add_text(slide, 8.58, 5.74, 0.52, 0.18, "Cổng", size=7.5, color=TEXT_MUTED,
             bold=True, align=PP_ALIGN.CENTER)

    # Camera housing mounted on pillar
    add_rect(slide, 8.95, 4.64, 0.34, 0.18, fill_color=AMBER, rounded=True, radius=0.15)
    add_text(slide, 8.96, 4.37, 1.60, 0.20, "Camera IP (RTSP) · 2,2–2,5 m",
             size=7.6, color=PRIMARY, bold=True)

    # Scanning cone (right triangle pointing right-down)
    cone = slide.shapes.add_shape(MSO_SHAPE.RIGHT_TRIANGLE, Inches(9.28), Inches(4.76), Inches(1.50), Inches(0.94))
    cone.fill.solid()
    cone.fill.fore_color.rgb = MINT_BG
    cone.line.color.rgb = TEAL
    cone.line.width = Pt(0.8)
    cone.shadow.inherit = False

    # Ground line
    add_rect(slide, 8.64, 5.72, 4.02, 0.025, fill_color=TEXT_MUTED)
    add_text(slide, 9.48, 5.18, 1.32, 0.40, "Vùng nhận diện\n1,5 – 3,0 m",
             size=7.9, color=PRIMARY, bold=True, align=PP_ALIGN.CENTER, line_spacing=1.08)

    # LAN arrow to Edge PC box
    add_arrow_right(slide, 10.88, 5.00, w=0.22, h=0.20, color=AMBER)
    add_text(slide, 10.80, 4.80, 0.40, 0.18, "LAN", size=7.0, color=AMBER,
             bold=True, align=PP_ALIGN.CENTER)

    # Edge PC + Local Server box
    add_rect(slide, 11.16, 4.64, 1.50, 0.96, fill_color=PRIMARY, rounded=True, radius=0.08)
    add_rich_text(slide, 11.22, 4.71, 1.38, 0.82, [
        {"runs": [("Trạm biên CPU", 8.6, WHITE, True, False)], "align": PP_ALIGN.CENTER, "space_after": 2},
        {"runs": [("FastAPI + SQLite\nBộ đệm ngoại tuyến\nKhông dùng GPU", 7.3, MINT_BG, False, False)],
         "align": PP_ALIGN.CENTER, "line_spacing": 1.15},
    ], valign=MSO_ANCHOR.MIDDLE)

    add_caption(slide, 8.48, 6.00, 4.35,
                "Hình 4. Sơ đồ bố trí camera (PowerPoint, không chứa ảnh mặt người).")

    # 3 verified data stat chips
    stats = [
        ("1.309", "mẫu khuôn mặt\nđã đăng ký"),
        ("4.056", "lượt điểm danh\nthực tế"),
        ("224", "ảnh trang phục\ngốc (dân tộc & khác)"),
    ]
    stx = 8.48
    for num, lbl in stats:
        add_rect(slide, stx, 6.29, 1.38, 0.66, fill_color=AMBER_BG, line_color=AMBER_BORDER,
                 line_pt=0.8, rounded=True, radius=0.08)
        add_rich_text(slide, stx + 0.04, 6.32, 1.30, 0.60, [
            {"runs": [(num, 15.5, PRIMARY, True, False)], "align": PP_ALIGN.CENTER, "space_after": 1},
            {"runs": [(lbl, 7.6, TEXT_DARK, False, False)], "align": PP_ALIGN.CENTER, "line_spacing": 1.05},
        ], valign=MSO_ANCHOR.MIDDLE)
        stx += 1.485


# ---------------------------------------------------------------------------
# SLIDE 3: KET QUA THUC NGHIEM
# ---------------------------------------------------------------------------
def build_slide_3(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_footer(slide, 3, "Kết quả thực nghiệm")

    add_section_heading(slide, 0.5, 1.16, "04", "Kết quả thực nghiệm", w=4.5)
    add_text(
        slide, 5.10, 1.24, 7.73, 0.28,
        "Đo ngày 08/12/2026 trên máy tính phổ thông (Core i5-12450HX, 12 luồng, RAM 15,7 GB, không GPU).",
        size=9.5, color=TEXT_MUTED, italic=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE
    )

    # Top row: 5 KPI Callout Cards (highlighting strongest real verified metrics)
    kpis = [
        ("99,8 %", "khung có độ trễ < 100 ms", "TB 33,9 ms · p95 50,9 ms", PRIMARY, WHITE, AMBER, MINT_BG),
        ("0,6 %", "tỉ lệ gán nhầm tên", "4/682 lượt · 71/77 chờ xác minh", MINT_BG, PRIMARY, PRIMARY, TEXT_MUTED),
        ("97,8 %", "trang phục dân tộc", "45/46 ảnh tách riêng · 27,2 ms", MINT_BG, PRIMARY, PRIMARY, TEXT_MUTED),
        ("0 / 641", "báo giả che khuất", "phát hiện 73 % · cảnh báo 5,0 s", MINT_BG, PRIMARY, PRIMARY, TEXT_MUTED),
        ("100 %", "đồng bộ bù ngoại tuyến", "120/120 bản ghi · trong 75,7 s", MINT_BG, PRIMARY, PRIMARY, TEXT_MUTED),
    ]
    kx = 0.5
    kw = 2.345
    kgap = 0.152
    for val, lbl, sub, bg, fg, val_c, sub_c in kpis:
        add_rect(slide, kx, 1.62, kw, 0.96, fill_color=bg,
                 line_color=None if bg == PRIMARY else MINT_BORDER, line_pt=0.85,
                 rounded=True, radius=0.08)
        add_rich_text(slide, kx + 0.12, 1.68, kw - 0.24, 0.84, [
            {"runs": [(val, 22, val_c, True, False)], "space_after": 1, "line_spacing": 1.04},
            {"runs": [(lbl, 9.2, fg, True, False)], "space_after": 1, "line_spacing": 1.08},
            {"runs": [(sub, 7.8, sub_c, False, False)], "space_after": 0, "line_spacing": 1.06},
        ], valign=MSO_ANCHOR.MIDDLE)
        kx += kw + kgap

    # Middle Left: Native Column Chart (Accuracy by Head Pose Angle)
    add_text(slide, 0.5, 2.68, 6.45, 0.24, "Độ chính xác định danh khuôn mặt theo góc chụp (ảnh đơn, %)",
             size=11.0, color=TEAL, bold=True)

    chart_data = CategoryChartData()
    chart_data.categories = ["Ngẩng", "Nghiêng", "Chính diện", "Cúi", "Quay trái", "Quay phải"]
    chart_data.add_series("Đúng (%)", (97.3, 97.3, 87.7, 84.8, 83.5, 78.6))

    cf = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.45), Inches(2.90), Inches(6.50), Inches(1.88), chart_data
    )
    ch = cf.chart
    ch.has_legend = False
    ch.has_title = False
    plot = ch.plots[0]
    plot.gap_width = 72
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.show_value = True
    dl.number_format = '0.0"%"'
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.name = FONT_BODY
    dl.font.size = Pt(8.8)
    dl.font.bold = True
    dl.font.color.rgb = PRIMARY

    ser = ch.series[0]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = TEAL

    val_ax = ch.value_axis
    val_ax.minimum_scale = 0.0
    val_ax.maximum_scale = 115.0
    val_ax.major_unit = 25.0
    val_ax.has_major_gridlines = True
    val_ax.major_gridlines.format.line.color.rgb = BORDER_GRAY
    val_ax.major_gridlines.format.line.width = Pt(0.5)
    val_ax.tick_labels.font.name = FONT_BODY
    val_ax.tick_labels.font.size = Pt(8.0)
    val_ax.tick_labels.font.color.rgb = TEXT_MUTED
    val_ax.format.line.fill.background()

    cat_ax = ch.category_axis
    cat_ax.has_major_gridlines = False
    cat_ax.tick_labels.font.name = FONT_BODY
    cat_ax.tick_labels.font.size = Pt(8.6)
    cat_ax.tick_labels.font.color.rgb = TEXT_DARK
    cat_ax.format.line.color.rgb = BORDER_GRAY

    add_caption(slide, 0.5, 4.77, 6.45,
                "Hình 5. Biểu đồ tạo bởi Microsoft PowerPoint từ số liệu học sinh tự đo (phép thử LOO, 120 HS, 682 lượt).")

    # Honest safety insight box directly below chart
    add_rect(slide, 0.5, 4.98, 6.42, 0.42, fill_color=AMBER_BG, line_color=AMBER_BORDER,
             line_pt=0.75, rounded=True, radius=0.14)
    add_rich_text(slide, 0.62, 5.00, 6.18, 0.38, [
        {"runs": [
            ("Điểm mạnh an toàn: ", 8.4, PRIMARY, True, False),
            ("71/77 lượt bỏ sót được giữ ở “đang xác minh” (không gán nhầm tên). Nếu bỏ luật Top1 − Top2, "
             "nhầm tăng từ ", 8.1, TEXT_DARK, False, False),
            ("0,6 % → ~5,6 %", 8.1, CORAL, True, False),
            (". Chạy thật tại cổng có thêm bỏ phiếu 6 khung liên tiếp.", 8.1, TEXT_DARK, False, False),
        ], "line_spacing": 1.07}
    ], valign=MSO_ANCHOR.MIDDLE)

    # Middle Right: Native Doughnut Chart (10 Criteria Status)
    add_text(slide, 7.20, 2.68, 5.63, 0.24, "Đánh giá 10 tiêu chí thiết kế (6/10 đạt hoặc đạt 1 phần)",
             size=11.0, color=TEAL, bold=True)

    d_data = CategoryChartData()
    d_data.categories = ["Đạt", "Đạt 1 phần", "Chưa đạt", "Chưa KL"]
    d_data.add_series("Số tiêu chí", (4, 2, 3, 1))

    dcf = slide.shapes.add_chart(
        XL_CHART_TYPE.DOUGHNUT, Inches(7.12), Inches(2.90), Inches(2.46), Inches(1.86), d_data
    )
    dch = dcf.chart
    dch.has_legend = False
    dch.has_title = False
    dplot = dch.plots[0]
    dplot.has_data_labels = True
    dplot.data_labels.show_value = True
    dplot.data_labels.font.name = FONT_BODY
    dplot.data_labels.font.size = Pt(11)
    dplot.data_labels.font.bold = True
    dplot.data_labels.font.color.rgb = WHITE

    dcolors = [TEAL, AMBER, CORAL, SLATE]
    for idx, clr in enumerate(dcolors):
        pt = dch.series[0].points[idx]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = clr

    # Clean legend beside doughnut
    leg_items = [
        (TEAL, "Đạt (4):", "Độ trễ; tài nguyên; dân tộc; đồng bộ bù"),
        (AMBER, "Đạt một phần (2):", "Ghi ảnh 7,6 ms; che khuất 73 %"),
        (CORAL, "Chưa đạt (3):", "13,7 FPS; mặt 88,1 %; đồng phục 57,1 %"),
        (SLATE, "Chưa kết luận (1):", "Giả mạo 2D (chặn 2/2, nhầm 0,15 %)"),
    ]
    ly = 3.06
    for clr, head, txt in leg_items:
        add_circle(slide, 9.66, ly + 0.05, 0.16, clr)
        add_rich_text(slide, 9.89, ly - 0.02, 2.94, 0.36, [
            {"runs": [(head + " ", 8.6, PRIMARY, True, False), (txt, 8.1, TEXT_DARK, False, False)],
             "line_spacing": 1.06}
        ], valign=MSO_ANCHOR.MIDDLE)
        ly += 0.40

    add_caption(slide, 7.20, 4.77, 5.63,
                "Hình 6. Biểu đồ tạo bởi Microsoft PowerPoint từ kết quả 10 tiêu chí do học sinh tự đo.")

    # Verified resource & stability highlight strip
    add_rect(slide, 7.20, 4.98, 5.63, 0.42, fill_color=MINT_BG, line_color=MINT_BORDER,
             line_pt=0.75, rounded=True, radius=0.14)
    add_rich_text(slide, 7.32, 5.00, 5.39, 0.38, [
        {"runs": [
            ("Vận hành ổn định: ", 8.4, PRIMARY, True, False),
            ("CPU TB ", 8.1, TEXT_DARK, False, False),
            ("39,4 %", 8.1, PRIMARY, True, False),
            (" · RAM ổn định ", 8.1, TEXT_DARK, False, False),
            ("700 MB", 8.1, PRIMARY, True, False),
            (" (đỉnh 754 MB, 10 phút không tăng dần); ghi ảnh ", 8.1, TEXT_DARK, False, False),
            ("7,6 ms", 8.1, PRIMARY, True, False),
            (" (~11 % chu kỳ khung 15 FPS, không rớt khung).", 8.1, TEXT_DARK, False, False),
        ], "line_spacing": 1.07}
    ], valign=MSO_ANCHOR.MIDDLE)

    # Bottom: Compact 2-side table of ALL 10 experimental criteria (100% honest)
    left_rows = [
        ("STT", "Hạng mục", "Kết quả đo thực tế", "Đánh giá"),
        ("01", "Tốc độ luồng AI (≥20 FPS)", "TB 13,7 FPS (10,2–17,6)", "Chưa đạt"),
        ("02", "Độ trễ khuôn mặt (<100 ms)", "TB 33,9 ms (99,8 % <100 ms)", "Đạt"),
        ("03", "Chặn luồng ghi ảnh (0 ms)", "TB 7,6 ms (~11 % chu kỳ)", "1 phần"),
        ("04", "Tài nguyên (CPU / RAM)", "CPU 39,4 % · RAM 700 MB", "Đạt"),
        ("05", "Định danh ảnh đơn (≥95%)", "88,1 % (nhầm 0,6 %)", "Chưa đạt"),
    ]
    right_rows = [
        ("STT", "Hạng mục", "Kết quả đo thực tế", "Đánh giá"),
        ("06", "Đồng phục đơn sắc (≥90%)", "Precision 57,1 % (16/28)", "Chưa đạt"),
        ("07", "Trang phục dân tộc (≥90%)", "97,8 % (45/46 ảnh val)", "Đạt"),
        ("08", "Chống giả mạo 2D", "Chặn 2/2; nhầm 0,15 %", "Chưa KL"),
        ("09", "Phát hiện che khuất", "73 % (0 báo giả/641 khung)", "1 phần"),
        ("10", "Lưu đệm & đồng bộ bù", "120/120 bản ghi (75,7 s)", "Đạt"),
    ]

    status_style = {
        "Đạt": (MINT_BG, TEAL),
        "1 phần": (AMBER_BG, AMBER),
        "Chưa đạt": (CORAL_BG, CORAL),
        "Chưa KL": (LIGHT_GRAY, SLATE),
    }

    for tx, data_rows in [(0.5, left_rows), (6.77, right_rows)]:
        ts = slide.shapes.add_table(6, 4, Inches(tx), Inches(5.48), Inches(6.06), Inches(1.38))
        t = ts.table
        widths = [0.42, 2.22, 2.42, 1.00]
        for ci, cw in enumerate(widths):
            t.columns[ci].width = Inches(cw)
        for ri, row in enumerate(data_rows):
            t.rows[ri].height = Inches(0.23)
            is_hdr = ri == 0
            for ci, val in enumerate(row):
                if is_hdr:
                    bg, fg, bld = PRIMARY, WHITE, True
                elif ci == 3:
                    bg, fg = status_style[val]
                    bld = True
                else:
                    bg = WHITE if ri % 2 == 1 else LIGHT_GRAY
                    fg = TEXT_DARK
                    bld = ci == 0
                al = PP_ALIGN.CENTER if ci in (0, 3) else PP_ALIGN.LEFT
                style_cell(t.cell(ri, ci), val, size=8.0 if not is_hdr else 8.1,
                           bold=bld, color=fg, bg=bg, align=al, pad_lr=0.05, pad_tb=0.02)
                set_cell_border(
                    t.cell(ri, ci),
                    top=("CBD5E1", 6350), bottom=("CBD5E1", 6350),
                    left=("CBD5E1", 6350), right=("CBD5E1", 6350)
                )

    add_caption(slide, 0.5, 6.90, 12.33,
                "Bảng 2. Tóm tắt số liệu thực nghiệm 10 tiêu chí do học sinh tự đo ngày 08/12/2026 trên dữ liệu thật của hệ thống.")


# ---------------------------------------------------------------------------
# SLIDE 4: Y NGHIA, KET LUAN & HUONG PHAT TRIEN
# ---------------------------------------------------------------------------
def build_slide_4(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_footer(slide, 4, "Ý nghĩa & Kết luận")

    add_section_heading(slide, 0.5, 1.22, "05", "Ý nghĩa của dự án", w=12.0)

    # 3 Meaning Cards
    meanings = [
        ("1", "Đối với nhà trường & đời sống",
         "Tự động hóa việc điểm danh, kiểm tra trang phục và cảnh báo người lạ tại cổng. "
         "Mọi kết luận đều lưu kèm ảnh minh chứng để đối soát minh bạch; phụ huynh nhận "
         "thông báo thời gian đến và rời trường của con kịp thời."),
        ("2", "Đối với học tập",
         "Vận dụng kiến thức liên môn Toán học (độ tương đồng cosine, xác suất), Tin học "
         "(AI tại biên, cơ sở dữ liệu, mạng LAN) và Vật lí (ánh sáng, không gian màu HSV) "
         "vào bài toán thực tế; rèn luyện tư duy kỹ thuật và đo đạc trung thực."),
        ("3", "Đối với khoa học – kỹ thuật",
         "Chứng minh tính khả thi của mô hình AI chạy cục bộ (Edge AI) trên máy tính phổ thông "
         "không GPU, không phụ thuộc dịch vụ đám mây. Dữ liệu sinh trắc học được giữ an toàn "
         "trong mạng nội bộ nhà trường."),
    ]
    mx = 0.5
    mw = 3.92
    for num, head, body in meanings:
        add_rect(slide, mx, 1.82, mw, 1.62, fill_color=MINT_BG, line_color=MINT_BORDER,
                 line_pt=0.9, rounded=True, radius=0.06)
        add_circle(slide, mx + 0.20, 1.99, 0.36, TEAL, text=num, font_size=11.5)
        add_text(slide, mx + 0.66, 2.00, mw - 0.80, 0.34, head,
                 font_name=FONT_BODY, size=11.8, color=PRIMARY, bold=True, valign=MSO_ANCHOR.MIDDLE)
        add_text(slide, mx + 0.20, 2.44, mw - 0.40, 0.86, body,
                 font_name=FONT_BODY, size=9.8, color=TEXT_DARK, line_spacing=1.18)
        mx += mw + 0.286

    # Bottom Left: Conclusion Dark Card
    add_rect(slide, 0.5, 3.74, 5.90, 3.12, fill_color=PRIMARY, rounded=True, radius=0.05)
    add_text(slide, 0.80, 3.94, 5.30, 0.38, "Kết luận",
             font_name=FONT_HEAD, size=20, color=AMBER, bold=True)

    conclusions = [
        ("Vận hành thực tế ổn định: ",
         "Hệ thống đã chạy thật tại cổng trên máy tính phổ thông (CPU), đáp ứng hoàn toàn 4/10 tiêu chí "
         "và đạt một phần 2/10 tiêu chí."),
        ("Ưu tiên an toàn, hạn chế quy kết oan: ",
         "Tỉ lệ gán nhầm tên chỉ 0,6 %; các trường hợp chưa chắc chắn được chuyển sang trạng thái "
         "“đang xác minh” hoặc “cần đối soát” thay vì kết luận sai."),
        ("Toàn vẹn dữ liệu khi mất mạng: ",
         "Hàng đợi SQLite lưu đệm 100 % và tự động đồng bộ bù đủ 120/120 bản ghi kèm ảnh minh chứng "
         "trong 75,7 giây sau khi có mạng lại."),
        ("Trả lời câu hỏi nghiên cứu: ",
         "Giải pháp khả thi trong điều kiện nhà trường; tuy nhiên tốc độ khung hình (13,7 FPS) và "
         "độ chính xác kiểm tra đồng phục đơn sắc (57,1 %) cần được tiếp tục tối ưu."),
    ]
    add_rich_text(
        slide, 0.80, 4.42, 5.30, 2.26,
        [
            {"runs": [("▪  ", 10.5, AMBER, True, False),
                      (k, 10.4, WHITE, True, False),
                      (v, 10.2, MINT_BG, False, False)],
             "space_after": 7.5, "line_spacing": 1.17}
            for k, v in conclusions
        ],
        valign=MSO_ANCHOR.TOP
    )

    # Bottom Right: Roadmap / Future Work
    add_text(slide, 6.72, 3.74, 6.10, 0.38, "Hướng phát triển tiếp theo",
             font_name=FONT_HEAD, size=20, color=PRIMARY, bold=True)

    next_steps = [
        ("1", "Tối ưu tốc độ luồng xử lý đạt ≥ 20 FPS",
         "Tối ưu suy luận và đo độ chính xác theo từng lượt qua cổng (bỏ phiếu nhiều khung hình).", "Ưu tiên 1", CORAL),
        ("2", "Loại cảnh báo đồng phục trên khung trống",
         "Bổ sung điều kiện phải phát hiện người thật; hiệu chỉnh ngưỡng màu HSV áo trắng / áo khoác.", "Ưu tiên 1", CORAL),
        ("3", "Cân bằng tập dữ liệu trang phục dân tộc",
         "Thu thập thêm ảnh trang phục thường để giảm tỉ lệ cho qua nhầm (hiện 1/3 ảnh tách riêng).", "Ưu tiên 2", AMBER),
        ("4", "Thử nghiệm chống giả mạo 2D có kịch bản",
         "Tổ chức bộ mẫu gồm khoảng 100 lượt tấn công (ảnh in, màn hình) và 100 lượt mặt thật.", "Ưu tiên 2", AMBER),
        ("5", "Cải thiện phát hiện che khuất làm mờ",
         "Bổ sung chỉ số độ nét cục bộ cho trường hợp băng dính mờ (hiện mới đạt 4/25 lượt).", "Mở rộng", TEAL),
    ]
    ny = 4.20
    for num, head, desc, tag, t_color in next_steps:
        add_rect(slide, 6.72, ny, 6.11, 0.48, fill_color=LIGHT_GRAY, line_color=BORDER_GRAY,
                 line_pt=0.6, rounded=True, radius=0.10)
        add_circle(slide, 6.84, ny + 0.08, 0.32, AMBER, text=num, font_size=10.5)
        add_rich_text(slide, 7.26, ny + 0.04, 4.55, 0.40, [
            {"runs": [(head, 9.8, PRIMARY, True, False)], "space_after": 0.5, "line_spacing": 1.05},
            {"runs": [(desc, 8.3, TEXT_MUTED, False, False)], "space_after": 0, "line_spacing": 1.05},
        ], valign=MSO_ANCHOR.MIDDLE)
        pill = add_rect(slide, 11.86, ny + 0.12, 0.86, 0.24, fill_color=t_color,
                        rounded=True, radius=0.40)
        tf = pill.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = tag
        r.font.name = FONT_BODY
        r.font.size = Pt(7.6)
        r.font.bold = True
        r.font.color.rgb = WHITE
        ny += 0.53

    add_caption(slide, 6.72, 6.86, 6.11,
                "Hình 7. Lộ trình cải tiến dự án được tạo bởi Microsoft PowerPoint và do học sinh tự thiết kế.")


def main():
    out_dir = Path(__file__).resolve().parent
    out_pptx = out_dir / "Poster_EduSAMS_KHKT_2026_2027_v2.pptx"

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    build_slide_1(prs)
    build_slide_2(prs)
    build_slide_3(prs)
    build_slide_4(prs)

    prs.save(str(out_pptx))
    print(f"Saved: {out_pptx} ({out_pptx.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
