# -*- coding: utf-8 -*-
"""
Build EduSAMS KHKT 2026 Competition Presentation (.pptx)
12 slides | 16:9 Widescreen | Navy Blue EdTech Theme | Speaker Notes included
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHART_DIR = os.path.join(ROOT, "scratch", "slide_charts")
os.makedirs(CHART_DIR, exist_ok=True)

OUT_PPTX = os.path.join(ROOT, "docs", "EduSAMS_Thuyet_Trinh_KHKT_2026.pptx")
IMG_GATE_PAIR = os.path.join(ROOT, "docs", "anh_slide", "03_ghep_2_anh_cong_truong_slide.png")

# ---------------------------------------------------------------------------
# Color Palette: Navy Blue - EdTech
# ---------------------------------------------------------------------------
NAVY_DARK   = RGBColor(0x0B, 0x1F, 0x3A)   # Deep Navy
NAVY_MID    = RGBColor(0x13, 0x32, 0x5C)   # Medium Navy
BLUE_TECH   = RGBColor(0x15, 0x65, 0xC0)   # Primary Blue
CYAN_ACCENT = RGBColor(0x00, 0xA8, 0xCC)   # Bright Cyan
AMBER_GOLD  = RGBColor(0xF5, 0x9E, 0x0B)   # Gold Accent
GREEN_OK    = RGBColor(0x10, 0xB9, 0x81)   # Emerald Green
RED_ALERT   = RGBColor(0xEF, 0x44, 0x44)   # Alert Red

BG_LIGHT    = RGBColor(0xF4, 0xF7, 0xFB)   # Clean Light Gray-Blue
WHITE       = RGBColor(0xFF, 0xFF, 0xFF)
BORDER_COL  = RGBColor(0xD8, 0xE2, 0xEF)
TEXT_DARK   = RGBColor(0x1E, 0x29, 0x3B)   # Slate 800
TEXT_MUTED  = RGBColor(0x47, 0x55, 0x69)   # Slate 600
TEXT_LIGHT  = RGBColor(0xCB, 0xD5, 0xE1)   # Slate 300
SOFT_BLUE   = RGBColor(0xE8, 0xF1, 0xFC)
SOFT_CYAN   = RGBColor(0xE0, 0xF7, 0xFA)
SOFT_AMBER  = RGBColor(0xFE, 0xF3, 0xC7)
SOFT_GREEN  = RGBColor(0xD1, 0xFA, 0xE5)

FONT_MAIN = "Segoe UI"


# ---------------------------------------------------------------------------
# Chart Generators (300 DPI, clean styling)
# ---------------------------------------------------------------------------
def setup_mpl():
    plt.rcParams["font.family"] = "Segoe UI"
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8


def make_quantization_chart():
    setup_mpl()
    fig, ax = plt.subplots(figsize=(5.2, 2.7), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    labels = ["Mô hình gốc\n(MobileNetV2 .h5)", "Sau lượng tử hóa\n(TFLite INT8/FP16)"]
    values = [27.36, 2.76]
    colors = ["#94A3B8", "#00A8CC"]

    bars = ax.barh(labels[::-1], values[::-1], color=colors[::-1], height=0.52, edgecolor="none")
    ax.set_xlim(0, 33)
    ax.set_xlabel("Dung lượng mô hình (MB)", fontsize=10, color="#334155", fontweight="bold")
    ax.set_title("Tối ưu hóa mô hình nhận diện trang phục dân tộc", fontsize=11.5, color="#0B1F3A", fontweight="bold", pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.4, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=9.5, colors="#1E293B")
    ax.tick_params(axis="x", labelsize=9, colors="#475569")

    for bar, val in zip(bars, values[::-1]):
        lbl_val = f"{val:.2f} MB".replace(".", ",")
        ax.text(val + 0.6, bar.get_y() + bar.get_height() / 2, lbl_val,
                va="center", ha="left", fontsize=10.5, fontweight="bold", color="#0B1F3A")

    ax.annotate("Giảm 89,9% dung lượng\nchạy mượt trên CPU",
                xy=(9.2, 0), xytext=(14.0, 0.02),
                arrowprops=dict(arrowstyle="->", color="#10B981", lw=1.8),
                fontsize=9.5, fontweight="bold", color="#047857",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="#D1FAE5", edgecolor="#10B981", lw=1))

    plt.tight_layout()
    path = os.path.join(CHART_DIR, "chart_quantization.png")
    plt.savefig(path, dpi=300)
    plt.close(fig)
    return path


def make_time_savings_chart():
    setup_mpl()
    fig, ax = plt.subplots(figsize=(5.4, 3.6), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    labels = ["Quản lý thủ công\n(Trước EduSAMS)", "Vận hành tự động\n(Sau EduSAMS)"]
    values = [480, 55]
    colors = ["#94A3B8", "#1565C0"]

    bars = ax.bar(labels, values, color=colors, width=0.48, edgecolor="none")
    ax.set_ylim(0, 560)
    ax.set_ylabel("Thời gian xử lý (phút / tuần)", fontsize=10, color="#334155", fontweight="bold")
    ax.set_title("Hiệu quả tiết kiệm thời gian quản lý nề nếp", fontsize=12, color="#0B1F3A", fontweight="bold", pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", labelsize=10, colors="#1E293B")
    ax.tick_params(axis="y", labelsize=9, colors="#475569")

    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 14, f"{val} phút",
                ha="center", va="bottom", fontsize=12, fontweight="bold", color="#0B1F3A")

    ax.annotate("Giảm 88,5%\n(Tiết kiệm 425 phút/tuần)",
                xy=(1, 125), xytext=(0.56, 355),
                arrowprops=dict(arrowstyle="->", color="#10B981", lw=2.2, connectionstyle="arc3,rad=-0.18"),
                fontsize=10.5, fontweight="bold", color="#047857", ha="center",
                bbox=dict(boxstyle="round,pad=0.4", facecolor="#D1FAE5", edgecolor="#10B981", lw=1.2))

    plt.tight_layout()
    path = os.path.join(CHART_DIR, "chart_time_savings.png")
    plt.savefig(path, dpi=300)
    plt.close(fig)
    return path


def make_jasp_beta_chart():
    setup_mpl()
    fig, ax = plt.subplots(figsize=(6.4, 3.9), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    factors = [
        "Giảm áp lực đối đầu\n(Quản lý khách quan)",
        "Tính minh bạch bằng ảnh\n(Đối soát công bằng)",
        "Phản hồi tức thì\n(Thông báo < 1 giây)"
    ]
    betas = [0.178, 0.341, 0.386]
    colors = ["#00A8CC", "#1565C0", "#0B1F3A"]

    bars = ax.barh(factors, betas, color=colors, height=0.52)
    ax.set_xlim(0, 0.58)
    ax.set_xlabel("Hệ số hồi quy chuẩn hóa (Beta — β)", fontsize=10.5, color="#334155", fontweight="bold")
    ax.set_title("Mức độ tác động tới Ý thức tự điều chỉnh hành vi (JASP, n = 213)",
                 fontsize=11.5, color="#0B1F3A", fontweight="bold", pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.4, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=10, colors="#1E293B")
    ax.tick_params(axis="x", labelsize=9.5, colors="#475569")

    for bar, val in zip(bars, betas):
        lbl_b = f"β = {val:.3f} (p < 0,001)".replace(f"{val:.3f}", f"{val:.3f}".replace(".", ","))
        ax.text(val + 0.012, bar.get_y() + bar.get_height() / 2, lbl_b,
                va="center", ha="left", fontsize=10, fontweight="bold", color="#0B1F3A")

    plt.tight_layout()
    path = os.path.join(CHART_DIR, "chart_jasp_beta.png")
    plt.savefig(path, dpi=300)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# PowerPoint Helper Functions
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    if rounded:
        shp.adjustments[0] = 0.06
    return shp


def add_textbox(slide, left, top, width, height, text="", font_size=14, bold=False,
                color=TEXT_DARK, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.18):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = text
        run.font.name = FONT_MAIN
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items, font_size=13.5, color=TEXT_DARK,
                bullet_char="▸ ", space_after=6, line_spacing=1.18):
    """items: list of (bold_prefix, rest_text) or plain strings"""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)

    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing

        r_bul = p.add_run()
        r_bul.text = bullet_char
        r_bul.font.name = FONT_MAIN
        r_bul.font.size = Pt(font_size)
        r_bul.font.bold = True
        r_bul.font.color.rgb = CYAN_ACCENT

        if isinstance(item, tuple):
            prefix, rest = item
            r1 = p.add_run()
            r1.text = prefix
            r1.font.name = FONT_MAIN
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = color

            r2 = p.add_run()
            r2.text = rest
            r2.font.name = FONT_MAIN
            r2.font.size = Pt(font_size)
            r2.font.bold = False
            r2.font.color.rgb = color
        else:
            r1 = p.add_run()
            r1.text = item
            r1.font.name = FONT_MAIN
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = color
    return tb


def add_header(slide, section_tag, title, slide_num, total_slides=12):
    set_slide_bg(slide, BG_LIGHT)
    # Top navy bar
    add_rect(slide, 0, 0, 13.333, 1.08, NAVY_DARK)
    # Cyan accent strip under header
    add_rect(slide, 0, 1.08, 13.333, 0.05, CYAN_ACCENT)

    # Section tag pill
    pill = add_rect(slide, 0.55, 0.16, 2.75, 0.28, NAVY_MID, border_color=CYAN_ACCENT, border_pt=0.8, rounded=True)
    pill.adjustments[0] = 0.4
    add_textbox(slide, 0.62, 0.17, 2.6, 0.26, section_tag.upper(), font_size=9.5, bold=True, color=CYAN_ACCENT)

    # Slide title
    add_textbox(slide, 0.55, 0.46, 11.4, 0.54, title, font_size=22, bold=True, color=WHITE)

    # Right branding badge
    add_textbox(slide, 11.4, 0.22, 1.45, 0.32, "EduSAMS", font_size=13, bold=True, color=WHITE, align=PP_ALIGN.RIGHT)
    add_textbox(slide, 11.4, 0.50, 1.45, 0.26, "KHKT 2026", font_size=9.5, bold=False, color=TEXT_LIGHT, align=PP_ALIGN.RIGHT)

    # Footer bar
    add_rect(slide, 0, 7.12, 13.333, 0.38, WHITE, border_color=BORDER_COL, border_pt=0.5)
    add_textbox(slide, 0.55, 7.17, 9.5, 0.26,
                "EduSAMS — Hệ thống điểm danh thông minh & kiểm tra trang phục tự động | Trường PTDTNT THPT tỉnh Lai Châu",
                font_size=9.5, color=TEXT_MUTED)
    add_textbox(slide, 11.5, 7.17, 1.3, 0.26, f"{slide_num} / {total_slides}",
                font_size=10, bold=True, color=NAVY_DARK, align=PP_ALIGN.RIGHT)


def add_notes(slide, text):
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text.strip()


def style_table_cell(cell, text, font_size=11.5, bold=False, color=TEXT_DARK,
                     bg_color=None, align=PP_ALIGN.LEFT):
    if bg_color is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_color
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.08)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.05)
    cell.margin_bottom = Inches(0.05)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_MAIN
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color


# ---------------------------------------------------------------------------
# Build Presentation
# ---------------------------------------------------------------------------
def build_presentation():
    chart_quant = make_quantization_chart()
    chart_time = make_time_savings_chart()
    chart_jasp = make_jasp_beta_chart()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =======================================================================
    # SLIDE 1: COVER SLIDE
    # =======================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, NAVY_DARK)

    # Decorative geometric accents
    add_rect(s1, 0, 0, 0.22, 7.5, CYAN_ACCENT)
    add_rect(s1, 9.15, 0, 4.183, 7.5, NAVY_MID)
    add_rect(s1, 9.15, 0, 0.05, 7.5, CYAN_ACCENT)

    # Top competition badge
    badge = add_rect(s1, 0.75, 0.65, 7.6, 0.42, NAVY_MID, border_color=CYAN_ACCENT, border_pt=1.0, rounded=True)
    badge.adjustments[0] = 0.4
    add_textbox(s1, 0.90, 0.71, 7.3, 0.30,
                "CUỘC THI NGHIÊN CỨU KHOA HỌC KỸ THUẬT HỌC SINH TRUNG HỌC 2026",
                font_size=11.5, bold=True, color=CYAN_ACCENT)

    # Project name & main title
    add_textbox(s1, 0.75, 1.35, 8.0, 0.75, "EduSAMS", font_size=46, bold=True, color=WHITE)
    add_rect(s1, 0.75, 2.22, 2.2, 0.08, AMBER_GOLD)

    add_textbox(s1, 0.75, 2.48, 8.0, 1.55,
                "HỆ THỐNG ĐIỂM DANH THÔNG MINH\nTHÔNG QUA NHẬN DIỆN KHUÔN MẶT\nVÀ KIỂM TRA TRANG PHỤC TỰ ĐỘNG",
                font_size=24, bold=True, color=WHITE, line_spacing=1.22)

    add_textbox(s1, 0.75, 4.18, 8.0, 0.75,
                "Giải pháp Thị giác máy tính tại biên (Edge AI) & Khoa học hành vi giáo dục\ndành riêng cho đặc thù Trường PTDTNT vùng cao",
                font_size=14, color=TEXT_LIGHT, line_spacing=1.3)

    # Author metadata card
    add_rect(s1, 0.75, 5.25, 7.9, 1.65, NAVY_MID, border_color=RGBColor(0x28, 0x4E, 0x7A), border_pt=1.0, rounded=True)
    add_bullets(s1, 0.95, 5.40, 7.5, 1.4, [
        ("Lĩnh vực dự thi: ", "Phần mềm Hệ thống (Thị giác máy tính tại biên)"),
        ("Tác giả: ", "[Họ và tên học sinh] — Lớp [Tên lớp]"),
        ("Đơn vị: ", "Trường PTDTNT THPT tỉnh Lai Châu"),
        ("Giáo viên hướng dẫn: ", "[Họ và tên GVHD]"),
    ], font_size=13, color=WHITE, bullet_char="▪ ", space_after=5)

    # Right column: 4 Highlight KPI cards
    kpis = [
        ("25,4 FPS", "Hiển thị mượt trên CPU thuần\nKhông cần GPU rời · 33,9 ms/khung", CYAN_ACCENT),
        ("99,09%", "Độ chính xác định danh khuôn mặt\n0 ca nhận nhầm · Đồng phục > 92,3%", GREEN_OK),
        ("-88,5%", "Giảm thời gian quản lý nề nếp\nTừ 480 phút → 55 phút / tuần", AMBER_GOLD),
        ("~1,35 Tr", "Chi phí phần cứng siêu thấp\n0 đồng phí AI đám mây · Luật 91/2025", BLUE_TECH),
    ]
    y_kpi = 0.85
    for val, desc, accent in kpis:
        add_rect(s1, 9.55, y_kpi, 3.35, 1.38, NAVY_DARK, border_color=accent, border_pt=1.2, rounded=True)
        add_rect(s1, 9.55, y_kpi, 0.10, 1.38, accent)
        add_textbox(s1, 9.80, y_kpi + 0.12, 2.95, 0.50, val, font_size=26, bold=True, color=accent)
        add_textbox(s1, 9.80, y_kpi + 0.65, 2.95, 0.65, desc, font_size=11, color=TEXT_LIGHT, line_spacing=1.2)
        y_kpi += 1.55

    add_notes(s1, """
[0:00 – 0:15] Chào hỏi Ban Giám khảo:
"Em kính chào Ban Giám khảo ạ! Em là [Họ tên em], học sinh Trường PTDTNT THPT tỉnh Lai Châu.
Hôm nay em xin trình bày dự án EduSAMS — Hệ thống điểm danh thông minh thông qua nhận diện khuôn mặt và kiểm tra trang phục tự động, được thiết kế riêng cho đặc thù trường Phổ thông Dân tộc Nội trú vùng cao."
    """)

    # =======================================================================
    # SLIDE 2: PROBLEM STATEMENT & GAP ANALYSIS
    # =======================================================================
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "01 · Đặt vấn đề", "Thực Trạng Quản Lý Nề Nếp & Khoảng Trống Công Nghệ", 2)

    # Left: 3 Pain Point Cards
    pains = [
        ("1. Gánh nặng quản lý thủ công",
         "480 phút/tuần",
         "Đội cờ đỏ, giám thị và GVCN mất 8 giờ/tuần chấm điểm danh đầu giờ, kiểm soát giờ đóng cổng nội trú (19:15) và ghi chép sổ tay — dễ sai sót, cảm tính gây ức chế cho học sinh.",
         RED_ALERT),
        ("2. Đặc thù trường PTDTNT vùng cao",
         "Dân tộc & Mạng yếu",
         "Quy định mặc trang phục truyền thống dân tộc sáng Thứ Hai, đổi đồng phục theo ngày & ca tối; hạ tầng Internet miền núi dễ gián đoạn, ngân sách đầu tư hạn chế.",
         AMBER_GOLD),
        ("3. Bất cập của giải pháp thương mại",
         "Ùn tắc · Đắt đỏ · Rủi ro dữ liệu",
         "Máy chấm công vân tay/thẻ gây ùn tắc và không kiểm tra được đồng phục. Camera AI đám mây tốn phí thuê bao hàng tháng và tiềm ẩn rủi ro lộ sinh trắc học học sinh dưới 18 tuổi.",
         BLUE_TECH),
    ]
    y_p = 1.35
    for title_p, badge_txt, desc_p, col_p in pains:
        add_rect(s2, 0.55, y_p, 6.25, 1.72, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
        add_rect(s2, 0.55, y_p, 0.10, 1.72, col_p)
        add_textbox(s2, 0.80, y_p + 0.12, 3.8, 0.34, title_p, font_size=14, bold=True, color=NAVY_DARK)
        # Badge right
        b = add_rect(s2, 4.45, y_p + 0.12, 2.20, 0.30, SOFT_BLUE, rounded=True)
        b.adjustments[0] = 0.4
        add_textbox(s2, 4.48, y_p + 0.14, 2.14, 0.26, badge_txt, font_size=10, bold=True, color=col_p, align=PP_ALIGN.CENTER)
        add_textbox(s2, 0.80, y_p + 0.52, 5.85, 1.12, desc_p, font_size=12, color=TEXT_MUTED, line_spacing=1.22)
        y_p += 1.88

    # Right: Comparison Table Card
    add_rect(s2, 7.05, 1.35, 5.73, 5.48, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
    add_textbox(s2, 7.25, 1.48, 5.3, 0.38, "So sánh với các giải pháp hiện hành", font_size=15, bold=True, color=NAVY_DARK)

    tbl_shape = s2.shapes.add_table(7, 4, Inches(7.22), Inches(1.95), Inches(5.38), Inches(4.65))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(2.28)
    tbl.columns[1].width = Inches(1.00)
    tbl.columns[2].width = Inches(1.05)
    tbl.columns[3].width = Inches(1.05)

    headers = ["Tiêu chí đánh giá", "Máy chấm\ncông", "Camera AI\nĐám mây", "EduSAMS\n(Đề xuất)"]
    for c, h in enumerate(headers):
        bg = BLUE_TECH if c == 3 else NAVY_DARK
        style_table_cell(tbl.cell(0, c), h, font_size=10.5, bold=True, color=WHITE, bg_color=bg, align=PP_ALIGN.CENTER)

    rows = [
        ("Không ùn tắc giờ cao điểm", "✗", "✓", "✓"),
        ("Kiểm tra đồng phục & dân tộc", "✗", "✗", "✓"),
        ("Hoạt động khi mất Internet", "△", "✗", "✓"),
        ("Bảo mật sinh trắc học LAN", "✓", "✗", "✓"),
        ("Chi phí thuê bao hàng tháng", "0đ", "Cao", "0đ"),
        ("Chống phạt oan (Đối soát)", "✗", "✗", "✓"),
    ]
    for r_idx, row in enumerate(rows, start=1):
        row_bg = WHITE if r_idx % 2 == 1 else BG_LIGHT
        for c_idx, val in enumerate(row):
            align = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            col = TEXT_DARK
            if val == "✓":
                col = GREEN_OK
            elif val == "✗" or val == "Cao":
                col = RED_ALERT
            elif val == "△":
                col = AMBER_GOLD
            elif val == "0đ" and c_idx == 3:
                col = GREEN_OK
            bg = SOFT_GREEN if (c_idx == 3 and r_idx > 0) else row_bg
            style_table_cell(tbl.cell(r_idx, c_idx), val, font_size=11.5 if c_idx > 0 else 10.5,
                             bold=(c_idx == 3 or val in ("✓", "✗")), color=col, bg_color=bg, align=align)

    add_notes(s2, """
[0:15 – 0:45] Đặt vấn đề:
"Xuất phát từ thực tế sinh hoạt tại trường PTDTNT, công tác điểm danh đầu giờ, kiểm soát giờ đóng cổng nội trú 19:15 và kiểm tra trang phục — đặc biệt là trang phục truyền thống dân tộc sáng Thứ Hai — đang tốn trung bình 480 phút/tuần nhưng vẫn dễ cảm tính.
Như bảng so sánh bên phải: máy chấm công truyền thống gây ùn tắc và không kiểm tra được trang phục; còn camera AI đám mây lại tốn phí hàng tháng, phụ thuộc Internet và tiềm ẩn rủi ro lộ dữ liệu khuôn mặt học sinh dưới 18 tuổi ra máy chủ bên thứ ba."
    """)

    # =======================================================================
    # SLIDE 3: ENGINEERING GOALS & INNOVATION
    # =======================================================================
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "02 · Mục tiêu & Tính mới", "4 Trụ Cột Đột Phá Của Hệ Thống EduSAMS", 3)

    pillars = [
        ("01", "Xử lý 100% tại biên (Edge-First)",
         "Chạy trực tiếp trên PC văn phòng không cần GPU rời",
         [
             ("Hiệu năng mục tiêu: ", "Hiển thị ≥ 20 FPS, độ trễ suy luận < 100 ms/khung."),
             ("Ưu tiên ngoại tuyến: ", "Hoạt động độc lập khi đứt mạng, tự đồng bộ bù 3 pha khi có mạng lại."),
             ("Tách luồng bất đồng bộ: ", "Không giật lag khung hình khi ghi ảnh minh chứng."),
         ], BLUE_TECH),
        ("02", "Hybrid AI gắn với Bản sắc Văn hóa",
         "Kiểm tra trang phục tự động biến thiên theo lịch tuần",
         [
             ("Sáng Thứ Hai: ", "Mô hình MobileNetV2 TFLite tự huấn luyện nhận diện trang phục dân tộc."),
             ("Các ngày còn lại: ", "Phân tích màu HSV siêu nhẹ trên vùng ROI do YOLOv8n-Pose cắt."),
             ("Ca tối nội trú (≥ 18:00): ", "Tự động đổi luật kiểm soát giờ đóng cổng 19:15 & quần dài."),
         ], AMBER_GOLD),
        ("03", "Chi phí siêu thấp & Dễ nhân rộng",
         "Phù hợp điều kiện ngân sách trường vùng cao",
         [
             ("Đầu tư ban đầu: ", "Chỉ ~1,35 triệu VNĐ/trạm (tận dụng PC sẵn có + Camera IP phổ thông)."),
             ("Chi phí vận hành: ", "0 đồng phí AI đám mây, 0 đồng phí bản quyền phần mềm."),
             ("Kiến trúc mở: ", "Hỗ trợ đa trường học (Multi-Tenant) & chạy Web không cần cài đặt."),
         ], CYAN_ACCENT),
        ("04", "Nhân văn & Privacy-by-Design",
         "Bảo vệ dữ liệu trẻ vị thành niên & chống phạt oan",
         [
             ("Pháp lý: ", "Tuân thủ Luật BVDLCN 91/2025/QH15 & Thông tư 84/2026/TT-BGDĐT."),
             ("Đồng thuận 2 lớp: ", "100% PH & HS đồng ý; hỗ trợ thu hồi quyền và xóa ảnh sau 30 ngày."),
             ("Chống phạt oan: ", "Trạng thái 'Cần đối soát' kèm ảnh để giáo viên quyết định cuối cùng."),
         ], GREEN_OK),
    ]

    coords = [(0.55, 1.38), (6.80, 1.38), (0.55, 4.25), (6.80, 4.25)]
    for (num, heading, sub, blts, accent), (lx, ty) in zip(pillars, coords):
        add_rect(s3, lx, ty, 5.98, 2.65, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
        add_rect(s3, lx, ty, 5.98, 0.08, accent)
        # Number circle
        c_shp = s3.shapes.add_shape(MSO_SHAPE.OVAL, Inches(lx + 0.20), Inches(ty + 0.24), Inches(0.56), Inches(0.56))
        c_shp.fill.solid()
        c_shp.fill.fore_color.rgb = accent
        c_shp.line.fill.background()
        add_textbox(s3, lx + 0.20, ty + 0.34, 0.56, 0.36, num, font_size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

        add_textbox(s3, lx + 0.90, ty + 0.20, 4.9, 0.34, heading, font_size=15, bold=True, color=NAVY_DARK)
        add_textbox(s3, lx + 0.90, ty + 0.52, 4.9, 0.28, sub, font_size=11.5, bold=False, color=TEXT_MUTED)
        add_bullets(s3, lx + 0.22, ty + 0.92, 5.55, 1.62, blts, font_size=12, color=TEXT_DARK, bullet_char="• ", space_after=4)

    add_notes(s3, """
[0:45 – 1:10] Mục tiêu & Tính mới:
"Để giải quyết khoảng trống đó, em xây dựng EduSAMS dựa trên 4 trụ cột đột phá:
Thứ nhất là xử lý 100% tại biên và ưu tiên ngoại tuyến trên máy tính văn phòng không GPU rời.
Thứ hai là giải pháp Hybrid AI kiểm tra đồng phục biến thiên theo lịch tuần và nhận diện trang phục truyền thống dân tộc.
Thứ ba là chi phí phần cứng chỉ khoảng 1,35 triệu đồng, 0 đồng phí đám mây.
Và thứ tư là thiết kế nhân văn, tuân thủ Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 cùng cơ chế Cần đối soát để không bao giờ trừ điểm oan cho học sinh."
    """)

    # =======================================================================
    # SLIDE 4: 3-TIER EDGE ARCHITECTURE
    # =======================================================================
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "03 · Kiến trúc hệ thống", "Kiến Trúc Xử Lý Tại Biên 3 Tầng Khép Kín Trong Mạng LAN", 4)

    # 3 Tier Boxes connected by arrows
    tiers = [
        ("TẦNG 1: THU NHẬN", "Cổng trường & Luồng Video", 0.55, 3.30, CYAN_ACCENT, [
            ("Camera IP phổ thông: ", "Truyền luồng RTSP 1280×720 trực tiếp qua mạng LAN."),
            ("ThreadedCamera: ", "Tách luồng đọc khung hình độc lập, luôn lấy khung mới nhất."),
            ("Phản hồi tại cổng: ", "Loa âm thanh & màn hình HUD trực quan tại chỗ."),
        ]),
        ("TẦNG 2: TRẠM EDGE AI", "Xử lý song song trên CPU (edge/)", 4.40, 4.45, BLUE_TECH, [
            ("AsyncFaceWorker (Queue=1): ", "Suy luận bất đồng bộ, không chặn luồng camera."),
            ("4 Mô-đun AI cốt lõi: ", "YuNet+SFace · MOT · MiniFASNetV2 · Hybrid Uniform."),
            ("SQLite WAL & Hàng đợi 3 pha: ", "Lưu đệm ngoại tuyến 100% khi mất mạng/điện, tự đồng bộ bù."),
            ("An toàn sinh trắc học: ", "Véc-tơ 128-D (faces_embeddings.npz) lưu cục bộ, nạp < 5 ms."),
        ]),
        ("TẦNG 3: QUẢN TRỊ & PHẢN HỒI", "Backend FastAPI & Đa nền tảng", 9.40, 3.38, NAVY_MID, [
            ("Backend FastAPI: ", "Xác thực khóa trạm, tính điểm nề nếp, quản lý luật tuần."),
            ("WebSocket Real-time: ", "Đẩy log điểm danh & cảnh báo đỏ dưới 1 giây."),
            ("5 Vai trò sử dụng: ", "BGH · Giám thị · GVCN · Phụ huynh · Học sinh (Web & App)."),
        ]),
    ]

    for tag, sub, lx, w, col, blts in tiers:
        add_rect(s4, lx, 1.42, w, 4.48, WHITE, border_color=col, border_pt=1.5, rounded=True)
        add_rect(s4, lx, 1.42, w, 0.72, col, rounded=False)
        add_textbox(s4, lx + 0.14, 1.48, w - 0.28, 0.30, tag, font_size=12.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_textbox(s4, lx + 0.14, 1.78, w - 0.28, 0.28, sub, font_size=10.5, color=SOFT_BLUE, align=PP_ALIGN.CENTER)
        add_bullets(s4, lx + 0.16, 2.28, w - 0.32, 3.48, blts, font_size=12, color=TEXT_DARK, bullet_char="▸ ", space_after=8)

    # Arrows between tiers
    for ax_x in (3.92, 8.92):
        arr = s4.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(ax_x), Inches(3.38), Inches(0.42), Inches(0.46))
        arr.fill.solid()
        arr.fill.fore_color.rgb = AMBER_GOLD
        arr.line.fill.background()

    # Bottom technical highlight strip
    add_rect(s4, 0.55, 6.12, 12.23, 0.78, NAVY_DARK, rounded=True)
    add_textbox(s4, 0.75, 6.22, 11.83, 0.58,
                "⚡ ĐIỂM MẠNH KIẾN TRÚC:  Zero Third-Party Cloud (không đẩy ảnh học sinh ra ngoài)  |  SQLite WAL chống hỏng dữ liệu khi mất điện  |  Failover dự phòng & Cloudflare Tunnel truy cập an toàn",
                font_size=12.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_notes(s4, """
[1:10 – 1:40] Kiến trúc 3 tầng:
"Hệ thống được thiết kế theo kiến trúc xử lý tại biên 3 tầng khép kín trong mạng LAN nhà trường:
- Tầng 1 thu luồng RTSP từ camera IP phổ thông bằng ThreadedCamera.
- Tầng 2 là trạm Edge AI: em tách riêng luồng suy luận bất đồng bộ AsyncFaceWorker với hàng đợi 1 phần tử để không bao giờ nghẽn luồng hiển thị. Toàn bộ vector khuôn mặt 128 chiều và hàng đợi ngoại tuyến SQLite WAL đều nằm cục bộ, mất mạng hay mất điện đều tự phục hồi và đẩy bù 100%.
- Tầng 3 là Backend FastAPI đẩy dữ liệu tức thời qua WebSocket dưới 1 giây lên Web Dashboard cho 5 vai trò và ứng dụng di động."
    """)

    # =======================================================================
    # SLIDE 5: 4 CORE AI MODULES
    # =======================================================================
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "04 · Thuật toán AI", "4 Mô-đun Thị Giác Máy Tính Cốt Lõi Trên CPU Thuần", 5)

    mods = [
        ("MÔ-ĐUN 1", "Định danh khuôn mặt", "YuNet + SFace (128-D)", BLUE_TECH, [
            "Cân bằng sáng cục bộ CLAHE chống ngược sáng buổi sáng.",
            "Trích xuất véc-tơ 128 chiều chuẩn hóa L2, đối chiếu Cosine.",
            "Khoảng cách an toàn Top-2 thích ứng (margin) + bỏ phiếu cửa sổ trượt → 0 ca nhận nhầm.",
        ]),
        ("MÔ-ĐUN 2", "Bám sát đa mục tiêu", "MOT (IoU + Centroid)", CYAN_ACCENT, [
            "Ghép khung theo chỉ số IoU kết hợp khoảng cách tâm.",
            "Theo dõi đồng thời 3–8 học sinh đi qua cổng cùng lúc không ùn tắc.",
            "Cơ chế khóa lặp 10 giây tránh ghi trùng log điểm danh.",
        ]),
        ("MÔ-ĐUN 3", "An ninh cổng 2 tầng", "MiniFASNetV2 + Occlusion", RED_ALERT, [
            "Chống giả mạo 2D (ảnh in, màn hình điện thoại) với bình chọn đa khung (98,0%).",
            "Phát hiện che khuất ống kính ≥ 60% diện tích và báo động kèm ảnh.",
            "Bộ lọc StrangerGate lọc nhiễu, cảnh báo người lạ tức thời.",
        ]),
        ("MÔ-ĐUN 4", "Kiểm tra trang phục", "YOLOv8n-Pose + Hybrid", AMBER_GOLD, [
            "Định vị khớp vai–hông–gối để cắt chuẩn vùng ROI áo/quần, loại bỏ nền sân trường.",
            "Tự bỏ qua kiểm tra quần khi thân dưới bị khuất (đi sát nhau).",
            "Kết hợp MobileNetV2 TFLite (dân tộc) & không gian màu HSV (đồng phục).",
        ]),
    ]

    x_m = 0.55
    for tag, title_m, tech, col, blts in mods:
        add_rect(s5, x_m, 1.38, 2.90, 5.45, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
        add_rect(s5, x_m, 1.38, 2.90, 0.96, col)
        add_textbox(s5, x_m + 0.12, 1.45, 2.66, 0.24, tag, font_size=10, bold=True, color=SOFT_BLUE)
        add_textbox(s5, x_m + 0.12, 1.70, 2.66, 0.34, title_m, font_size=14.5, bold=True, color=WHITE)
        add_textbox(s5, x_m + 0.12, 2.02, 2.66, 0.26, tech, font_size=10.5, bold=False, color=WHITE)

        add_bullets(s5, x_m + 0.12, 2.50, 2.66, 4.15, blts, font_size=12, color=TEXT_DARK, bullet_char="✓ ", space_after=10)
        x_m += 3.11

    add_notes(s5, """
[1:40 – 2:10] 4 Mô-đun AI cốt lõi:
"Mỗi khung hình đi qua 4 mô-đun tối ưu riêng cho CPU:
1) YuNet kết hợp SFace trích xuất vector 128 chiều, dùng CLAHE chống ngược sáng và luật khoảng cách an toàn Top-2 thích ứng để không nhận nhầm hai bạn giống nhau.
2) Bộ bám sát đa mục tiêu MOT theo dõi đồng thời 3 đến 8 học sinh qua cổng và khóa lặp 10 giây.
3) An ninh 2 tầng với MiniFASNetV2 chặn giả mạo 2D, lọc người lạ và báo động khi ống kính bị che khuất.
4) Kiểm tra trang phục dùng YOLOv8n-Pose định vị khớp vai–hông–gối để cắt chính xác vùng áo quần không dính nền."
    """)

    # =======================================================================
    # SLIDE 6: HYBRID UNIFORM CHECKING & CULTURAL IDENTITY
    # =======================================================================
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "05 · Bản sắc & Nhân văn", "Kiểm Tra Trang Phục Theo Lịch Tuần & Cơ Chế Chống Phạt Oan", 6)

    # Left: Weekly Schedule Table
    add_rect(s6, 0.55, 1.35, 6.45, 5.52, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
    add_textbox(s6, 0.75, 1.48, 6.0, 0.36, "Tự động chuyển đổi luật trang phục theo Thứ & Buổi", font_size=14.5, bold=True, color=NAVY_DARK)

    t6_shp = s6.shapes.add_table(7, 3, Inches(0.72), Inches(1.94), Inches(6.10), Inches(4.74))
    t6 = t6_shp.table
    t6.columns[0].width = Inches(1.65)
    t6.columns[1].width = Inches(2.55)
    t6.columns[2].width = Inches(1.90)

    for c, h in enumerate(["Thời gian", "Quy định trang phục", "Mô-đun AI xử lý"]):
        style_table_cell(t6.cell(0, c), h, font_size=11, bold=True, color=WHITE, bg_color=NAVY_DARK, align=PP_ALIGN.CENTER)

    sched = [
        ("Sáng Thứ Hai", "Trang phục truyền thống dân tộc\n(hoặc áo khoác đồng phục trường)", "MobileNetV2 TFLite\n(Học sâu tự huấn luyện)", True),
        ("Chiều T2 & Thứ 4", "Áo cờ đỏ sao vàng + quần tối màu", "Phân tích màu HSV\n(Siêu nhẹ CPU)", False),
        ("Thứ Ba & Thứ Năm", "Áo trắng đồng phục + quần tối màu", "Phân tích màu HSV", False),
        ("Thứ Sáu", "Áo Đoàn Thanh niên + quần tối màu", "Phân tích màu HSV", False),
        ("Buổi tối (≥ 18:00)", "Giờ đóng cổng nội trú 19:15\nChỉ kiểm tra quần dài lịch sự", "Luật ca tối\n(TOI_QUAN_DAI)", False),
        ("Thứ Bảy & CN", "Trang phục tự do", "Tự động bỏ qua (SKIP)", False),
    ]
    for idx, (day, rule, engine, highlight) in enumerate(sched, start=1):
        bg = SOFT_AMBER if highlight else (WHITE if idx % 2 == 1 else BG_LIGHT)
        style_table_cell(t6.cell(idx, 0), day, font_size=10.5, bold=True, color=NAVY_DARK, bg_color=bg)
        style_table_cell(t6.cell(idx, 1), rule, font_size=10.5, bold=highlight, color=TEXT_DARK, bg_color=bg)
        style_table_cell(t6.cell(idx, 2), engine, font_size=10, bold=highlight, color=BLUE_TECH if not highlight else RGBColor(0xB4, 0x53, 0x09), bg_color=bg, align=PP_ALIGN.CENTER)

    # Right Top: Quantization Chart
    add_rect(s6, 7.22, 1.35, 5.56, 3.05, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
    s6.shapes.add_picture(chart_quant, Inches(7.32), Inches(1.42), width=Inches(5.36))

    # Right Bottom: Anti-False-Penalty Mechanism ("Cần đối soát")
    add_rect(s6, 7.22, 4.58, 5.56, 2.29, SOFT_GREEN, border_color=GREEN_OK, border_pt=1.2, rounded=True)
    add_textbox(s6, 7.42, 4.70, 5.15, 0.34, "🛡️ CƠ CHẾ CHỐNG PHẠT OAN — \"CẦN ĐỐI SOÁT\"", font_size=13.5, bold=True, color=RGBColor(0x06, 0x5F, 0x46))
    add_bullets(s6, 7.42, 5.10, 5.15, 1.65, [
        ("Không tự động quy kết sai: ", "Khi ngược sáng, mặc áo khoác dày hoặc độ tin cậy thấp, AI chuyển sang trạng thái UNCLEAR (Cần đối soát)."),
        ("Minh chứng bằng ảnh: ", "Tự động lưu ảnh có đóng dấu thời gian (Watermark)."),
        ("Con người quyết định: ", "GVCN / Giám thị duyệt hoặc hủy lỗi chỉ với 1 cú nhấp chuột."),
    ], font_size=11.5, color=TEXT_DARK, bullet_char="▸ ", space_after=5)

    add_notes(s6, """
[2:10 – 2:35] Trang phục theo lịch tuần & chống phạt oan:
"Điểm đặc thù nhất của EduSAMS là cơ chế kiểm tra trang phục theo lịch tuần của trường PTDTNT:
Sáng Thứ Hai dùng mô hình MobileNetV2 TFLite do em tự thu thập dữ liệu và lượng tử hóa từ 27,36 MB xuống chỉ còn 2,76 MB (giảm 89,9%) để nhận diện trang phục truyền thống dân tộc; các ngày còn lại dùng HSV siêu nhẹ; buổi tối sau 18 giờ tự chuyển sang luật kiểm soát giờ đóng cổng 19:15 và quần dài lịch sự.
Đặc biệt, mọi trường hợp khó phân định đều chuyển sang trạng thái 'Cần đối soát' kèm ảnh chụp để giáo viên xem lại, tuyệt đối không trừ điểm oan."
    """)

    # =======================================================================
    # SLIDE 7: LIVE DEMO CHECKPOINT
    # =======================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7, NAVY_DARK)
    add_rect(s7, 0, 0, 13.333, 0.12, CYAN_ACCENT)
    add_rect(s7, 0, 7.38, 13.333, 0.12, AMBER_GOLD)

    pill7 = add_rect(s7, 4.65, 0.72, 4.03, 0.44, NAVY_MID, border_color=CYAN_ACCENT, border_pt=1.2, rounded=True)
    pill7.adjustments[0] = 0.4
    add_textbox(s7, 4.70, 0.79, 3.93, 0.32, "TRÌNH DIỄN TRỰC TIẾP TRÊN MÁY TÍNH", font_size=12, bold=True, color=CYAN_ACCENT, align=PP_ALIGN.CENTER)

    add_textbox(s7, 1.0, 1.38, 11.33, 0.75, "DEMO THỰC TẾ HỆ THỐNG EduSAMS", font_size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_textbox(s7, 1.5, 2.15, 10.33, 0.45,
                "Kính mời Ban Giám khảo theo dõi trực tiếp luồng nhận diện AI và Web Dashboard thời gian thực",
                font_size=15, color=TEXT_LIGHT, align=PP_ALIGN.CENTER)

    demo_steps = [
        ("BƯỚC 1", "Live Camera AI HUD", "Đưa mặt vào khung hình để xem định danh tức thời, tốc độ FPS mượt mà & biểu diễn chặn giả mạo màn hình điện thoại (SPOOF_SCREEN).", CYAN_ACCENT),
        ("BƯỚC 2", "Web Dashboard Real-time", "Chuyển sang trình duyệt (localhost:8000): kiểm tra trạng thái Camera ONLINE, luồng nhật ký nhảy dưới 1 giây và mở ảnh minh chứng Watermark.", GREEN_OK),
        ("BƯỚC 3", "Đối soát & Phân quyền", "Thao tác duyệt / hủy trạng thái 'Cần đối soát' với 1 cú nhấp chuột và xem báo cáo tổng hợp nề nếp 5 vai trò.", AMBER_GOLD),
    ]
    x_d = 0.80
    for stp, title_d, desc_d, col_d in demo_steps:
        add_rect(s7, x_d, 2.95, 3.68, 3.45, NAVY_MID, border_color=col_d, border_pt=1.5, rounded=True)
        add_rect(s7, x_d, 2.95, 3.68, 0.10, col_d)
        add_textbox(s7, x_d + 0.22, 3.22, 3.24, 0.30, stp, font_size=12, bold=True, color=col_d)
        add_textbox(s7, x_d + 0.22, 3.55, 3.24, 0.42, title_d, font_size=18, bold=True, color=WHITE)
        add_textbox(s7, x_d + 0.22, 4.10, 3.24, 2.05, desc_d, font_size=13, color=TEXT_LIGHT, line_spacing=1.32)
        x_d += 4.02

    add_textbox(s7, 1.0, 6.72, 11.33, 0.40,
                "💡 Phím tắt thao tác: Alt + Tab chuyển cửa sổ Live Camera HUD ↔ Web Dashboard (http://localhost:8000)",
                font_size=12, bold=True, color=AMBER_GOLD, align=PP_ALIGN.CENTER)

    add_notes(s7, """
[2:35 – 3:15] ĐIỂM DỪNG DEMO TRỰC TIẾP (40 giây):
- Bấm Alt + Tab sang cửa sổ Live Camera HUD: đưa mặt vào camera để BGK thấy khung xanh bám sát & FPS mượt mà; giơ nhanh điện thoại mở ảnh chân dung trong 5 giây để biểu diễn chặn giả mạo SPOOF_SCREEN.
- Bấm Alt + Tab sang Web Dashboard (http://localhost:8000): chỉ trạng thái Camera 1 ONLINE, tổng 4.075 bản ghi, bấm mở 1 dòng ảnh minh chứng Watermark.
- Sau đó quay lại Slide 8 để báo cáo kết quả thực nghiệm.
    """)

    # =======================================================================
    # SLIDE 8: REAL-WORLD DEPLOYMENT AT SCHOOL GATE
    # =======================================================================
    s8 = prs.slides.add_slide(blank_layout)
    add_header(s8, "06 · Triển khai thực địa", "Vận Hành Thực Tế Tại Cổng Trường PTDTNT & 3 Vòng Hiệu Chỉnh", 8)

    # Embedded real anonymized gate screenshot
    add_rect(s8, 0.55, 1.32, 12.23, 4.18, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
    if os.path.exists(IMG_GATE_PAIR):
        # Image is 1717x826 (aspect ratio ~2.08). Fit cleanly inside 11.9 x 3.95 -> height 3.92 => width 8.15
        s8.shapes.add_picture(IMG_GATE_PAIR, Inches(2.58), Inches(1.42), height=Inches(3.96))
    else:
        add_textbox(s8, 2.0, 3.0, 9.0, 0.6, "[Chèn ảnh thực địa tại cổng trường]", font_size=16, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

    # Bottom 3 Iteration Cards
    iters = [
        ("VÒNG 1 · Phòng Lab", "Kiểm thử nhận diện, MOT & tách luồng bất đồng bộ; xác nhận độ trễ < 40 ms trên CPU.", CYAN_ACCENT),
        ("VÒNG 2 · Hiệu chỉnh cổng trường", "Khắc phục lóa ngược sáng bằng CLAHE, bổ sung luật đổi đồng phục chiều Thứ Hai & ca tối 19:15.", BLUE_TECH),
        ("VÒNG 3 · Vận hành quy mô trường", "Chuẩn hóa luồng RTSP cự ly 2m; lũy kế 479 hồ sơ học sinh & 4.075 bản ghi thực tế (ẩn danh báo cáo).", GREEN_OK),
    ]
    x_i = 0.55
    for t_it, d_it, c_it in iters:
        add_rect(s8, x_i, 5.66, 3.93, 1.28, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
        add_rect(s8, x_i, 5.66, 0.09, 1.28, c_it)
        add_textbox(s8, x_i + 0.18, 5.74, 3.65, 0.30, t_it, font_size=12.5, bold=True, color=c_it)
        add_textbox(s8, x_i + 0.18, 6.04, 3.65, 0.82, d_it, font_size=11, color=TEXT_DARK, line_spacing=1.2)
        x_i += 4.15

    add_notes(s8, """
[3:15 – 3:35] Triển khai thực địa:
"Trên màn hình là ảnh chụp thực tế tại cổng trường vào ca tối nội trú (đã che mờ khuôn mặt và ẩn danh tên học sinh theo chuẩn đạo đức nghiên cứu): bên trái là kiểm soát giờ đóng cổng 19:15 và đồng phục, bên phải là bám sát và phát cảnh báo người lạ.
Trải qua 3 vòng thử nghiệm từ phòng Lab ra cổng trường thực tế, hệ thống đã quản lý lũy kế 479 hồ sơ học sinh với 4.075 bản ghi vận hành."
    """)

    # =======================================================================
    # SLIDE 9: TECHNICAL BENCHMARKS & EFFICIENCY
    # =======================================================================
    s9 = prs.slides.add_slide(blank_layout)
    add_header(s9, "07 · Kết quả kỹ thuật", "Kết Quả Thử Nghiệm Kỹ Thuật & Hiệu Quả Quản Lý", 9)

    # Left: Benchmark Table
    add_rect(s9, 0.55, 1.35, 6.55, 5.52, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
    add_textbox(s9, 0.75, 1.46, 6.15, 0.34, "Đối chiếu kết quả đo với tiêu chí thiết kế (10/10 tiêu chí)", font_size=14, bold=True, color=NAVY_DARK)

    t9_shp = s9.shapes.add_table(8, 3, Inches(0.72), Inches(1.88), Inches(6.20), Inches(4.80))
    t9 = t9_shp.table
    t9.columns[0].width = Inches(2.85)
    t9.columns[1].width = Inches(1.45)
    t9.columns[2].width = Inches(1.90)

    for c, h in enumerate(["Chỉ tiêu kỹ thuật", "Mục tiêu", "Kết quả đạt được"]):
        style_table_cell(t9.cell(0, c), h, font_size=11, bold=True, color=WHITE, bg_color=NAVY_DARK, align=PP_ALIGN.CENTER)

    benches = [
        ("Tốc độ hiển thị luồng giám sát", "≥ 20 FPS", "25,4 FPS (Đạt)"),
        ("Độ trễ suy luận khuôn mặt", "< 100 ms", "33,9 ms/khung (Đạt)"),
        ("Tài nguyên trên CPU phổ thông", "Ổn định, < 2GB", "11,7% CPU · < 2 GB RAM"),
        ("Độ chính xác định danh mặt", "≥ 95%", "99,09% (0 ca nhận nhầm)"),
        ("Phân loại đồng phục & dân tộc", "≥ 90%", "> 92,3% (TFLite + HSV)"),
        ("Chặn giả mạo 2D (ảnh/màn hình)", "Ổn định", "98,0% (Đa khung)"),
        ("Lưu đệm ngoại tuyến & đồng bộ", "100% bản ghi", "100% (Không mất ảnh)"),
    ]
    for idx, (crit, goal, res) in enumerate(benches, start=1):
        bg = WHITE if idx % 2 == 1 else BG_LIGHT
        style_table_cell(t9.cell(idx, 0), crit, font_size=10.5, bold=False, color=TEXT_DARK, bg_color=bg)
        style_table_cell(t9.cell(idx, 1), goal, font_size=10.5, bold=False, color=TEXT_MUTED, bg_color=bg, align=PP_ALIGN.CENTER)
        style_table_cell(t9.cell(idx, 2), res, font_size=10.5, bold=True, color=GREEN_OK, bg_color=SOFT_GREEN, align=PP_ALIGN.CENTER)

    # Right Top: Time Savings Chart
    add_rect(s9, 7.32, 1.35, 5.46, 3.85, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
    s9.shapes.add_picture(chart_time, Inches(7.42), Inches(1.44), width=Inches(5.26))

    # Right Bottom: Cost Efficiency Card
    add_rect(s9, 7.32, 5.36, 5.46, 1.51, NAVY_DARK, rounded=True)
    add_textbox(s9, 7.52, 5.48, 5.06, 0.32, "💰 HIỆU QUẢ KINH TẾ VƯỢT TRỘI", font_size=12.5, bold=True, color=AMBER_GOLD)
    add_textbox(s9, 7.52, 5.84, 5.06, 0.92,
                "• Chi phí phần cứng: ~1,35 triệu VNĐ/trạm (tận dụng PC trường + Camera IP).\n• Phí AI đám mây & duy trì: 0 đồng/tháng — dễ dàng nhân rộng cho các trường vùng cao.",
                font_size=11.5, color=WHITE, line_spacing=1.32)

    add_notes(s9, """
[3:35 – 3:55] Kết quả kỹ thuật & Hiệu quả quản lý:
"Về hiệu năng kỹ thuật, hệ thống đạt 25,4 FPS hiển thị, độ trễ suy luận mặt 33,9 ms trên CPU thuần, định danh đạt 99,09% với 0 ca nhận nhầm, phân loại trang phục đạt trên 92,3%, chặn giả mạo 2D đạt 98% và đồng bộ bù ngoại tuyến 100%.
Đặc biệt, biểu đồ bên phải cho thấy thời gian quản lý nề nếp giảm từ 480 phút xuống còn 55 phút mỗi tuần — tiết kiệm 88,5% công sức cho giáo viên và đội cờ đỏ."
    """)

    # =======================================================================
    # SLIDE 10: BEHAVIORAL IMPACT & JASP STATISTICS
    # =======================================================================
    s10 = prs.slides.add_slide(blank_layout)
    add_header(s10, "08 · Tác động giáo dục", "Phân Tích Thống Kê Hành Vi Tự Điều Chỉnh Trên JASP (n = 213)", 10)

    # Left: JASP Beta Chart
    add_rect(s10, 0.55, 1.35, 7.05, 4.35, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
    s10.shapes.add_picture(chart_jasp, Inches(0.68), Inches(1.48), width=Inches(6.78))

    # Left Bottom: Educational conclusion box
    add_rect(s10, 0.55, 5.86, 7.05, 1.02, SOFT_BLUE, border_color=BLUE_TECH, border_pt=1.2, rounded=True)
    add_textbox(s10, 0.75, 5.96, 6.65, 0.82,
                "🎯 Ý nghĩa giáo dục (Thuyết Tự quyết & Tự điều chỉnh hành vi):\nHọc sinh nội trú tự giác điều chỉnh nề nếp nhờ nhận được phản hồi nhanh và minh bạch bằng hình ảnh, thay vì đối phó vì sợ bị phạt.",
                font_size=12, bold=True, color=NAVY_DARK, line_spacing=1.28)

    # Right: 4 Statistical Validity Cards
    stats = [
        ("R² hiệu chỉnh = 0,676", "Mô hình giải thích 67,6% phương sai ý thức tự điều chỉnh hành vi của học sinh (F(3, 209) = 148,72; p < 0,001).", BLUE_TECH),
        ("McDonald's ω = 0,764 – 0,858", "Độ tin cậy thang đo Likert cao trên tất cả các nhân tố khảo sát (chuẩn tâm lý – giáo dục hiện đại).", GREEN_OK),
        ("VIF = 2,328 – 2,913 (< 3)", "Không xảy ra hiện tượng đa cộng tuyến giữa các biến độc lập; Durbin-Watson = 1,844 (độc lập phần dư tốt).", CYAN_ACCENT),
        ("Cỡ mẫu thực tế: n = 213 HS", "100% học sinh & phụ huynh tham gia đều ký phiếu đồng thuận tự nguyện 2 lớp trước khi khảo sát.", AMBER_GOLD),
    ]
    y_st = 1.35
    for val_s, desc_s, col_s in stats:
        add_rect(s10, 7.82, y_st, 4.96, 1.28, WHITE, border_color=BORDER_COL, border_pt=1.0, rounded=True)
        add_rect(s10, 7.82, y_st, 0.10, 1.28, col_s)
        add_textbox(s10, 8.05, y_st + 0.12, 4.60, 0.34, val_s, font_size=14.5, bold=True, color=col_s)
        add_textbox(s10, 8.05, y_st + 0.48, 4.60, 0.72, desc_s, font_size=11, color=TEXT_DARK, line_spacing=1.2)
        y_st += 1.42

    add_notes(s10, """
[3:55 – 4:15] Tác động giáo dục & JASP:
"Không chỉ dừng ở kỹ thuật, em còn đánh giá tác động tâm lý giáo dục trên 213 học sinh bằng phân tích hồi quy đa biến trên phần mềm JASP.
Mô hình đạt R² hiệu chỉnh bằng 0,676 với p < 0,001, mọi chỉ số kiểm định như McDonald's omega, VIF và Durbin-Watson đều đạt chuẩn.
Hai động lực tác động mạnh nhất là Phản hồi tức thì (β = 0,386) và Tính minh bạch bằng ảnh (β = 0,341) — chứng minh học sinh tự giác điều chỉnh hành vi nhờ sự công bằng, không phải vì sợ phạt."
    """)

    # =======================================================================
    # SLIDE 11: PRIVACY, ETHICS & LIMITATIONS / FUTURE WORK
    # =======================================================================
    s11 = prs.slides.add_slide(blank_layout)
    add_header(s11, "09 · Đạo đức & Phát triển", "Tuân Thủ Pháp Lý Dữ Liệu, Giới Hạn & Hướng Mở Rộng", 11)

    # Left Card: Privacy & Ethics
    add_rect(s11, 0.55, 1.38, 5.98, 5.48, WHITE, border_color=GREEN_OK, border_pt=1.2, rounded=True)
    add_rect(s11, 0.55, 1.38, 5.98, 0.62, GREEN_OK)
    add_textbox(s11, 0.75, 1.50, 5.58, 0.38, "🔒 ĐẠO ĐỨC NGHIÊN CỨU & BẢO VỆ DỮ LIỆU", font_size=14.5, bold=True, color=WHITE)

    add_bullets(s11, 0.75, 2.20, 5.58, 4.45, [
        ("Cơ sở pháp lý vững chắc: ", "Thiết kế tuân thủ Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và Thông tư 84/2026/TT-BGDĐT."),
        ("Đồng thuận tự nguyện 2 lớp: ", "Thu thập 213/213 bản đồng thuận của cả Phụ huynh và Học sinh; hỗ trợ rút đồng thuận (REVOKED) xóa vĩnh viễn vector sinh trắc học."),
        ("Lưu trữ khép kín (Zero Cloud): ", "Toàn bộ dữ liệu khuôn mặt lưu cục bộ trong mạng LAN nhà trường, tách khóa bảo mật khỏi mã nguồn."),
        ("Vòng đời dữ liệu rõ ràng: ", "Tự động xóa ảnh tạm sau 07 ngày, xóa ảnh vi phạm sau 30 ngày; toàn bộ ảnh báo cáo đều che mờ khuôn mặt và ẩn danh."),
    ], font_size=12.5, color=TEXT_DARK, bullet_char="✓ ", space_after=12)

    # Right Card: Limitations & Roadmap
    add_rect(s11, 6.80, 1.38, 5.98, 5.48, WHITE, border_color=BLUE_TECH, border_pt=1.2, rounded=True)
    add_rect(s11, 6.80, 1.38, 5.98, 0.62, BLUE_TECH)
    add_textbox(s11, 7.00, 1.50, 5.58, 0.38, "🚀 TRUNG THỰC KHOA HỌC & HƯỚNG PHÁT TRIỂN", font_size=14.5, bold=True, color=WHITE)

    add_bullets(s11, 7.00, 2.20, 5.58, 4.45, [
        ("Giới hạn mùa đông vùng cao: ", "Khi học sinh mặc áo khoác dày tại Lai Châu che khuất đồng phục bên trong → mở rộng bộ dữ liệu mùa đông & đa dân tộc."),
        ("Kiểm chứng phần cứng thấp & mẫu thử: ", "Đo bổ sung trên máy văn phòng cấu hình thấp (i5 Gen 8/8GB) và mở rộng bộ mẫu kiểm thử giả mạo 2D có kịch bản."),
        ("Theo dõi dọc (Longitudinal): ", "Phân tích xu hướng giảm tỷ lệ vi phạm theo nhiều học kỳ từ dữ liệu log vận hành thực tế."),
        ("Nhân rộng Multi-Tenant: ", "Đóng gói chuẩn hóa triển khai cho hệ thống trường PTDTNT & PTDTBT trên toàn tỉnh Lai Châu."),
    ], font_size=12.5, color=TEXT_DARK, bullet_char="▸ ", space_after=12)

    add_notes(s11, """
[4:15 – 4:35] Đạo đức nghiên cứu & Giới hạn:
"Dự án tuân thủ nghiêm ngặt Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15: xin đồng thuận 2 lớp, lưu khép kín trong mạng LAN và tự động xóa ảnh vi phạm sau 30 ngày.
Đồng thời, em cũng thẳng thắn nhìn nhận giới hạn khi học sinh mặc áo khoác mùa đông dày ở vùng cao Lai Châu và đề xuất lộ trình mở rộng bộ dữ liệu cũng như triển khai nhân rộng cho các trường PTDTNT khác."
    """)

    # =======================================================================
    # SLIDE 12: CONCLUSION & THANK YOU
    # =======================================================================
    s12 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s12, NAVY_DARK)
    add_rect(s12, 0, 0, 13.333, 0.14, CYAN_ACCENT)
    add_rect(s12, 0, 7.36, 13.333, 0.14, AMBER_GOLD)

    add_textbox(s12, 0.8, 0.85, 11.73, 0.55, "TỔNG KẾT GIÁ TRỊ DỰ ÁN EduSAMS", font_size=16, bold=True, color=CYAN_ACCENT, align=PP_ALIGN.CENTER)

    # 3 Summary Pill Cards
    summaries = [
        ("HIỆU QUẢ VƯỢT TRỘI", "25,4 FPS · 99,09% định danh\nGiảm 88,5% thời gian quản lý", CYAN_ACCENT),
        ("BẢN SẮC & KINH TẾ", "Nhận diện trang phục dân tộc\nChỉ ~1,35 triệu · 0đ phí Cloud", AMBER_GOLD),
        ("NHÂN VĂN & AN TOÀN", "Tuân thủ Luật 91/2025/QH15\nThúc đẩy tự giác (R² = 0,676)", GREEN_OK),
    ]
    x_s = 0.80
    for t_su, d_su, c_su in summaries:
        add_rect(s12, x_s, 1.55, 3.68, 1.55, NAVY_MID, border_color=c_su, border_pt=1.5, rounded=True)
        add_textbox(s12, x_s + 0.15, 1.72, 3.38, 0.36, t_su, font_size=13.5, bold=True, color=c_su, align=PP_ALIGN.CENTER)
        add_textbox(s12, x_s + 0.15, 2.15, 3.38, 0.80, d_su, font_size=13, color=WHITE, align=PP_ALIGN.CENTER, line_spacing=1.3)
        x_s += 4.02

    # Big Thank You
    add_textbox(s12, 0.8, 3.75, 11.73, 0.90, "TRÂN TRỌNG CẢM ƠN BAN GIÁM KHẢO!", font_size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_rect(s12, 5.2, 4.72, 2.93, 0.07, AMBER_GOLD)
    add_textbox(s12, 1.2, 4.98, 10.93, 0.65,
                "Em rất mong nhận được các câu hỏi phản biện và ý kiến đóng góp quý báu từ Quý Thầy/Cô!",
                font_size=16, color=TEXT_LIGHT, align=PP_ALIGN.CENTER)

    # Footer Info
    add_rect(s12, 2.8, 6.00, 7.73, 0.85, NAVY_MID, border_color=RGBColor(0x28, 0x4E, 0x7A), border_pt=1.0, rounded=True)
    add_textbox(s12, 3.0, 6.12, 7.33, 0.62,
                "EduSAMS · Trường PTDTNT THPT tỉnh Lai Châu\nTác giả: [Họ và tên học sinh]  |  GVHD: [Họ và tên GVHD]  |  KHKT 2026",
                font_size=12.5, color=WHITE, align=PP_ALIGN.CENTER, line_spacing=1.35)

    add_notes(s12, """
[4:35 – 4:45] Kết thúc & Chuyển sang Phản biện:
"Tóm lại, EduSAMS mang lại một giải pháp hiệu quả, đậm bản sắc vùng cao với chi phí chỉ 1,35 triệu đồng và đặt yếu tố nhân văn, bảo vệ dữ liệu học sinh lên hàng đầu.
Em xin trân trọng cảm ơn Ban Giám khảo đã lắng nghe và rất mong nhận được câu hỏi cũng như góp ý của Quý Thầy/Cô ạ!"
    """)

    prs.save(OUT_PPTX)
    print("SUCCESS:", OUT_PPTX)
    print("SLIDES:", len(prs.slides))


if __name__ == "__main__":
    build_presentation()
