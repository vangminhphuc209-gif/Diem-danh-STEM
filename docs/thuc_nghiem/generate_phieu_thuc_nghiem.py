"""Generate 1-page A4 printable field experiment log sheet (.docx and .md)."""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Cm, Pt, RGBColor

PRIMARY_HEX = "0F3D3E"
MINT_HEX = "E6F4F1"
GRAY_HEX = "F4F7F6"
PRIMARY_RGB = RGBColor(0x0F, 0x3D, 0x3E)
DARK_RGB = RGBColor(0x1E, 0x29, 0x3B)
MUTED_RGB = RGBColor(0x47, 0x55, 0x69)
WHITE_RGB = RGBColor(0xFF, 0xFF, 0xFF)


def set_cell_bg(cell, hex_color: str):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def set_cell_margins(cell, top=35, bottom=35, left=70, right=70):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f"</w:tcMar>"
    )
    tcPr.append(tcMar)


def style_table_borders(table, border_hex="CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def fmt_cell(cell, text, size=8.5, bold=False, color=DARK_RGB, align=WD_ALIGN_PARAGRAPH.LEFT, bg=None):
    cell.text = ""
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    set_cell_margins(cell)
    if bg:
        set_cell_bg(cell, bg)
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


def add_heading_line(doc, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(title)
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = PRIMARY_RGB
    return p


def build_docx(out_path: Path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.0)
    sec.bottom_margin = Cm(1.0)
    sec.left_margin = Cm(1.2)
    sec.right_margin = Cm(1.2)

    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(1)
    rt = p_title.add_run("PHIẾU GHI NHẬN THỰC NGHIỆM BỔ SUNG TẠI CỔNG (DỰ ÁN EduSAMS)")
    rt.font.name = "Cambria"
    rt.font.size = Pt(13)
    rt.font.bold = True
    rt.font.color.rgb = PRIMARY_RGB

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(4)
    rs = p_sub.add_run(
        "Dùng mã ẩn danh (HS-01..HS-30), có phiếu đồng ý tham gia. Không đưa ảnh có mặt người / tên trường lên poster."
    )
    rs.font.name = "Calibri"
    rs.font.size = Pt(8.5)
    rs.font.italic = True
    rs.font.color.rgb = MUTED_RGB

    # Meta row
    t_meta = doc.add_table(rows=1, cols=4)
    t_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(t_meta)
    meta_cols = [
        (Cm(4.4), "Ngày đo: .... / .... / 2026"),
        (Cm(4.6), "Khung giờ: ....h.... – ....h...."),
        (Cm(5.0), "Ánh sáng:  [ ] Sáng rõ   [ ] Râm   [ ] Tối"),
        (Cm(4.6), "Quy định áo hôm đo: ........................"),
    ]
    for ci, (w, txt) in enumerate(meta_cols):
        c = t_meta.cell(0, ci)
        c.width = w
        fmt_cell(c, txt, size=8.5, bg=GRAY_HEX)

    # Part A
    add_heading_line(
        doc,
        "A. ĐO THEO LƯỢT QUA CỔNG: ĐỊNH DANH ĐA KHUNG (MỤC 05) & ĐỒNG PHỤC ĐƠN SẮC (MỤC 06) — 25–30 học sinh × 2 lượt",
    )

    headers_a = [
        (Cm(1.0), "Lượt"),
        (Cm(1.8), "Mã ẩn danh"),
        (Cm(2.9), "Trang phục thật"),
        (Cm(3.8), "Máy định danh (bỏ phiếu 6 khung)"),
        (Cm(4.1), "Máy chấm đồng phục"),
        (Cm(5.0), "Ghi chú (góc mặt, tốc độ đi, cự ly)"),
    ]
    n_sample_rows = 12
    ta = doc.add_table(rows=n_sample_rows + 1, cols=6)
    ta.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(ta)
    for ci, (w, htxt) in enumerate(headers_a):
        c = ta.cell(0, ci)
        c.width = w
        fmt_cell(c, htxt, size=8.3, bold=True, color=WHITE_RGB, align=WD_ALIGN_PARAGRAPH.CENTER, bg=PRIMARY_HEX)

    for ri in range(1, n_sample_rows + 1):
        bg = "FFFFFF" if ri % 2 == 1 else GRAY_HEX
        vals = [
            f"{ri:02d}",
            f"HS-{ri:02d}",
            "[ ] Đúng   [ ] Sai",
            "[ ] Đúng   [ ] Nhầm   [ ] Chờ XM",
            "[ ] OK     [ ] FAIL   [ ] SKIP",
            "",
        ]
        for ci, (w, _) in enumerate(headers_a):
            c = ta.cell(ri, ci)
            c.width = w
            al = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 1) else WD_ALIGN_PARAGRAPH.LEFT
            fmt_cell(c, vals[ci], size=8.2, align=al, bg=bg)

    # Summary box for Part A
    p_nota = doc.add_paragraph()
    p_nota.paragraph_format.space_before = Pt(2)
    p_nota.paragraph_format.space_after = Pt(2)
    ra = p_nota.add_run(
        "• Tổng hợp Mục 05 (theo lượt): Tổng lượt N = ...... | Đúng = ...... (......%) | Gán nhầm = ...... (......%) | Chờ xác minh = ......\n"
        "• Tổng hợp Mục 06: Mặc đúng & máy báo OK (TN) = ...... | Vi phạm thật & máy báo FAIL (TP) = ...... | Báo oan (FP) = ...... | Bỏ lọt (FN) = ......\n"
        "   → Độ chính xác tổng = (TP + TN) / Tổng chấm = ......%   |   Precision = TP / (TP + FP) = ......%   (In thêm tờ A nếu đo > 12 lượt)"
    )
    ra.font.name = "Calibri"
    ra.font.size = Pt(8.2)
    ra.font.color.rgb = DARK_RGB

    # Part B
    add_heading_line(
        doc,
        "B. THỰC NGHIỆM CHỐNG GIẢ MẠO 2D CÓ KỊCH BẢN (MỤC 08) — Mục tiêu: 50–100 lượt tấn công + 50–100 lượt mặt thật",
    )
    tb = doc.add_table(rows=5, cols=6)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(tb)
    hb = [
        (Cm(4.8), "Kịch bản thử trước camera (cự ly 0,5–1,5 m)"),
        (Cm(2.4), "Số lượt thử"),
        (Cm(3.0), "Máy chặn (FAKE)"),
        (Cm(3.0), "Máy cho qua (REAL)"),
        (Cm(2.6), "Tỉ lệ đúng (%)"),
        (Cm(2.8), "Ghi chú ánh sáng"),
    ]
    for ci, (w, htxt) in enumerate(hb):
        c = tb.cell(0, ci)
        c.width = w
        fmt_cell(c, htxt, size=8.3, bold=True, color=WHITE_RGB, align=WD_ALIGN_PARAGRAPH.CENTER, bg=PRIMARY_HEX)

    b_rows = [
        ("1. Ảnh chân dung in màu trên giấy A4 / thẻ", "30", "", "", "Chặn: ......%", ""),
        ("2. Ảnh tĩnh mở trên màn hình điện thoại", "35", "", "", "Chặn: ......%", ""),
        ("3. Video khuôn mặt phát trên điện thoại", "35", "", "", "Chặn: ......%", ""),
        ("4. Đối chứng: học sinh thật đi qua bình thường", "50–100", "(Báo nhầm: ....)", "(Đúng: ....)", "FAR: ......%", ""),
    ]
    for ri, row in enumerate(b_rows, 1):
        bg = MINT_HEX if ri == 4 else ("FFFFFF" if ri % 2 == 1 else GRAY_HEX)
        for ci, (w, _) in enumerate(hb):
            c = tb.cell(ri, ci)
            c.width = w
            al = WD_ALIGN_PARAGRAPH.LEFT if ci in (0, 5) else WD_ALIGN_PARAGRAPH.CENTER
            fmt_cell(c, row[ci], size=8.2, bold=(ci == 0 and ri == 4), align=al, bg=bg)

    # Part C
    add_heading_line(
        doc,
        "C. KIỂM CHỨNG ĐÃ TRIỆT TIÊU CẢNH BÁO ĐỒNG PHỤC TRÊN KHUNG TRỐNG (LỖI K1) & ĐO FPS THỰC TẾ (MỤC 01)",
    )
    tc = doc.add_table(rows=3, cols=4)
    tc.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(tc)
    hc = [
        (Cm(6.2), "Bài kiểm tra nhanh (không cần học sinh)"),
        (Cm(3.2), "Thời lượng"),
        (Cm(4.8), "Chỉ số cần ghi từ log / màn hình"),
        (Cm(4.4), "Kết quả đo mới"),
    ]
    for ci, (w, htxt) in enumerate(hc):
        c = tc.cell(0, ci)
        c.width = w
        fmt_cell(c, htxt, size=8.3, bold=True, color=WHITE_RGB, align=WD_ALIGN_PARAGRAPH.CENTER, bg=PRIMARY_HEX)

    c_rows = [
        ("1. Để camera quay cổng trống hoàn toàn (không có người)", "10 phút", "Số cảnh báo đồng phục phát sinh (kỳ vọng = 0)", "...... cảnh báo"),
        ("2. Ghi log [PERF] 30s khi trạm đang chạy ổn định tại cổng", "15–20 phút", "FPS trung bình / FPS thấp nhất / FPS cao nhất", "TB: .... | Min: .... | Max: ...."),
    ]
    for ri, row in enumerate(c_rows, 1):
        bg = "FFFFFF" if ri == 1 else GRAY_HEX
        for ci, (w, _) in enumerate(hc):
            c = tc.cell(ri, ci)
            c.width = w
            al = WD_ALIGN_PARAGRAPH.CENTER if ci == 1 else WD_ALIGN_PARAGRAPH.LEFT
            fmt_cell(c, row[ci], size=8.2, align=al, bg=bg)

    p_sign = doc.add_paragraph()
    p_sign.paragraph_format.space_before = Pt(6)
    p_sign.paragraph_format.space_after = Pt(0)
    rsg = p_sign.add_run(
        "Người thực hiện đo (ký, ghi rõ): ....................................................     "
        "Giáo viên hướng dẫn xác nhận: ...................................................."
    )
    rsg.font.name = "Calibri"
    rsg.font.size = Pt(8.5)
    rsg.font.italic = True
    rsg.font.color.rgb = MUTED_RGB

    doc.save(str(out_path))
    print(f"Saved DOCX: {out_path} ({out_path.stat().st_size:,} bytes)")


def build_md(out_path: Path):
    md = """# Phiếu ghi nhận thực nghiệm bổ sung tại cổng (Dự án EduSAMS)

> **Lưu ý tuân thủ Phụ lục VII:** Dùng mã ẩn danh (`HS-01` .. `HS-30`), có phiếu đồng ý tham gia. Số liệu tổng hợp được đưa vào bảng kết quả trên poster, nhưng **không** đưa ảnh có mặt người, tên trường hoặc tên học sinh lên poster.

- **Ngày đo:** `.... / .... / 2026` | **Khung giờ:** `....h.... – ....h....`
- **Điều kiện ánh sáng:** `[ ] Sáng rõ`  `[ ] Râm mát`  `[ ] Buổi tối`
- **Quy định trang phục buổi đo:** `................................................`

---

## A. Đo theo lượt qua cổng: Định danh đa khung (Mục 05) & Đồng phục đơn sắc (Mục 06)
*Quy mô gợi ý: 25–30 học sinh đi bộ tự nhiên qua cổng (1–2 lượt/học sinh, có cả trường hợp mặc đúng và mặc áo khoác/áo khác để kiểm chứng cả 2 chiều).*

| Lượt | Mã ẩn danh | Trang phục thực tế | Máy định danh (bỏ phiếu 6 khung) | Máy chấm đồng phục | Ghi chú |
|---:|---|---|---|---|---|
| 01 | HS-01 | `[ ] Đúng` `[ ] Sai` | `[ ] Đúng` `[ ] Nhầm` `[ ] Chờ XM` | `[ ] OK` `[ ] FAIL` `[ ] SKIP` | |
| 02 | HS-02 | `[ ] Đúng` `[ ] Sai` | `[ ] Đúng` `[ ] Nhầm` `[ ] Chờ XM` | `[ ] OK` `[ ] FAIL` `[ ] SKIP` | |
| ... | ... | ... | ... | ... | |

- **Công thức tổng hợp Mục 05 (theo lượt qua cổng):**
  - `Độ chính xác định danh theo lượt (%) = (Số lượt định danh Đúng / Tổng số lượt N) × 100`
  - `Tỉ lệ gán nhầm (%) = (Số lượt Nhầm / Tổng số lượt N) × 100`
- **Công thức tổng hợp Mục 06 (đồng phục đơn sắc):**
  - `Độ chính xác tổng (%) = (TP + TN) / (TP + TN + FP + FN) × 100`
  - `Tỉ lệ báo vi phạm đúng – Precision (%) = TP / (TP + FP) × 100`

---

## B. Thực nghiệm chống giả mạo 2D có kịch bản (Mục 08)

| Kịch bản thử trước camera (cự ly 0,5–1,5 m) | Số lượt thử | Máy chặn (`FAKE`) | Máy cho qua (`REAL`) | Tỉ lệ đạt (%) |
|---|---:|---:|---:|---|
| 1. Ảnh chân dung in màu trên giấy / thẻ | 30 | | | Chặn: `......%` |
| 2. Ảnh tĩnh mở trên màn hình điện thoại | 35 | | | Chặn: `......%` |
| 3. Video khuôn mặt phát trên màn hình điện thoại | 35 | | | Chặn: `......%` |
| 4. Đối chứng: học sinh thật đi qua bình thường | 50–100 | *(Báo nhầm)* | *(Cho qua đúng)* | Báo nhầm: `......%` |

---

## C. Kiểm chứng đã triệt tiêu cảnh báo khung trống (`K1`) & đo FPS thực tế (Mục 01)

| Bài kiểm tra nhanh (không cần học sinh) | Thời lượng | Chỉ số cần ghi | Kết quả đo mới |
|---|---|---|---|
| 1. Quay cổng trống hoàn toàn (không có người) | 10 phút | Số cảnh báo đồng phục phát sinh *(kỳ vọng = 0)* | `......` cảnh báo |
| 2. Ghi log `[PERF] 30s` khi trạm chạy ổn định | 15–20 phút | FPS trung bình / thấp nhất / cao nhất | TB: `....` · Min: `....` · Max: `....` |
"""
    out_path.write_text(md, encoding="utf-8")
    print(f"Saved MD: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    build_docx(base / "Phieu_Ghi_Nhan_Thuc_Nghiem_Cong_Truong.docx")
    build_md(base / "PHIEU_GHI_NHAN_THUC_NGHIEM.md")
