# -*- coding: utf-8 -*-
"""
scratch/patch_laichau_criteria.py
Applies Lai Châu Disciplinary & Dormitory Criteria into frontend-web/app/index.html
"""
import sys
from pathlib import Path

html_path = Path(r"c:\Users\FPT\Diem-danh-STEM\frontend-web\app\index.html")
if not html_path.exists():
    print("Error: index.html not found")
    sys.exit(1)

content = html_path.read_text(encoding="utf-8")
print(f"Read index.html: {len(content)} characters, {content.count(chr(10))} lines.")

# 1. Update modalAdjustViolation step and quick buttons
target_adj = """        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Số Điểm Bị Trừ (0 = Miễn trừ / Hoàn điểm):</label>
          <div style="display:flex;gap:8px;align-items:center;">
            <input type="number" id="adjViolPoints" min="0" max="50" step="1" value="2" class="form-control" style="font-size:1.2rem;font-weight:800;color:#ef4444;text-align:center;width:110px;padding:8px;background:rgba(15,23,42,0.9);border:1.5px solid rgba(239,68,68,0.5);border-radius:10px;">
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=0">0đ (Miễn)</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=1">-1đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=2">-2đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=5">-5đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=10">-10đ</button>
            </div>
          </div>
        </div>"""

replacement_adj = """        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Số Điểm Bị Trừ (Theo tiêu chí Lai Châu, 0 = Miễn trừ):</label>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <input type="number" id="adjViolPoints" min="0" max="50" step="0.5" value="1.0" class="form-control" style="font-size:1.2rem;font-weight:800;color:#ef4444;text-align:center;width:110px;padding:8px;background:rgba(15,23,42,0.9);border:1.5px solid rgba(239,68,68,0.5);border-radius:10px;">
            <div style="display:flex;gap:5px;flex-wrap:wrap;">
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=0">0đ (Miễn)</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=0.5">-0.5đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=1">-1đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=2">-2đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=3">-3đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=5">-5đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=10">-10đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=15">-15đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=20">-20đ</button>
              <button type="button" class="btn btn-xs btn-outline" onclick="document.getElementById('adjViolPoints').value=30">-30đ</button>
            </div>
          </div>
        </div>"""

if target_adj not in content:
    print("Error: target_adj not found!")
    sys.exit(1)
content = content.replace(target_adj, replacement_adj, 1)
print("Applied 1: modalAdjustViolation supports 0.5 step & Lai Châu quick buttons")

# 2. Update modalManualPenalty with full Lai Châu criteria dropdown and multiplier checkboxes
target_pen_modal = """  <!-- MODAL: LẬP BIÊN BẢN VI PHẠM TRỰC TIẾP -->
  <div class="modal-overlay" id="modalManualPenalty" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,0.85);backdrop-filter:blur(8px);z-index:99999;align-items:center;justify-content:center;padding:16px;">
    <div class="card" style="max-width:560px;width:100%;border:1px solid rgba(239,68,68,0.3);border-radius:18px;overflow:hidden;background:#0d1527;box-shadow:0 25px 60px rgba(0,0,0,0.8);">
      <div style="display:flex;align-items:center;justify-content:space-between;padding:16px 20px;border-bottom:1px solid rgba(255,255,255,0.08);background:rgba(15,23,42,0.95);">
        <div style="display:flex;align-items:center;gap:10px;">
          <div style="width:36px;height:36px;border-radius:10px;background:rgba(239,68,68,0.15);color:#ef4444;display:flex;align-items:center;justify-content:center;font-size:1.1rem;">
            📋
          </div>
          <div>
            <div style="font-weight:700;font-size:1rem;color:#f8fafc;">Lập Biên Bản Vi Phạm Trực Tiếp</div>
            <div style="font-size:0.75rem;color:var(--muted);">Ghi nhận vi phạm nề nếp trên lớp/sân trường & trừ điểm ngay</div>
          </div>
        </div>
        <button class="btn btn-xs btn-outline" onclick="closeManualPenaltyModal()" style="border-radius:50%;width:30px;height:30px;padding:0;display:flex;align-items:center;justify-content:center;color:#94a3b8;">✕</button>
      </div>

      <div style="padding:20px;display:flex;flex-direction:column;gap:14px;">
        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Chọn Học Sinh Vi Phạm: *</label>
          <select id="manualPenStudentSelect" class="form-control" style="width:100%;padding:8px 12px;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.15);border-radius:10px;color:#f8fafc;font-size:0.85rem;">
            <option value="">-- Đang nạp danh sách học sinh... --</option>
          </select>
        </div>

        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Hành Vi Vi Phạm: *</label>
          <select id="manualPenReasonType" class="form-control" onchange="onManualPenReasonChange(this.value)" style="width:100%;padding:8px 12px;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.15);border-radius:10px;color:#f8fafc;font-size:0.85rem;">
            <option value="Trang phục không đúng quy định (quên khăn quàng / áo / giày)">Trang phục không đúng quy định (quên khăn quàng / áo / giày) (-2đ)</option>
            <option value="Đi học muộn giờ tập trung / sinh hoạt">Đi học muộn giờ tập trung / sinh hoạt (-2đ)</option>
            <option value="Không đeo thẻ học sinh / mất phù hiệu">Không đeo thẻ học sinh / mất phù hiệu (-1đ)</option>
            <option value="Sử dụng điện thoại trong giờ học trái phép">Sử dụng điện thoại trong giờ học trái phép (-5đ)</option>
            <option value="Gây mất trật tự, mất vệ sinh chung">Gây mất trật tự, mất vệ sinh chung (-3đ)</option>
            <option value="Vô lễ với thầy cô / cãi vã trong trường">Vô lễ với thầy cô / cãi vã trong trường (-10đ)</option>
            <option value="CUSTOM">Khác (Tự nhập chi tiết & số điểm)</option>
          </select>
        </div>

        <div style="display:flex;gap:12px;">
          <div style="flex:1;">
            <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Số Điểm Bị Trừ: *</label>
            <input type="number" id="manualPenPoints" min="1" max="50" step="1" value="2" class="form-control" style="font-size:1.1rem;font-weight:800;color:#ef4444;text-align:center;padding:8px;background:rgba(15,23,42,0.9);border:1.5px solid rgba(239,68,68,0.5);border-radius:10px;width:100%;">
          </div>
          <div style="flex:2;">
            <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Tiêu Đề Vi Phạm:</label>
            <input type="text" id="manualPenTitle" value="Trang phục không đúng quy định" class="form-control" style="padding:8px 12px;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.15);border-radius:10px;color:#f8fafc;font-size:0.85rem;width:100%;">
          </div>
        </div>

        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Mô Tả Chi Tiết / Hoàn Cảnh Vi Phạm:</label>
          <textarea id="manualPenDetails" rows="2" class="form-control" placeholder="Mô tả hoàn cảnh ghi nhận vi phạm..." style="width:100%;font-size:0.82rem;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.12);border-radius:10px;padding:10px;color:#f8fafc;resize:vertical;"></textarea>
        </div>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;padding:14px 20px;border-top:1px solid rgba(255,255,255,0.08);background:rgba(15,23,42,0.85);">
        <button class="btn btn-outline" onclick="closeManualPenaltyModal()">Hủy Bỏ</button>
        <button class="btn btn-danger" onclick="submitManualPenalty()" style="background:#ef4444;font-weight:700;display:inline-flex;align-items:center;gap:6px;">
          <span>⚡ Trừ Điểm & Báo GVCN Ngay</span>
        </button>
      </div>
    </div>
  </div>"""

replacement_pen_modal = """  <!-- MODAL: LẬP BIÊN BẢN VI PHẠM TRỰC TIẾP (QUY CHẾ SỞ GD&ĐT LAI CHÂU) -->
  <div class="modal-overlay" id="modalManualPenalty" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,0.85);backdrop-filter:blur(8px);z-index:99999;align-items:center;justify-content:center;padding:16px;">
    <div class="card" style="max-width:680px;width:100%;max-height:92vh;display:flex;flex-direction:column;border:1px solid rgba(239,68,68,0.3);border-radius:18px;overflow:hidden;background:#0d1527;box-shadow:0 25px 60px rgba(0,0,0,0.8);">
      <div style="display:flex;align-items:center;justify-content:space-between;padding:16px 20px;border-bottom:1px solid rgba(255,255,255,0.08);background:rgba(15,23,42,0.95);">
        <div style="display:flex;align-items:center;gap:10px;">
          <div style="width:36px;height:36px;border-radius:10px;background:rgba(239,68,68,0.15);color:#ef4444;display:flex;align-items:center;justify-content:center;font-size:1.1rem;">
            📋
          </div>
          <div>
            <div style="font-weight:700;font-size:1rem;color:#f8fafc;" id="manualPenModalHeader">Chấm Điểm Thi Đua Nề Nếp & Ký Túc Xá</div>
            <div style="font-size:0.75rem;color:var(--muted);">Áp dụng Tiêu chí chấm điểm thi đua — Trường PTDTNT THPT Tỉnh Lai Châu</div>
          </div>
        </div>
        <button class="btn btn-xs btn-outline" onclick="closeManualPenaltyModal()" style="border-radius:50%;width:30px;height:30px;padding:0;display:flex;align-items:center;justify-content:center;color:#94a3b8;">✕</button>
      </div>

      <!-- Mode Switcher: Trừ Điểm Vi Phạm vs Cộng Điểm Biểu Dương -->
      <div style="display:flex;background:rgba(15,23,42,0.8);border-bottom:1px solid rgba(255,255,255,0.08);padding:8px 20px;gap:8px;">
        <button type="button" id="btnPenModePenalty" class="btn btn-xs btn-primary" onclick="setManualPenaltyMode('PENALTY')" style="font-weight:700;">
          🚨 Trừ Điểm Vi Phạm Nội Quy
        </button>
        <button type="button" id="btnPenModeBonus" class="btn btn-xs btn-outline" onclick="setManualPenaltyMode('BONUS')" style="font-weight:700;border-color:rgba(16,185,129,0.5);color:#10b981;">
          🌟 Điểm Cộng Thi Đua (+2đ, +5đ, +10đ)
        </button>
      </div>

      <div style="padding:18px 20px;overflow-y:auto;display:flex;flex-direction:column;gap:14px;flex:1;">
        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Chọn Học Sinh / Lớp Vi Phạm: *</label>
          <select id="manualPenStudentSelect" class="form-control" style="width:100%;padding:8px 12px;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.15);border-radius:10px;color:#f8fafc;font-size:0.85rem;">
            <option value="">-- Đang nạp danh sách học sinh... --</option>
          </select>
        </div>

        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Hành Vi / Tiêu Chí Chấm Điểm Chuẩn Lai Châu: *</label>
          <select id="manualPenReasonType" class="form-control" onchange="onManualPenReasonChange(this.value)" style="width:100%;padding:8px 12px;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.15);border-radius:10px;color:#f8fafc;font-size:0.84rem;">
            <!-- Categories injected dynamically via loadDisciplineCriteriaOptions() -->
          </select>
        </div>

        <!-- Section VII: Multipliers (Tái phạm & Giảm trừ) -->
        <div id="penMultipliersWrap" style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:10px 14px;display:flex;flex-direction:column;gap:6px;">
          <div style="font-size:0.75rem;font-weight:700;color:#94a3b8;margin-bottom:2px;">⚖️ NGUYÊN TẮC XỬ LÝ (MỤC VII QUY CHẾ LAI CHÂU):</div>
          <div style="display:flex;flex-wrap:wrap;gap:12px;font-size:0.78rem;">
            <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer;color:#f8fafc;">
              <input type="checkbox" id="chkPenRepeat2" onchange="onPenMultiplierChange('repeat2')">
              <span>Tái phạm lần 2 trong tuần (Trừ 150%)</span>
            </label>
            <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer;color:#f8fafc;">
              <input type="checkbox" id="chkPenRepeat3" onchange="onPenMultiplierChange('repeat3')">
              <span>Tái phạm lần 3 trong tuần (Trừ gấp đôi 200%)</span>
            </label>
            <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer;color:#34d399;">
              <input type="checkbox" id="chkPenSincere" onchange="onPenMultiplierChange('sincere')">
              <span>Thành khẩn nhận lỗi & khắc phục (Giảm 30%)</span>
            </label>
          </div>
        </div>

        <div style="display:flex;gap:12px;">
          <div style="flex:1;">
            <label id="lblPenPoints" style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Điểm Trừ: *</label>
            <input type="number" id="manualPenPoints" min="0" max="50" step="0.5" value="1.0" class="form-control" style="font-size:1.15rem;font-weight:800;color:#ef4444;text-align:center;padding:8px;background:rgba(15,23,42,0.9);border:1.5px solid rgba(239,68,68,0.5);border-radius:10px;width:100%;">
          </div>
          <div style="flex:2.5;">
            <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Tiêu Đề Vi Phạm / Thành Tích:</label>
            <input type="text" id="manualPenTitle" value="Không mặc đúng đồng phục theo quy định" class="form-control" style="padding:8px 12px;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.15);border-radius:10px;color:#f8fafc;font-size:0.85rem;width:100%;">
          </div>
        </div>

        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Mô Tả Chi Tiết / Hoàn Cảnh Vi Phạm (Có minh chứng kèm theo):</label>
          <textarea id="manualPenDetails" rows="2" class="form-control" placeholder="Ghi rõ thời gian, địa điểm (Lớp học, Cổng trường, Ký túc xá, Nhà ăn...), người chứng kiến..." style="width:100%;font-size:0.82rem;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.12);border-radius:10px;padding:10px;color:#f8fafc;resize:vertical;"></textarea>
        </div>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;padding:14px 20px;border-top:1px solid rgba(255,255,255,0.08);background:rgba(15,23,42,0.85);">
        <button class="btn btn-outline" onclick="closeManualPenaltyModal()">Hủy Bỏ</button>
        <button id="btnSubmitPen" class="btn btn-danger" onclick="submitManualPenalty()" style="background:#ef4444;font-weight:700;display:inline-flex;align-items:center;gap:6px;">
          <span>⚡ Trừ Điểm & Báo GVCN Ngay</span>
        </button>
      </div>
    </div>
  </div>"""

if target_pen_modal not in content:
    print("Error: target_pen_modal not found!")
    sys.exit(1)
content = content.replace(target_pen_modal, replacement_pen_modal, 1)
print("Applied 2: modalManualPenalty updated with full Lai Châu criteria & multipliers")

# 3. Update JavaScript logic for Lai Châu Criteria
target_js_anchor = """// ── Sổ Vi Phạm & Báo Cáo Đoàn Thanh Niên ───────────"""

js_laichau_code = """// ── Sổ Vi Phạm & Báo Cáo Đoàn Thanh Niên (Tiêu chí Lai Châu) ──
let manualPenaltyMode = 'PENALTY'; // 'PENALTY' | 'BONUS'
let currentBaseDeductPoint = 1.0;
let cachedDisciplineCriteria = null;

const LAICHAU_CRITERIA_PRESETS = [
  // I. NỘI QUY NHÀ TRƯỜNG (45 ĐIỂM)
  { group: "🏫 I.1 Chuyên Cần & Giờ Giấc (10đ)", items: [
    { text: "Đi học, vào tiết hoặc tập trung muộn dưới 5 phút (-0.5đ)", pts: 0.5, code: "I.1.1" },
    { text: "Đi muộn từ 5 phút trở lên (-1đ)", pts: 1.0, code: "I.1.2" },
    { text: "Nghỉ học có lý do nhưng không đúng thủ tục xin phép (-1đ)", pts: 1.0, code: "I.1.3" },
    { text: "Nghỉ học không phép (-3đ) [Hạ bậc Xuất sắc]", pts: 3.0, code: "I.1.4" },
    { text: "Bỏ tiết, trốn tiết (có mặt nhưng không vào học) (-3đ) [Hạ bậc Xuất sắc]", pts: 3.0, code: "I.1.5" },
    { text: "Tự ý rời khỏi lớp trong giờ học (-1đ)", pts: 1.0, code: "I.1.6" },
    { text: "Không tham gia chào cờ, sinh hoạt bắt buộc (-2đ)", pts: 2.0, code: "I.1.7" },
    { text: "Giả mạo lý do, giấy phép hoặc nhờ điểm danh hộ (-5đ)", pts: 5.0, code: "I.1.8" }
  ]},
  { group: "👔 I.2 Trang Phục, Tác Phong & Giao Tiếp (8đ)", items: [
    { text: "Không mặc đúng đồng phục theo quy định (-1đ)", pts: 1.0, code: "I.2.1" },
    { text: "Không đeo thẻ học sinh (-0.5đ)", pts: 0.5, code: "I.2.2" },
    { text: "Đầu tóc, trang phục, trang sức không phù hợp (-1đ)", pts: 1.0, code: "I.2.3" },
    { text: "Nói tục, chửi bậy, hành vi thiếu văn hóa (-2đ)", pts: 2.0, code: "I.2.4" },
    { text: "Thiếu lễ phép; không chấp hành yêu cầu GV, NV (-3đ)", pts: 3.0, code: "I.2.5" },
    { text: "Xúc phạm danh dự, kỳ thị người khác (-5đ)", pts: 5.0, code: "I.2.6" }
  ]},
  { group: "📚 I.3 Ý Thức Học Tập & Trật Tự (8đ)", items: [
    { text: "Không chuẩn bị bài, thiếu đồ dùng học tập (-0.5đ)", pts: 0.5, code: "I.3.1" },
    { text: "Nói chuyện, làm việc riêng, mất trật tự (-1đ)", pts: 1.0, code: "I.3.2" },
    { text: "Ngủ trong giờ học, giờ tự học (-1đ)", pts: 1.0, code: "I.3.3" },
    { text: "Không chấp hành điều hành của GV/cán bộ lớp (-2đ)", pts: 2.0, code: "I.3.4" },
    { text: "Trao đổi bài, sử dụng tài liệu trong kiểm tra (-5đ)", pts: 5.0, code: "I.3.5" },
    { text: "Gian lận có tổ chức hoặc dùng công nghệ (-8đ)", pts: 8.0, code: "I.3.6" }
  ]},
  { group: "📱 I.4 Sử Dụng Điện Thoại & MXH (7đ)", items: [
    { text: "Sử dụng điện thoại trong giờ học/hoạt động khi chưa phép (-2đ) [Hạ bậc Xuất sắc]", pts: 2.0, code: "I.4.1" },
    { text: "Quay phim, chụp ảnh người khác bôi xấu lên MXH (-5đ)", pts: 5.0, code: "I.4.2" },
    { text: "Đăng tải hình ảnh, thông tin không phù hợp về trường (-5đ)", pts: 5.0, code: "I.4.3" },
    { text: "Bình luận, bôi nhọ, phát tán thông tin sai sự thật (-5đ)", pts: 5.0, code: "I.4.4" },
    { text: "Lập nhóm cô lập, chế giễu hoặc bắt nạt (-10đ) [Hạ bậc Tốt]", pts: 10.0, code: "I.4.5" },
    { text: "Truy cập, lưu giữ, chia sẻ nội dung độc hại (-5đ)", pts: 5.0, code: "I.4.6" }
  ]},
  { group: "🛡️ I.5 An Ninh, An Toàn, Vệ Sinh & Tài Sản (12đ)", items: [
    { text: "Vứt rác bừa bãi; không trực nhật, lao động (-1đ)", pts: 1.0, code: "I.5.1" },
    { text: "Viết, vẽ lên bàn ghế, tường công trình (-3đ)", pts: 3.0, code: "I.5.2" },
    { text: "Không tắt điện, quạt, thiết bị khi không dùng (-2đ)", pts: 2.0, code: "I.5.3" },
    { text: "Làm mất, hư hỏng tài sản nhà trường (-3đ)", pts: 3.0, code: "I.5.4" },
    { text: "Gây gổ, xô xát (-5đ) [Hạ bậc Xuất sắc]", pts: 5.0, code: "I.5.5" },
    { text: "Đánh nhau; tổ chức kích động đánh nhau (-10đ) [Cấm xếp Tốt/Xuất sắc]", pts: 10.0, code: "I.5.6" },
    { text: "Mang hung khí, pháo, chất cháy nổ vào trường (-10đ) [Cấm xếp Tốt/Xuất sắc]", pts: 10.0, code: "I.5.7" },
    { text: "Hút thuốc, thuốc lá điện tử, rượu bia (-15đ) [Cấm xếp Tốt/Xuất sắc]", pts: 15.0, code: "I.5.8" },
    { text: "Trộm cắp, phá hoại tài sản người khác (-10đ) [Cấm xếp Tốt/Xuất sắc]", pts: 10.0, code: "I.5.9" },
    { text: "Tàng trữ, sử dụng chất cấm (-45đ) [Trừ toàn bộ 45đ]", pts: 45.0, code: "I.5.10" }
  ]},

  // II. NỘI QUY KÝ TÚC XÁ / NỘI TRÚ (45 ĐIỂM)
  { group: "⏰ II.1 Giờ Giấc Ký Túc Xá (10đ)", items: [
    { text: "Không dậy đúng giờ; không tập thể dục sáng (-1đ)", pts: 1.0, code: "II.1.1" },
    { text: "Tập trung chậm; không đúng giờ ăn, nghỉ, tự học (-1đ)", pts: 1.0, code: "II.1.2" },
    { text: "Không có mặt khi điểm danh phòng/KTX (-2đ)", pts: 2.0, code: "II.1.3" },
    { text: "Nhờ điểm danh hộ hoặc điểm danh không trung thực (-3đ)", pts: 3.0, code: "II.1.4" },
    { text: "Gây ồn trong giờ ngủ trưa, nghỉ tối (-2đ)", pts: 2.0, code: "II.1.5" },
    { text: "Đi lại, sang phòng khác hoặc về muộn sau giờ quy định (-2đ)", pts: 2.0, code: "II.1.6" }
  ]},
  { group: "🛏️ II.2 Vệ Sinh & Sắp Xếp Phòng Ở KTX (8đ)", items: [
    { text: "Không gấp chăn màn; tư trang, giày dép sai vị trí (-2đ)", pts: 2.0, code: "II.2.1" },
    { text: "Phòng ở có rác, bụi bẩn, mùi khó chịu (-2đ)", pts: 2.0, code: "II.2.2" },
    { text: "Không thực hiện nhiệm vụ trực phòng (-2đ)", pts: 2.0, code: "II.2.3" },
    { text: "Hành lang, cầu thang được giao không sạch (-2đ)", pts: 2.0, code: "II.2.4" },
    { text: "Đổ rác, phơi đồ không đúng nơi quy định (-1đ)", pts: 1.0, code: "II.2.5" },
    { text: "Phòng ở bị xếp loại không đạt khi kiểm tra (-3đ)", pts: 3.0, code: "II.2.6" }
  ]},
  { group: "📖 II.3 Tự Học Buổi Tối KTX (7đ)", items: [
    { text: "Vào giờ tự học muộn; không có sách vở (-1đ)", pts: 1.0, code: "II.3.1" },
    { text: "Nói chuyện, làm việc riêng, ngủ giờ tự học (-1đ)", pts: 1.0, code: "II.3.2" },
    { text: "Tự ý rời vị trí hoặc phòng tự học (-2đ)", pts: 2.0, code: "II.3.3" },
    { text: "Sử dụng điện thoại trong giờ tự học (-2đ) [Hạ bậc Xuất sắc]", pts: 2.0, code: "II.3.4" },
    { text: "Không chấp hành yêu cầu GV trực; bao che (-3đ)", pts: 3.0, code: "II.3.5" }
  ]},
  { group: "🍽️ II.4 Nội Quy Nhà Ăn KTX (5đ)", items: [
    { text: "Đến nhà ăn muộn; không ngồi đúng vị trí (-1đ)", pts: 1.0, code: "II.4.1" },
    { text: "Vắng mặt ở nhà ăn có lý do (-2đ)", pts: 2.0, code: "II.4.2" },
    { text: "Vắng mặt tại nhà ăn không phép (-5đ)", pts: 5.0, code: "II.4.3" },
    { text: "Tự ý mang suất ăn/dụng cụ ra ngoài (-3đ)", pts: 3.0, code: "II.4.4" },
    { text: "Làm mất, hư hỏng dụng cụ nhà ăn (-5đ)", pts: 5.0, code: "II.4.5" }
  ]},
  { group: "🚪 II.5 Ra Vào Trường & Quản Lý Nội Trú (7đ)", items: [
    { text: "Ra khỏi khu nội trú không báo cáo (-3đ)", pts: 3.0, code: "II.5.1" },
    { text: "Ra khỏi trường không có giấy phép (-10đ) [Hạ bậc Xuất sắc]", pts: 10.0, code: "II.5.2" },
    { text: "Về trường muộn sau ngày nghỉ (-3đ)", pts: 3.0, code: "II.5.3" },
    { text: "Tự ý ở lại bên ngoài qua đêm (-15đ) [Cấm xếp Tốt/Xuất sắc]", pts: 15.0, code: "II.5.4" },
    { text: "Trèo tường, vượt rào, đi lối không được phép (-10đ)", pts: 10.0, code: "II.5.5" },
    { text: "Cho mượn giấy ra vào; che giấu bạn ra ngoài (-5đ)", pts: 5.0, code: "II.5.6" },
    { text: "Đưa người ngoài vào KTX khi chưa phép (-5đ)", pts: 5.0, code: "II.5.7" }
  ]},
  { group: "🔒 II.6 An Ninh, An Toàn KTX (8đ)", items: [
    { text: "Tự ý chuyển phòng, chuyển giường, dùng đồ bạn (-2đ)", pts: 2.0, code: "II.6.1" },
    { text: "Gây ồn, mất trật tự, đùa nghịch nguy hiểm (-5đ)", pts: 5.0, code: "II.6.2" },
    { text: "Đun nấu, dùng thiết bị điện trái phép (-10đ)", pts: 10.0, code: "II.6.3" },
    { text: "Tự ý câu mắc điện; vi phạm PCCC (-10đ) [Cấm xếp Tốt/Xuất sắc]", pts: 10.0, code: "II.6.4" },
    { text: "Mang nguồn lửa, chất cháy, pháo, hung khí (-20đ) [Cấm xếp Tốt/Xuất sắc]", pts: 20.0, code: "II.6.5" },
    { text: "Hút thuốc, vape, rượu bia trong KTX (-15đ) [Cấm xếp Tốt/Xuất sắc]", pts: 15.0, code: "II.6.6" },
    { text: "Trộm cắp, đe dọa, bắt nạt trong KTX (-20đ) [Cấm xếp Tốt/Xuất sắc]", pts: 20.0, code: "II.6.7" },
    { text: "Đánh nhau trong khu nội trú (-30đ) [Cấm xếp Tốt/Xuất sắc]", pts: 30.0, code: "II.6.8" },
    { text: "Che giấu không trung thực vi phạm KTX (-10đ)", pts: 10.0, code: "II.6.9" }
  ]},

  // III. Ý THỨC TẬP THỂ, TỰ QUẢN (10 ĐIỂM)
  { group: "👥 III. Ý Thức Tập Thể & Tự Quản (10đ)", items: [
    { text: "Ban cán sự không theo dõi, không báo cáo lớp (-2đ)", pts: 2.0, code: "III.1.1" },
    { text: "Lớp không thực hiện nhiệm vụ được giao (-5đ)", pts: 5.0, code: "III.2" },
    { text: "Báo cáo không trung thực, che giấu (-5đ)", pts: 5.0, code: "III.3" },
    { text: "Không khắc phục sau vi phạm (-5đ)", pts: 5.0, code: "III.4" },
    { text: "Tái diễn cùng vi phạm đã nhắc nhở ở tuần trước (-3đ)", pts: 3.0, code: "III.5" },
    { text: "Không thực hiện đầy đủ cam kết (-5đ)", pts: 5.0, code: "III.6" },
    { text: "Tập thể lớp cô lập, bắt nạt bạn kéo dài (-50đ)", pts: 50.0, code: "III.7" }
  ]},

  // IV. ĐIỂM CỘNG THI ĐUA (Tối đa +10đ/tuần)
  { group: "🌟 IV. Điểm Cộng Thi Đua (Tối đa +10đ/tuần)", is_bonus: true, items: [
    { text: "Cả tuần không có học sinh vi phạm (+10đ)", pts: -10.0, is_bonus: true, code: "IV.1" },
    { text: "Phòng ở được xếp loại xuất sắc cả tuần (+2đ/phòng)", pts: -2.0, is_bonus: true, code: "IV.2" },
    { text: "Ngăn chặn kịp thời nguy cơ mất an toàn (+5đ)", pts: -5.0, is_bonus: true, code: "IV.3" },
    { text: "Nhặt được của rơi trả người mất (+5đ)", pts: -5.0, is_bonus: true, code: "IV.4" },
    { text: "Có mô hình tự quản hiệu quả (+3đ)", pts: -3.0, is_bonus: true, code: "IV.5" },
    { text: "Tiết học xếp loại Tốt trong sổ đầu bài (+2đ/tiết)", pts: -2.0, is_bonus: true, code: "IV.8" },
    { text: "Tuần có 90% đến <100% tiết Tốt (+5đ)", pts: -5.0, is_bonus: true, code: "IV.9" },
    { text: "Tuần có 100% số tiết xếp loại Tốt (+7đ)", pts: -7.0, is_bonus: true, code: "IV.10" },
    { text: "Thực hiện xuất sắc nhiệm vụ đột xuất (+10đ)", pts: -10.0, is_bonus: true, code: "IV.7" }
  ]},
  { group: "✏️ Khác (Tự Nhập Điểm)", items: [
    { text: "Tự nhập hành vi & số điểm tùy chỉnh...", pts: 1.0, code: "CUSTOM" }
  ]}
];

function populateManualPenSelectOptions(mode = 'PENALTY') {
  const sel = document.getElementById('manualPenReasonType');
  if (!sel) return;

  const filtered = LAICHAU_CRITERIA_PRESETS.filter(g => mode === 'BONUS' ? g.is_bonus : !g.is_bonus);
  sel.innerHTML = filtered.map(g => `
    <optgroup label="${escHtml(g.group)}">
      ${g.items.map(it => `
        <option value="${escHtml(it.text)}" data-points="${it.pts}" data-code="${it.code}" data-bonus="${it.is_bonus ? 1 : 0}">
          ${escHtml(it.text)}
        </option>
      `).join('')}
    </optgroup>
  `).join('');

  if (sel.options.length > 0) {
    onManualPenReasonChange(sel.options[0].value);
  }
}

function setManualPenaltyMode(mode) {
  manualPenaltyMode = mode;
  const btnPen = document.getElementById('btnPenModePenalty');
  const btnBon = document.getElementById('btnPenModeBonus');
  const header = document.getElementById('manualPenModalHeader');
  const multWrap = document.getElementById('penMultipliersWrap');
  const lblPts = document.getElementById('lblPenPoints');
  const ptsInput = document.getElementById('manualPenPoints');
  const btnSubmit = document.getElementById('btnSubmitPen');

  if (mode === 'BONUS') {
    if (btnPen) { btnPen.className = 'btn btn-xs btn-outline'; btnPen.style.borderColor = 'rgba(239,68,68,0.5)'; btnPen.style.color = '#ef4444'; }
    if (btnBon) { btnBon.className = 'btn btn-xs btn-primary'; btnBon.style.background = '#10b981'; btnBon.style.borderColor = '#10b981'; }
    if (header) header.textContent = '🌟 Ghi Nhận Điểm Cộng Thi Đua Tuần';
    if (multWrap) multWrap.style.display = 'none';
    if (lblPts) { lblPts.textContent = 'Số Điểm Cộng: *'; lblPts.style.color = '#34d399'; }
    if (ptsInput) { ptsInput.style.color = '#10b981'; ptsInput.style.borderColor = 'rgba(16,185,129,0.5)'; }
    if (btnSubmit) {
      btnSubmit.className = 'btn btn-primary';
      btnSubmit.style.background = '#10b981';
      btnSubmit.innerHTML = '<span>🌟 Cộng Điểm & Ghi Sổ Thi Đua</span>';
    }
  } else {
    if (btnPen) { btnPen.className = 'btn btn-xs btn-primary'; btnPen.style.background = '#ef4444'; btnPen.style.borderColor = '#ef4444'; }
    if (btnBon) { btnBon.className = 'btn btn-xs btn-outline'; btnBon.style.borderColor = 'rgba(16,185,129,0.5)'; btnBon.style.color = '#10b981'; }
    if (header) header.textContent = '🚨 Ghi Nhận Vi Phạm Nội Quy & Trừ Điểm';
    if (multWrap) multWrap.style.display = 'flex';
    if (lblPts) { lblPts.textContent = 'Số Điểm Bị Trừ: *'; lblPts.style.color = 'var(--muted)'; }
    if (ptsInput) { ptsInput.style.color = '#ef4444'; ptsInput.style.borderColor = 'rgba(239,68,68,0.5)'; }
    if (btnSubmit) {
      btnSubmit.className = 'btn btn-danger';
      btnSubmit.style.background = '#ef4444';
      btnSubmit.innerHTML = '<span>⚡ Trừ Điểm & Báo GVCN Ngay</span>';
    }
  }

  populateManualPenSelectOptions(mode);
}

function onPenMultiplierChange(changed) {
  const r2 = document.getElementById('chkPenRepeat2');
  const r3 = document.getElementById('chkPenRepeat3');
  const sinc = document.getElementById('chkPenSincere');

  // repeat2 & repeat3 are mutually exclusive
  if (changed === 'repeat2' && r2?.checked && r3) r3.checked = false;
  if (changed === 'repeat3' && r3?.checked && r2) r2.checked = false;

  let multiplier = 1.0;
  if (r2?.checked) multiplier = 1.5;
  else if (r3?.checked) multiplier = 2.0;

  if (sinc?.checked) multiplier *= 0.7; // giảm 30%

  const ptsInput = document.getElementById('manualPenPoints');
  if (ptsInput) {
    const finalPts = Math.max(0.1, Math.round(currentBaseDeductPoint * multiplier * 10) / 10);
    ptsInput.value = finalPts;
  }
}
"""

replacement_js_full = js_laichau_code + "\n" + target_js_anchor

if target_js_anchor not in content:
    print("Error: target_js_anchor not found!")
    sys.exit(1)
content = content.replace(target_js_anchor, replacement_js_full, 1)
print("Applied 3: JS Criteria Presets and Helpers added")

# 4. Update onManualPenReasonChange and submitManualPenalty in JS
target_old_pen_handlers = """function onManualPenReasonChange(val) {
  const titleInput = document.getElementById('manualPenTitle');
  const ptsInput = document.getElementById('manualPenPoints');
  if (!titleInput || !ptsInput) return;

  if (val === 'CUSTOM') {
    titleInput.value = '';
    ptsInput.value = 2;
    titleInput.focus();
    return;
  }
  titleInput.value = val;
  if (val.includes('(-10đ)')) ptsInput.value = 10;
  else if (val.includes('(-5đ)')) ptsInput.value = 5;
  else if (val.includes('(-3đ)')) ptsInput.value = 3;
  else if (val.includes('(-2đ)')) ptsInput.value = 2;
  else if (val.includes('(-1đ)')) ptsInput.value = 1;
}"""

replacement_new_pen_handlers = """function onManualPenReasonChange(val) {
  const titleInput = document.getElementById('manualPenTitle');
  const ptsInput = document.getElementById('manualPenPoints');
  const sel = document.getElementById('manualPenReasonType');
  if (!titleInput || !ptsInput || !sel) return;

  const opt = sel.options[sel.selectedIndex];
  if (!opt) return;

  const code = opt.getAttribute('data-code');
  if (code === 'CUSTOM') {
    titleInput.value = '';
    ptsInput.value = 1.0;
    currentBaseDeductPoint = 1.0;
    titleInput.focus();
    return;
  }

  titleInput.value = val.split(' (')[0].trim();
  const basePts = Math.abs(parseFloat(opt.getAttribute('data-points')) || 1.0);
  currentBaseDeductPoint = basePts;

  // Re-apply multipliers if checkboxes are active
  onPenMultiplierChange();
}"""

if target_old_pen_handlers not in content:
    print("Error: target_old_pen_handlers not found!")
    sys.exit(1)
content = content.replace(target_old_pen_handlers, replacement_new_pen_handlers, 1)
print("Applied 4: onManualPenReasonChange updated for Lai Châu criteria")

# 5. Update openManualPenaltyModal to call setManualPenaltyMode('PENALTY')
target_open_modal = """async function openManualPenaltyModal() {
  const modal = document.getElementById('modalManualPenalty');
  if (!modal) return;
  modal.style.display = 'flex';"""

replacement_open_modal = """async function openManualPenaltyModal() {
  const modal = document.getElementById('modalManualPenalty');
  if (!modal) return;
  modal.style.display = 'flex';
  setManualPenaltyMode('PENALTY');"""

if target_open_modal not in content:
    print("Error: target_open_modal not found!")
    sys.exit(1)
content = content.replace(target_open_modal, replacement_open_modal, 1)
print("Applied 5: openManualPenaltyModal initializes Lai Châu criteria")

# 6. Update submitManualPenalty to pass is_bonus and float
target_sub_pen = """async function submitManualPenalty() {
  const studentId = parseInt(document.getElementById('manualPenStudentSelect').value);
  if (!studentId) {
    toast('⚠️ Vui lòng chọn học sinh', 'Bạn cần chọn học sinh để lập biên bản vi phạm.', 'warning');
    return;
  }
  const points = parseInt(document.getElementById('manualPenPoints').value) || 2;
  const title = document.getElementById('manualPenTitle').value.trim() || 'Vi phạm kỷ luật nề nếp';
  const details = document.getElementById('manualPenDetails').value.trim();

  try {
    const sid = schoolId || currentUser?.school_id || 10;
    await api('POST', `/api/v1/s/${sid}/attendance/violations/manual-penalty`, {
      student_id: studentId,
      points_deducted: points,
      violation_title: title,
      violation_details: details
    });

    closeManualPenaltyModal();
    toast('✅ LẬP BIÊN BẢN THÀNH CÔNG', `Đã trừ -${points} điểm và gửi cảnh báo trực tiếp tới GVCN của học sinh.`, 'success');
    loadTodayViolations();
    loadClassSummary();
  } catch(e) {
    toast('❌ LỖI', e.detail || e.message || 'Không thể lập biên bản vi phạm', 'error');
  }
}"""

replacement_sub_pen = """async function submitManualPenalty() {
  const studentId = parseInt(document.getElementById('manualPenStudentSelect').value);
  if (!studentId) {
    toast('⚠️ Vui lòng chọn học sinh', 'Bạn cần chọn học sinh để lập biên bản / khen thưởng.', 'warning');
    return;
  }
  const rawPts = parseFloat(document.getElementById('manualPenPoints').value) || 1.0;
  const isBonus = (manualPenaltyMode === 'BONUS');
  const points = isBonus ? -Math.abs(rawPts) : Math.abs(rawPts);
  const title = document.getElementById('manualPenTitle').value.trim() || (isBonus ? 'Khen thưởng thi đua' : 'Vi phạm kỷ luật nề nếp');
  const details = document.getElementById('manualPenDetails').value.trim();

  try {
    const sid = schoolId || currentUser?.school_id || 10;
    const res = await api('POST', `/api/v1/s/${sid}/attendance/violations/manual-penalty`, {
      student_id: studentId,
      points_deducted: points,
      violation_title: title,
      violation_details: details,
      is_bonus: isBonus
    });

    closeManualPenaltyModal();
    const actionTxt = isBonus ? `Cộng +${Math.abs(points)}đ biểu dương` : `Trừ -${points}đ nề nếp`;
    toast(isBonus ? '🎉 BIỂU DƯƠNG THÀNH CÔNG' : '✅ LẬP BIÊN BẢN THÀNH CÔNG', `Đã ${actionTxt} theo tiêu chí Lai Châu và thông báo tới GVCN.`, 'success');
    loadTodayViolations();
    loadClassSummary();
  } catch(e) {
    toast('❌ LỖI', e.detail || e.message || 'Không thể ghi nhận chấm điểm', 'error');
  }
}"""

if target_sub_pen not in content:
    print("Error: target_sub_pen not found!")
    sys.exit(1)
content = content.replace(target_sub_pen, replacement_sub_pen, 1)
print("Applied 6: submitManualPenalty handles float and bonus")

# 7. Update loadClassSummary table row rendering to display Lai Châu 5 ratings and demotion warnings
target_summary_badges = """      const scoreColor = c.discipline_score >= 95 ? '#10b981' : (c.discipline_score >= 80 ? '#f59e0b' : '#ef4444');
      const ptsText = c.total_points_deducted > 0
        ? `<span style="color:#ef4444;font-weight:800;font-size:0.95rem;">-${c.total_points_deducted}đ</span>`
        : `<span style="color:#10b981;font-weight:700;">0đ</span>`;

      let statusBadge = `<span class="badge" style="background:rgba(16,185,129,0.15);color:#10b981;border:1px solid rgba(16,185,129,0.3);padding:3px 8px;border-radius:12px;">Xuất Sắc</span>`;
      if (c.total_points_deducted > 10) {
        statusBadge = `<span class="badge" style="background:rgba(239,68,68,0.18);color:#ef4444;border:1px solid rgba(239,68,68,0.3);padding:3px 8px;border-radius:12px;">Cần Chấn Chỉnh</span>`;
      } else if (c.total_points_deducted > 0) {
        statusBadge = `<span class="badge" style="background:rgba(245,158,11,0.15);color:#f59e0b;border:1px solid rgba(245,158,11,0.3);padding:3px 8px;border-radius:12px;">Khá / Cần Lưu Ý</span>`;
      }"""

replacement_summary_badges = """      const scoreColor = c.discipline_score >= 95 ? '#10b981' : (c.discipline_score >= 85 ? '#22c55e' : (c.discipline_score >= 70 ? '#eab308' : (c.discipline_score >= 50 ? '#f97316' : '#ef4444')));
      const ptsText = c.total_points_deducted > 0
        ? `<span style="color:#ef4444;font-weight:800;font-size:0.95rem;">-${c.total_points_deducted}đ</span>`
        : `<span style="color:#10b981;font-weight:700;">0đ</span>`;

      // Xếp loại 5 bậc chuẩn Lai Châu (Mục VIII)
      let statusBadge = '';
      const cls = c.classification || (c.discipline_score >= 95 ? 'Xuất sắc' : (c.discipline_score >= 85 ? 'Tốt' : (c.discipline_score >= 70 ? 'Khá' : (c.discipline_score >= 50 ? 'Trung bình' : 'Chưa đạt'))));
      if (cls === 'Xuất sắc') {
        statusBadge = `<span class="badge" style="background:rgba(16,185,129,0.18);color:#10b981;border:1px solid rgba(16,185,129,0.3);padding:3px 8px;border-radius:12px;font-weight:700;">Xuất Sắc 🏆</span>`;
      } else if (cls === 'Tốt') {
        statusBadge = `<span class="badge" style="background:rgba(34,197,94,0.18);color:#22c55e;border:1px solid rgba(34,197,94,0.3);padding:3px 8px;border-radius:12px;font-weight:700;">Tốt ⭐</span>`;
      } else if (cls === 'Khá') {
        statusBadge = `<span class="badge" style="background:rgba(234,179,8,0.18);color:#eab308;border:1px solid rgba(234,179,8,0.3);padding:3px 8px;border-radius:12px;font-weight:700;">Khá</span>`;
      } else if (cls === 'Trung bình') {
        statusBadge = `<span class="badge" style="background:rgba(249,115,22,0.18);color:#f97316;border:1px solid rgba(249,115,22,0.3);padding:3px 8px;border-radius:12px;font-weight:700;">Trung Bình</span>`;
      } else {
        statusBadge = `<span class="badge" style="background:rgba(239,68,68,0.18);color:#ef4444;border:1px solid rgba(239,68,68,0.3);padding:3px 8px;border-radius:12px;font-weight:700;">Chưa Đạt ⚠️</span>`;
      }

      if (c.is_demoted) {
        statusBadge += `<div style="font-size:0.68rem;color:#f87171;margin-top:3px;max-width:140px;line-height:1.2;" title="${escHtml(c.demoted_reason||'')}">⚠️ ${escHtml(c.demoted_reason||'Hạ bậc thi đua')}</div>`;
      }"""

if target_summary_badges not in content:
    print("Error: target_summary_badges not found!")
    sys.exit(1)
content = content.replace(target_summary_badges, replacement_summary_badges, 1)
print("Applied 7: loadClassSummary displays official Lai Châu 5 ratings & demotions")

# Write output file
html_path.write_text(content, encoding="utf-8")
print(f"Successfully patched {html_path}! New length: {len(content)} characters, {content.count(chr(10))} lines.")
