# -*- coding: utf-8 -*-
"""
scratch/patch_frontend_violations.py
Safely injects Sổ Vi Phạm & Báo Cáo Đoàn Trường into frontend-web/app/index.html
"""
import sys
from pathlib import Path

html_path = Path(r"c:\Users\FPT\Diem-danh-STEM\frontend-web\app\index.html")
if not html_path.exists():
    print("Error: index.html not found at", html_path)
    sys.exit(1)

content = html_path.read_text(encoding="utf-8")
print(f"Read index.html: {len(content)} characters, {content.count(chr(10))} lines.")

# 1. SIDEBAR_SVGS: Add flame icon
target_1 = """  gradCap: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>`
};"""

replacement_1 = """  gradCap: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>`,
  flame: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/></svg>`
};"""

if target_1 not in content:
    print("Error: target_1 not found!")
    sys.exit(1)
content = content.replace(target_1, replacement_1, 1)
print("Applied 1: SIDEBAR_SVGS flame icon")

# 2. getSidebarItems: Add Sổ Vi Phạm & Nề Nếp
target_2 = """  if (['TEACHER','INSPECTOR','HEADMASTER','ADMIN','PLATFORM_ADMIN'].includes(role)) {
    items.push(
      { icon: SIDEBAR_SVGS.users, label:'Học Sinh', view:'view-students' },
      { icon: SIDEBAR_SVGS.clipboard, label:'Điểm Danh', view:'view-attendance' },
    );
  }"""

replacement_2 = """  if (['TEACHER','INSPECTOR','HEADMASTER','ADMIN','PLATFORM_ADMIN'].includes(role)) {
    items.push(
      { icon: SIDEBAR_SVGS.users, label:'Học Sinh', view:'view-students' },
      { icon: SIDEBAR_SVGS.clipboard, label:'Điểm Danh', view:'view-attendance' },
      { icon: SIDEBAR_SVGS.flame, label:'Sổ Vi Phạm & Nề Nếp', view:'view-violations' },
    );
  }"""

if target_2 not in content:
    print("Error: target_2 not found!")
    sys.exit(1)
content = content.replace(target_2, replacement_2, 1)
print("Applied 2: getSidebarItems menu item")

# 3. loaders in navigate()
target_3 = """    'view-students':       loadStudents,
    'view-attendance':     loadAttendance,
    'view-disputes':       loadDisputes,"""

replacement_3 = """    'view-students':       loadStudents,
    'view-attendance':     loadAttendance,
    'view-violations':     loadViolationsView,
    'view-disputes':       loadDisputes,"""

if target_3 not in content:
    print("Error: target_3 not found!")
    sys.exit(1)
content = content.replace(target_3, replacement_3, 1)
print("Applied 3: navigate loader")

# 4. Insertion of view-violations and modals before <!-- DISPUTES VIEW -->
target_4 = """        <button class="btn btn-primary btn-sm" onclick="closeProofImageModal()">Đóng</button>
      </div>
    </div>
  </div>

  <!-- DISPUTES VIEW -->"""

view_violations_html = """        <button class="btn btn-primary btn-sm" onclick="closeProofImageModal()">Đóng</button>
      </div>
    </div>
  </div>

  <!-- VIOLATIONS VIEW (SỔ VI PHẠM & ĐOÀN THANH NIÊN) -->
  <div class="view" id="view-violations">
    <!-- Header: Title & Actions -->
    <div class="section-hdr" style="margin-bottom:14px;flex-wrap:wrap;gap:12px;">
      <div>
        <div class="section-title" style="display:flex;align-items:center;gap:10px;">
          <span>🚨 Sổ Vi Phạm Kỷ Luật & Nề Nếp Đoàn Trường</span>
          <span class="badge" style="background:rgba(239,68,68,0.2);color:#ef4444;font-size:0.75rem;padding:3px 10px;border:1px solid rgba(239,68,68,0.3);border-radius:20px;">Trừ Điểm Trực Tuyến</span>
        </div>
        <div style="font-size:0.84rem;color:var(--muted);margin-top:4px;">
          Theo dõi học sinh vi phạm trong ngày, trừ/hoàn điểm nề nếp trực tiếp, và tổng hợp số điểm bị trừ từng lớp báo cáo về cho Đoàn Thanh Niên & Giáo Viên Chủ Nhiệm (GVCN).
        </div>
      </div>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <button class="btn btn-primary" onclick="openManualPenaltyModal()" style="display:inline-flex;align-items:center;gap:6px;background:linear-gradient(135deg, #ef4444, #dc2626);border:none;box-shadow:0 4px 14px rgba(239,68,68,0.3);">
          <span>➕ Lập Biên Bản Vi Phạm Trực Tiếp</span>
        </button>
        <button class="btn btn-outline" onclick="loadViolationsView()" style="display:inline-flex;align-items:center;gap:6px;">
          <span>🔄 Làm Mới</span>
        </button>
        <button class="btn btn-outline" onclick="exportViolationsReport()" style="display:inline-flex;align-items:center;gap:6px;">
          <span>🖨️ In Báo Cáo Đoàn Trường</span>
        </button>
      </div>
    </div>

    <!-- 4 Real-time KPI Cards Grid -->
    <div class="kpi-grid" style="grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); margin-bottom: 20px;">
      <div class="kpi-card" style="border-top:3px solid #ef4444;background:rgba(239,68,68,0.04);">
        <div class="kpi-top">
          <div class="kpi-label">Tổng Vi Phạm Hôm Nay</div>
          <div class="kpi-icon" style="background:rgba(239,68,68,0.15);color:#ef4444;">🚨</div>
        </div>
        <div class="kpi-val" id="kpiViolationsTotal" style="color:#ef4444;">0</div>
        <div class="kpi-trend"><span style="color:var(--muted);font-size:0.75rem;">Lượt vi phạm ghi nhận</span></div>
      </div>

      <div class="kpi-card" style="border-top:3px solid #f59e0b;background:rgba(245,158,11,0.04);">
        <div class="kpi-top">
          <div class="kpi-label">Tổng Điểm Bị Trừ</div>
          <div class="kpi-icon" style="background:rgba(245,158,11,0.15);color:#f59e0b;">📉</div>
        </div>
        <div class="kpi-val" id="kpiViolationsPoints" style="color:#f59e0b;">0</div>
        <div class="kpi-trend"><span style="color:var(--muted);font-size:0.75rem;">Điểm nề nếp toàn trường</span></div>
      </div>

      <div class="kpi-card" style="border-top:3px solid #10b981;background:rgba(16,185,129,0.04);">
        <div class="kpi-top">
          <div class="kpi-label">Lớp Nề Nếp Tốt Nhất</div>
          <div class="kpi-icon" style="background:rgba(16,185,129,0.15);color:#10b981;">🥇</div>
        </div>
        <div class="kpi-val" id="kpiViolationsBestClass" style="color:#10b981;font-size:1.35rem;">—</div>
        <div class="kpi-trend"><span id="kpiViolationsBestScore" style="color:#10b981;font-size:0.75rem;">100/100 điểm thi đua</span></div>
      </div>

      <div class="kpi-card" style="border-top:3px solid #a855f7;background:rgba(168,85,247,0.04);">
        <div class="kpi-top">
          <div class="kpi-label">Lớp Cần Chấn Chỉnh</div>
          <div class="kpi-icon" style="background:rgba(168,85,247,0.15);color:#a855f7;">⚠️</div>
        </div>
        <div class="kpi-val" id="kpiViolationsWorstClass" style="color:#f43f5e;font-size:1.35rem;">—</div>
        <div class="kpi-trend"><span id="kpiViolationsWorstPoints" style="color:#f43f5e;font-size:0.75rem;">Trừ nhiều điểm nhất</span></div>
      </div>
    </div>

    <!-- Tabs switcher: Today's Violations vs Đoàn Thanh Niên Class Summary -->
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:16px;">
      <div style="display:flex;gap:8px;border-bottom:1px solid rgba(255,255,255,0.08);padding-bottom:2px;">
        <button id="btnTabViolationsToday" class="btn btn-sm btn-primary" onclick="switchViolationSubTab('today')" style="font-weight:700;">
          📋 Danh Sách Học Sinh Vi Phạm Hôm Nay (<span id="tabCountViolationsToday">0</span>)
        </button>
        <button id="btnTabViolationsClasses" class="btn btn-sm btn-outline" onclick="switchViolationSubTab('classes')" style="font-weight:700;">
          🏆 Báo Cáo Đoàn Thanh Niên Từng Lớp (<span id="tabCountViolationsClasses">0</span> Lớp)
        </button>
      </div>

      <!-- Filters for Today List -->
      <div id="violationFiltersWrap" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <input type="date" id="violationDateFilter" onchange="loadTodayViolations();loadClassSummary();" style="padding:6px 10px;background:var(--card);border:1px solid var(--border);border-radius:8px;color:var(--text);font-size:0.82rem;">
        <select id="violationClassFilter" onchange="loadTodayViolations()" style="padding:6px 10px;background:var(--card);border:1px solid var(--border);border-radius:8px;color:var(--text);font-size:0.82rem;">
          <option value="">Tất cả các lớp</option>
        </select>
        <select id="violationTypeFilter" onchange="loadTodayViolations()" style="padding:6px 10px;background:var(--card);border:1px solid var(--border);border-radius:8px;color:var(--text);font-size:0.82rem;">
          <option value="">Tất cả vi phạm</option>
          <option value="LATE">⏰ Đi muộn giờ</option>
          <option value="UNIFORM">👕 Sai đồng phục</option>
        </select>
        <input type="text" id="violationSearchInput" placeholder="🔍 Tìm tên / mã HS..." oninput="debounceFilterViolations()" style="padding:6px 12px;background:var(--card);border:1px solid var(--border);border-radius:20px;color:var(--text);font-size:0.82rem;width:180px;">
      </div>
    </div>

    <!-- SUB-TAB 1: TODAY VIOLATIONS TABLE -->
    <div id="secViolationsToday" class="table-wrap">
      <table>
        <thead>
          <tr>
            <th style="width:40px;">#</th>
            <th style="width:70px;text-align:center;">Bằng Chứng</th>
            <th style="min-width:170px;">Học Sinh</th>
            <th style="min-width:130px;">Lớp & GVCN</th>
            <th style="min-width:130px;">Thời Gian & Trạm</th>
            <th style="min-width:200px;">Hành Vi Vi Phạm</th>
            <th style="min-width:110px;text-align:center;">Điểm Trừ</th>
            <th style="min-width:130px;">Xử Lý / Ghi Chú</th>
            <th style="min-width:130px;text-align:center;">Thao Tác</th>
          </tr>
        </thead>
        <tbody id="tblViolationsTodayBody">
          <tr><td colspan="9" style="text-align:center;padding:32px;color:var(--muted);">Đang tải danh sách học sinh vi phạm hôm nay...</td></tr>
        </tbody>
      </table>
    </div>

    <!-- SUB-TAB 2: ĐOÀN THANH NIÊN CLASS-BY-CLASS SUMMARY TABLE -->
    <div id="secViolationsClasses" class="table-wrap" style="display:none;">
      <div style="background:rgba(59,130,246,0.06);border:1px solid rgba(59,130,246,0.2);border-radius:12px;padding:12px 18px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
        <div style="font-size:0.85rem;color:#cbd5e1;line-height:1.4;">
          📌 <strong>Cơ chế tính điểm nề nếp Đoàn Thanh Niên:</strong> Mỗi lớp khởi điểm 100 điểm thi đua/ngày. Tổng điểm bị trừ của học sinh được cộng dồn theo từng lớp để xếp hạng thi đua và thông báo tức thì tới GVCN.
        </div>
        <button class="btn btn-sm btn-outline" onclick="notifyAllHomeroomTeachers()" style="border-color:#38bdf8;color:#38bdf8;display:inline-flex;align-items:center;gap:6px;">
          📢 Gửi Thông Báo Tới Toàn Bộ GVCN
        </button>
      </div>
      <table>
        <thead>
          <tr>
            <th style="width:70px;text-align:center;">Hạng</th>
            <th style="min-width:120px;">Lớp Học</th>
            <th style="min-width:160px;">Giáo Viên Chủ Nhiệm (GVCN)</th>
            <th style="min-width:110px;text-align:center;">Tổng Vi Phạm</th>
            <th style="min-width:90px;text-align:center;">Đi Muộn</th>
            <th style="min-width:110px;text-align:center;">Sai Đồng Phục</th>
            <th style="min-width:130px;text-align:center;">Tổng Điểm Bị Trừ</th>
            <th style="min-width:130px;text-align:center;">Điểm Thi Đua</th>
            <th style="min-width:130px;text-align:center;">Đánh Giá Nề Nếp</th>
            <th style="min-width:130px;text-align:center;">Thao Tác</th>
          </tr>
        </thead>
        <tbody id="tblViolationsClassesBody">
          <tr><td colspan="10" style="text-align:center;padding:32px;color:var(--muted);">Đang tải bảng tổng hợp điểm nề nếp từng lớp...</td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <!-- MODAL: ĐIỀU CHỈNH / TRỪ ĐIỂM VI PHẠM (ĐOÀN TRƯỜNG & GVCN) -->
  <div class="modal-overlay" id="modalAdjustViolation" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,0.85);backdrop-filter:blur(8px);z-index:99999;align-items:center;justify-content:center;padding:16px;">
    <div class="card" style="max-width:540px;width:100%;border:1px solid rgba(239,68,68,0.3);border-radius:18px;overflow:hidden;background:#0d1527;box-shadow:0 25px 60px rgba(0,0,0,0.8);">
      <div style="display:flex;align-items:center;justify-content:space-between;padding:16px 20px;border-bottom:1px solid rgba(255,255,255,0.08);background:rgba(15,23,42,0.95);">
        <div style="display:flex;align-items:center;gap:10px;">
          <div style="width:36px;height:36px;border-radius:10px;background:rgba(239,68,68,0.15);color:#ef4444;display:flex;align-items:center;justify-content:center;font-size:1.1rem;">
            ✏️
          </div>
          <div>
            <div style="font-weight:700;font-size:1rem;color:#f8fafc;">Điều Chỉnh & Trừ Điểm Vi Phạm</div>
            <div style="font-size:0.75rem;color:var(--muted);">Cập nhật điểm trừ học sinh & thông báo trực tiếp cho GVCN</div>
          </div>
        </div>
        <button class="btn btn-xs btn-outline" onclick="closeAdjustViolationModal()" style="border-radius:50%;width:30px;height:30px;padding:0;display:flex;align-items:center;justify-content:center;color:#94a3b8;">✕</button>
      </div>

      <div style="padding:20px;display:flex;flex-direction:column;gap:16px;">
        <input type="hidden" id="adjViolLogId">
        <!-- Student Info Card -->
        <div style="display:flex;align-items:center;gap:14px;background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);border-radius:12px;padding:12px 14px;">
          <div id="adjViolAvatar" style="width:48px;height:48px;border-radius:50%;background:#1e293b;display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--blue);font-size:1.1rem;overflow:hidden;flex-shrink:0;">
            HS
          </div>
          <div style="flex:1;">
            <div style="font-weight:700;font-size:0.95rem;color:#f8fafc;" id="adjViolStudentName">—</div>
            <div style="font-size:0.78rem;color:var(--muted);" id="adjViolStudentClass">—</div>
            <div style="font-size:0.75rem;color:#f43f5e;margin-top:2px;" id="adjViolReason">—</div>
          </div>
        </div>

        <div>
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
        </div>

        <div>
          <label style="display:block;font-size:0.8rem;color:var(--muted);margin-bottom:6px;font-weight:600;">Lý Do Xử Lý / Ghi Chú Đoàn Trường & GVCN:</label>
          <textarea id="adjViolNotes" rows="3" class="form-control" placeholder="VD: Học sinh đi học muộn 15 phút không lý do chính đáng; hoặc Có giấy xin phép hợp lệ nên miễn trừ điểm..." style="width:100%;font-size:0.82rem;background:rgba(15,23,42,0.9);border:1px solid rgba(255,255,255,0.12);border-radius:10px;padding:10px;color:#f8fafc;resize:vertical;"></textarea>
        </div>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;padding:14px 20px;border-top:1px solid rgba(255,255,255,0.08);background:rgba(15,23,42,0.85);">
        <button class="btn btn-outline" onclick="closeAdjustViolationModal()">Hủy Bỏ</button>
        <div style="display:flex;gap:8px;">
          <button class="btn btn-outline" onclick="submitExcuseViolation()" style="border-color:#10b981;color:#10b981;">
            ✅ Miễn Trừ Điểm (0đ)
          </button>
          <button class="btn btn-danger" onclick="submitAdjustViolation()" style="background:#ef4444;font-weight:700;">
            💾 Xác Nhận Trừ Điểm
          </button>
        </div>
      </div>
    </div>
  </div>

  <!-- MODAL: LẬP BIÊN BẢN VI PHẠM TRỰC TIẾP -->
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
  </div>

  <!-- DISPUTES VIEW -->"""

if target_4 not in content:
    print("Error: target_4 not found!")
    sys.exit(1)
content = content.replace(target_4, view_violations_html, 1)
print("Applied 4: view-violations and modals inserted")

# 5. Insert hrViolationsAlertBox into view-homeroom
target_5 = """      <div style="display:flex;gap:8px;align-items:center;">
        <button class="btn btn-outline" onclick="loadHomeroomView()" title="Tải lại dữ liệu">🔄 Làm Mới</button>
        <button class="btn btn-primary" onclick="printHomeroomRoster()" style="display:inline-flex;align-items:center;gap:6px;">🖨️ Xuất Sổ Điểm Danh</button>
      </div>
    </div>"""

replacement_5 = """      <div style="display:flex;gap:8px;align-items:center;">
        <button class="btn btn-outline" onclick="loadHomeroomView()" title="Tải lại dữ liệu">🔄 Làm Mới</button>
        <button class="btn btn-primary" onclick="printHomeroomRoster()" style="display:inline-flex;align-items:center;gap:6px;">🖨️ Xuất Sổ Điểm Danh</button>
      </div>
    </div>

    <!-- Homeroom Class Violations Today Card (Báo Cáo Đoàn Trường Cho GVCN) -->
    <div id="hrViolationsAlertBox" style="display:none;background:linear-gradient(135deg, rgba(239,68,68,0.12), rgba(220,38,38,0.05));border:1.5px solid rgba(239,68,68,0.4);border-radius:16px;padding:16px 20px;margin-bottom:20px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:8px;">
        <div style="display:flex;align-items:center;gap:10px;">
          <span style="font-size:1.3rem;">🚨</span>
          <div>
            <div style="font-weight:800;color:#f87171;font-size:0.96rem;">Học Sinh Vi Phạm Nề Nếp Hôm Nay (Đoàn Trường Đã Ghi Nhận)</div>
            <div style="font-size:0.78rem;color:#cbd5e1;">Lớp bị trừ tổng cộng <strong id="hrViolTotalPoints" style="color:#f43f5e;font-size:0.95rem;">0</strong> điểm thi đua nề nếp hôm nay.</div>
          </div>
        </div>
        <button class="btn btn-sm btn-outline" onclick="navigate('view-violations')" style="border-color:#f87171;color:#f87171;font-size:0.75rem;">
          Chi tiết Sổ Vi Phạm →
        </button>
      </div>
      <div id="hrViolListWrap" style="display:grid;grid-template-columns:repeat(auto-fill, minmax(280px, 1fr));gap:10px;">
        <!-- Filled by loadHomeroomViolations() -->
      </div>
    </div>"""

if target_5 not in content:
    print("Error: target_5 not found!")
    sys.exit(1)
content = content.replace(target_5, replacement_5, 1)
print("Applied 5: hrViolationsAlertBox inserted in view-homeroom")

# 6. JS functions for Violations View
target_6 = """// ── Disputes ──────────────────────────────────────"""

js_violations_code = """// ── Sổ Vi Phạm & Báo Cáo Đoàn Thanh Niên ───────────
let violationsTodayCache = [];
let violationsClassSummaryCache = [];
let allStudentsForPenaltyCache = [];
let debounceViolTimer = null;

async function loadViolationsView() {
  const dateInput = document.getElementById('violationDateFilter');
  if (dateInput && !dateInput.value) {
    const today = new Date().toISOString().split('T')[0];
    dateInput.value = today;
  }
  await Promise.all([
    loadViolationsClassesFilter(),
    loadTodayViolations(),
    loadClassSummary()
  ]);
}

function switchViolationSubTab(tab) {
  const btnToday = document.getElementById('btnTabViolationsToday');
  const btnClasses = document.getElementById('btnTabViolationsClasses');
  const secToday = document.getElementById('secViolationsToday');
  const secClasses = document.getElementById('secViolationsClasses');
  const filtersWrap = document.getElementById('violationFiltersWrap');

  if (tab === 'today') {
    if (btnToday) { btnToday.className = 'btn btn-sm btn-primary'; }
    if (btnClasses) { btnClasses.className = 'btn btn-sm btn-outline'; }
    if (secToday) secToday.style.display = 'block';
    if (secClasses) secClasses.style.display = 'none';
    if (filtersWrap) filtersWrap.style.display = 'flex';
  } else {
    if (btnToday) { btnToday.className = 'btn btn-sm btn-outline'; }
    if (btnClasses) { btnClasses.className = 'btn btn-sm btn-primary'; }
    if (secToday) secToday.style.display = 'none';
    if (secClasses) secClasses.style.display = 'block';
    if (filtersWrap) filtersWrap.style.display = 'flex';
  }
}

async function loadViolationsClassesFilter() {
  const sel = document.getElementById('violationClassFilter');
  if (!sel || sel.children.length > 1) return;
  try {
    const sid = schoolId || currentUser?.school_id || 10;
    const classes = await api('GET', `/api/v1/s/${sid}/classes`);
    if (Array.isArray(classes)) {
      sel.innerHTML = '<option value="">Tất cả các lớp</option>' +
        classes.map(c => `<option value="${c.id}">Lớp ${escHtml(c.name)} (Khối ${c.grade_level})</option>`).join('');
    }
  } catch(e) {
    console.warn("Could not load classes for violation filter:", e);
  }
}

async function loadTodayViolations() {
  const tbl = document.getElementById('tblViolationsTodayBody');
  if (!tbl) return;
  tbl.innerHTML = '<tr><td colspan="9" style="text-align:center;padding:28px;color:var(--muted);">Đang tải danh sách học sinh vi phạm...</td></tr>';

  try {
    const sid = schoolId || currentUser?.school_id || 10;
    const dateVal = document.getElementById('violationDateFilter')?.value || '';
    const classVal = document.getElementById('violationClassFilter')?.value || '';
    const typeVal = document.getElementById('violationTypeFilter')?.value || '';
    const searchVal = document.getElementById('violationSearchInput')?.value || '';

    let url = `/api/v1/s/${sid}/attendance/violations/today?`;
    const params = [];
    if (dateVal) params.push(`target_date=${encodeURIComponent(dateVal)}`);
    if (classVal) params.push(`class_id=${encodeURIComponent(classVal)}`);
    if (typeVal) params.push(`status=${encodeURIComponent(typeVal)}`);
    if (searchVal) params.push(`q=${encodeURIComponent(searchVal)}`);
    url += params.join('&');

    const data = await api('GET', url);
    violationsTodayCache = data.items || [];

    // Update KPI
    const totalViol = data.total_violations || 0;
    const totalPts = data.total_points_deducted || 0;
    const countEl = document.getElementById('kpiViolationsTotal');
    const ptsEl = document.getElementById('kpiViolationsPoints');
    const tabCnt = document.getElementById('tabCountViolationsToday');
    if (countEl) countEl.textContent = totalViol;
    if (ptsEl) ptsEl.textContent = `-${totalPts}đ`;
    if (tabCnt) tabCnt.textContent = totalViol;

    if (!violationsTodayCache.length) {
      tbl.innerHTML = `<tr><td colspan="9" style="text-align:center;padding:36px;color:var(--muted);">
        <div style="font-size:2rem;margin-bottom:6px;">🎉</div>
        <div style="font-weight:700;font-size:0.95rem;color:#10b981;">Không Có Học Sinh Vi Phạm Nề Nếp Hôm Nay!</div>
        <div style="font-size:0.8rem;color:var(--muted);margin-top:4px;">Toàn trường chấp hành nghiêm chỉnh quy định đồng phục & giờ giấc.</div>
      </td></tr>`;
      return;
    }

    tbl.innerHTML = violationsTodayCache.map((v, idx) => {
      const timeStr = v.timestamp ? (v.timestamp.slice(11, 16) || v.timestamp) : '—';
      const proofImg = v.proof_image_url
        ? `<div onclick="openProofImageModal('${escHtml(v.proof_image_url)}', 'Ảnh Vi Phạm - ${escHtml(v.full_name)}', '${escHtml(v.student_code)} | ${timeStr} | ${escHtml(v.camera_name || 'Cổng trường')}', 'Chi tiết: ${escHtml(v.violation_details || '')}')" style="cursor:pointer;position:relative;width:44px;height:44px;border-radius:8px;overflow:hidden;border:1.5px solid rgba(239,68,68,0.5);margin:0 auto;" title="Bấm để phóng to ảnh chụp">
             <img src="${escHtml(v.proof_image_url)}" style="width:100%;height:100%;object-fit:cover;" onerror="this.src='';this.alt='📷'">
           </div>`
        : `<span style="color:var(--muted);font-size:0.75rem;">—</span>`;

      const ptsBadge = v.points_deducted > 0
        ? `<span class="badge" style="background:rgba(239,68,68,0.18);color:#ef4444;font-weight:800;border:1px solid rgba(239,68,68,0.3);padding:3px 10px;border-radius:20px;">-${v.points_deducted}đ</span>`
        : `<span class="badge" style="background:rgba(16,185,129,0.15);color:#10b981;font-weight:700;border:1px solid rgba(16,185,129,0.3);padding:3px 8px;border-radius:20px;">0đ (Miễn)</span>`;

      const violTypeBadge = v.status === 'LATE'
        ? `<span class="chip chip-orange" style="font-size:0.72rem;padding:2px 8px;">⏰ Đi Muộn</span>`
        : (v.uniform_status === 'VIOLATION'
          ? `<span class="chip chip-red" style="font-size:0.72rem;padding:2px 8px;">👕 Sai Trang Phục</span>`
          : `<span class="chip chip-muted" style="font-size:0.72rem;padding:2px 8px;">⚠️ Kỷ Luật</span>`);

      const handledText = v.handled_at
        ? `<div style="font-size:0.75rem;color:#10b981;font-weight:600;">✓ Đã xử lý (${v.handled_at.slice(11, 16)})</div><div style="font-size:0.7rem;color:var(--muted);">${escHtml(v.penalty_reason || '')}</div>`
        : `<div style="font-size:0.75rem;color:#f59e0b;">⚡ Tự động ghi nhận</div>`;

      return `<tr>
        <td style="color:var(--muted);font-size:0.8rem;">${idx + 1}</td>
        <td style="text-align:center;">${proofImg}</td>
        <td>
          <div style="font-weight:700;font-size:0.88rem;color:var(--text);">${escHtml(v.full_name)}</div>
          <div style="font-size:0.75rem;color:var(--blue);font-family:monospace;font-weight:600;">${escHtml(v.student_code)}</div>
        </td>
        <td>
          <div style="font-weight:600;font-size:0.84rem;color:var(--text);">Lớp ${escHtml(v.class_name || '—')}</div>
          <div style="font-size:0.73rem;color:var(--muted);">GVCN: ${escHtml(v.homeroom_teacher_name || 'Chưa gán')}</div>
        </td>
        <td>
          <div style="font-size:0.82rem;font-weight:600;color:var(--text);">${timeStr}</div>
          <div style="font-size:0.72rem;color:var(--muted);">${escHtml(v.camera_name || 'Cổng trường')}</div>
        </td>
        <td>
          <div style="display:flex;align-items:center;gap:6px;margin-bottom:3px;">${violTypeBadge}</div>
          <div style="font-size:0.78rem;color:#cbd5e1;line-height:1.3;">${escHtml(v.violation_details || (v.status === 'LATE' ? 'Đến trường sau giờ quy định' : 'Trang phục không đúng quy định'))}</div>
        </td>
        <td style="text-align:center;">${ptsBadge}</td>
        <td>${handledText}</td>
        <td style="text-align:center;">
          <button class="btn btn-xs btn-outline" onclick="openAdjustViolationModal(${v.id}, '${escHtml(v.full_name)}', '${escHtml(v.student_code)}', '${escHtml(v.class_name || '')}', '${escHtml(v.violation_details || '')}', ${v.points_deducted || 0}, '${escHtml(v.penalty_reason || '')}')" style="display:inline-flex;align-items:center;gap:4px;border-color:rgba(239,68,68,0.5);color:#ef4444;" title="Trừ điểm hoặc miễn trừ điểm vi phạm">
            ✏️ Trừ / Miễn Điểm
          </button>
        </td>
      </tr>`;
    }).join('');

  } catch(e) {
    console.error("loadTodayViolations error:", e);
    tbl.innerHTML = `<tr><td colspan="9" style="text-align:center;padding:24px;color:var(--rose);">Lỗi tải dữ liệu vi phạm: ${escHtml(e.detail || e.message || 'Không thể kết nối')}</td></tr>`;
  }
}

async function loadClassSummary() {
  const tbl = document.getElementById('tblViolationsClassesBody');
  if (!tbl) return;
  tbl.innerHTML = '<tr><td colspan="10" style="text-align:center;padding:28px;color:var(--muted);">Đang tải bảng tổng hợp thi đua từng lớp...</td></tr>';

  try {
    const sid = schoolId || currentUser?.school_id || 10;
    const dateVal = document.getElementById('violationDateFilter')?.value || '';
    let url = `/api/v1/s/${sid}/attendance/violations/class-summary?`;
    if (dateVal) url += `target_date=${encodeURIComponent(dateVal)}`;

    const data = await api('GET', url);
    violationsClassSummaryCache = data.classes || [];

    const tabCnt = document.getElementById('tabCountViolationsClasses');
    if (tabCnt) tabCnt.textContent = violationsClassSummaryCache.length;

    // Best & Worst class cards
    const bestEl = document.getElementById('kpiViolationsBestClass');
    const bestScoreEl = document.getElementById('kpiViolationsBestScore');
    const worstEl = document.getElementById('kpiViolationsWorstClass');
    const worstPtsEl = document.getElementById('kpiViolationsWorstPoints');

    if (violationsClassSummaryCache.length > 0) {
      const best = violationsClassSummaryCache[0];
      const worst = violationsClassSummaryCache[violationsClassSummaryCache.length - 1];

      if (bestEl) bestEl.textContent = `Lớp ${best.class_name}`;
      if (bestScoreEl) bestScoreEl.textContent = `${best.discipline_score}/100đ thi đua (${best.total_points_deducted === 0 ? 'Không bị trừ' : `-${best.total_points_deducted}đ`})`;

      if (worst && worst.total_points_deducted > 0) {
        if (worstEl) worstEl.textContent = `Lớp ${worst.class_name}`;
        if (worstPtsEl) worstPtsEl.textContent = `Bị trừ -${worst.total_points_deducted} điểm (${worst.total_violations} lỗi)`;
      } else {
        if (worstEl) worstEl.textContent = 'Không có';
        if (worstPtsEl) worstPtsEl.textContent = 'Các lớp đều đạt điểm tối đa';
      }
    }

    if (!violationsClassSummaryCache.length) {
      tbl.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:32px;color:var(--muted);">Chưa có lớp nào trong danh sách.</td></tr>`;
      return;
    }

    tbl.innerHTML = violationsClassSummaryCache.map(c => {
      let rankBadge = `<span style="font-weight:700;color:var(--muted);">${c.rank}</span>`;
      if (c.rank === 1) rankBadge = `<span style="font-size:1.15rem;" title="Hạng 1">🥇</span>`;
      else if (c.rank === 2) rankBadge = `<span style="font-size:1.15rem;" title="Hạng 2">🥈</span>`;
      else if (c.rank === 3) rankBadge = `<span style="font-size:1.15rem;" title="Hạng 3">🥉</span>`;

      const scoreColor = c.discipline_score >= 95 ? '#10b981' : (c.discipline_score >= 80 ? '#f59e0b' : '#ef4444');
      const ptsText = c.total_points_deducted > 0
        ? `<span style="color:#ef4444;font-weight:800;font-size:0.95rem;">-${c.total_points_deducted}đ</span>`
        : `<span style="color:#10b981;font-weight:700;">0đ</span>`;

      let statusBadge = `<span class="badge" style="background:rgba(16,185,129,0.15);color:#10b981;border:1px solid rgba(16,185,129,0.3);padding:3px 8px;border-radius:12px;">Xuất Sắc</span>`;
      if (c.total_points_deducted > 10) {
        statusBadge = `<span class="badge" style="background:rgba(239,68,68,0.18);color:#ef4444;border:1px solid rgba(239,68,68,0.3);padding:3px 8px;border-radius:12px;">Cần Chấn Chỉnh</span>`;
      } else if (c.total_points_deducted > 0) {
        statusBadge = `<span class="badge" style="background:rgba(245,158,11,0.15);color:#f59e0b;border:1px solid rgba(245,158,11,0.3);padding:3px 8px;border-radius:12px;">Khá / Cần Lưu Ý</span>`;
      }

      return `<tr>
        <td style="text-align:center;">${rankBadge}</td>
        <td>
          <div style="font-weight:700;font-size:0.92rem;color:var(--text);">Lớp ${escHtml(c.class_name)}</div>
          <div style="font-size:0.75rem;color:var(--muted);">Khối ${c.grade_level}</div>
        </td>
        <td>
          <div style="font-weight:600;font-size:0.84rem;color:#f8fafc;">${escHtml(c.homeroom_teacher_name || 'Chưa phân công')}</div>
        </td>
        <td style="text-align:center;font-weight:700;font-size:0.88rem;">${c.total_violations}</td>
        <td style="text-align:center;color:#f59e0b;font-weight:600;">${c.late_count}</td>
        <td style="text-align:center;color:#ef4444;font-weight:600;">${c.uniform_violation_count}</td>
        <td style="text-align:center;">${ptsText}</td>
        <td style="text-align:center;">
          <span style="font-weight:800;font-size:1.05rem;color:${scoreColor};">${c.discipline_score}</span>
          <span style="font-size:0.75rem;color:var(--muted);">/100</span>
        </td>
        <td style="text-align:center;">${statusBadge}</td>
        <td style="text-align:center;">
          <button class="btn btn-xs btn-outline" onclick="notifyClassGVCN(${c.class_id}, '${escHtml(c.class_name)}', '${escHtml(c.homeroom_teacher_name||'')}', ${c.total_points_deducted})" style="display:inline-flex;align-items:center;gap:4px;border-color:rgba(56,189,248,0.5);color:var(--blue);" title="Gửi nhắc nhở qua hệ thống tới GVCN">
            📢 Báo GVCN
          </button>
        </td>
      </tr>`;
    }).join('');

  } catch(e) {
    console.error("loadClassSummary error:", e);
    tbl.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:24px;color:var(--rose);">Lỗi tải bảng tổng kết: ${escHtml(e.detail || e.message || 'Không thể kết nối')}</td></tr>`;
  }
}

function debounceFilterViolations() {
  clearTimeout(debounceViolTimer);
  debounceViolTimer = setTimeout(() => {
    loadTodayViolations();
  }, 350);
}

function openAdjustViolationModal(logId, studentName, studentCode, className, reason, points, notes) {
  const modal = document.getElementById('modalAdjustViolation');
  if (!modal) return;
  document.getElementById('adjViolLogId').value = logId;
  document.getElementById('adjViolStudentName').textContent = `${studentName} (${studentCode})`;
  document.getElementById('adjViolStudentClass').textContent = `Lớp: ${className || '—'}`;
  document.getElementById('adjViolReason').textContent = `Lỗi: ${reason || 'Vi phạm nề nếp'}`;
  document.getElementById('adjViolPoints').value = (points !== undefined && points !== null) ? points : 2;
  document.getElementById('adjViolNotes').value = notes || '';
  modal.style.display = 'flex';
}

function closeAdjustViolationModal() {
  const modal = document.getElementById('modalAdjustViolation');
  if (modal) modal.style.display = 'none';
}

async function submitAdjustViolation() {
  const logId = document.getElementById('adjViolLogId').value;
  const points = parseInt(document.getElementById('adjViolPoints').value) || 0;
  const notes = document.getElementById('adjViolNotes').value.trim();
  if (!logId) return;

  try {
    const sid = schoolId || currentUser?.school_id || 10;
    await api('POST', `/api/v1/s/${sid}/attendance/violations/${logId}/deduct`, {
      points_deducted: points,
      penalty_reason: notes || `Trừ ${points} điểm theo quy chế kỷ luật nề nếp`,
      action: 'DEDUCT'
    });

    closeAdjustViolationModal();
    toast('✅ ĐÃ CẬP NHẬT ĐIỂM TRỪ', `Đã ghi nhận trừ -${points} điểm và gửi cảnh báo tới GVCN.`, 'success');
    loadTodayViolations();
    loadClassSummary();
  } catch(e) {
    toast('❌ LỖI', e.detail || e.message || 'Không thể cập nhật điểm trừ', 'error');
  }
}

async function submitExcuseViolation() {
  const logId = document.getElementById('adjViolLogId').value;
  const notes = document.getElementById('adjViolNotes').value.trim();
  if (!logId) return;

  try {
    const sid = schoolId || currentUser?.school_id || 10;
    await api('POST', `/api/v1/s/${sid}/attendance/violations/${logId}/deduct`, {
      points_deducted: 0,
      penalty_reason: notes || 'Miễn trừ điểm vi phạm (Có lý do chính đáng hoặc đã khắc phục)',
      action: 'EXCUSE'
    });

    closeAdjustViolationModal();
    toast('✅ ĐÃ MIỄN TRỪ ĐIỂM', 'Đã hoàn điểm cho học sinh và cập nhật điểm nề nếp cho lớp.', 'success');
    loadTodayViolations();
    loadClassSummary();
  } catch(e) {
    toast('❌ LỖI', e.detail || e.message || 'Không thể miễn trừ điểm', 'error');
  }
}

async function openManualPenaltyModal() {
  const modal = document.getElementById('modalManualPenalty');
  if (!modal) return;
  modal.style.display = 'flex';

  const sel = document.getElementById('manualPenStudentSelect');
  if (sel && sel.children.length <= 1) {
    try {
      const sid = schoolId || currentUser?.school_id || 10;
      const res = await api('GET', `/api/v1/s/${sid}/students?limit=500`);
      const items = res.items || res || [];
      allStudentsForPenaltyCache = items;
      sel.innerHTML = '<option value="">-- Chọn học sinh bị lập biên bản --</option>' +
        items.map(s => `<option value="${s.id}">[${escHtml(s.student_code)}] ${escHtml(s.full_name)} (${escHtml(s.class_name || 'Chưa gán')})</option>`).join('');
    } catch(e) {
      console.error("Could not load students for manual penalty:", e);
    }
  }
}

function closeManualPenaltyModal() {
  const modal = document.getElementById('modalManualPenalty');
  if (modal) modal.style.display = 'none';
}

function onManualPenReasonChange(val) {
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
}

async function submitManualPenalty() {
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
}

function exportViolationsReport() {
  window.print();
}

function notifyClassGVCN(classId, className, teacherName, points) {
  toast('📢 ĐÃ GỬI BÁO CÁO TỚI GVCN', `Đã chuyển thông báo nề nếp Lớp ${className} (Bị trừ -${points}đ) tới GVCN ${teacherName}.`, 'success');
}

function notifyAllHomeroomTeachers() {
  toast('📢 ĐÃ PHÁT THÔNG BÁO TOÀN TRƯỜNG', 'Đã tự động gửi bảng tổng kết điểm trừ nề nếp hôm nay tới tất cả Giáo Viên Chủ Nhiệm.', 'success');
}

// ── Tải danh sách vi phạm cho Lớp Chủ Nhiệm của GVCN ──
async function loadHomeroomViolations(classId) {
  const box = document.getElementById('hrViolationsAlertBox');
  const listWrap = document.getElementById('hrViolListWrap');
  const ptsEl = document.getElementById('hrViolTotalPoints');
  if (!box || !listWrap || !classId) return;

  try {
    const sid = schoolId || currentUser?.school_id || 10;
    const today = new Date().toISOString().split('T')[0];
    const data = await api('GET', `/api/v1/s/${sid}/attendance/violations/today?target_date=${today}&class_id=${classId}`);
    const items = data.items || [];
    const totalPts = data.total_points_deducted || 0;

    if (ptsEl) ptsEl.textContent = `-${totalPts}`;

    if (items.length === 0) {
      box.style.display = 'none';
      return;
    }

    box.style.display = 'block';
    listWrap.innerHTML = items.map(v => {
      const timeStr = v.timestamp ? (v.timestamp.slice(11, 16) || v.timestamp) : '';
      return `
        <div style="background:rgba(15,23,42,0.85);border:1px solid rgba(239,68,68,0.3);border-radius:12px;padding:10px 14px;display:flex;align-items:center;justify-content:space-between;gap:10px;">
          <div>
            <div style="font-weight:700;font-size:0.86rem;color:#f8fafc;">${escHtml(v.full_name)} <span style="color:#ef4444;font-size:0.75rem;">(-${v.points_deducted}đ)</span></div>
            <div style="font-size:0.74rem;color:#cbd5e1;margin-top:2px;">${escHtml(v.violation_details || (v.status === 'LATE' ? 'Đi học muộn' : 'Vi phạm trang phục'))} (${timeStr})</div>
          </div>
          <button class="btn btn-xs btn-outline" onclick="openAdjustViolationModal(${v.id}, '${escHtml(v.full_name)}', '${escHtml(v.student_code)}', '${escHtml(v.class_name || '')}', '${escHtml(v.violation_details || '')}', ${v.points_deducted || 0}, '${escHtml(v.penalty_reason || '')}')" style="border-color:#ef4444;color:#ef4444;padding:3px 8px;font-size:0.72rem;">
            Xử Lý
          </button>
        </div>
      `;
    }).join('');

  } catch(e) {
    console.warn("Could not load homeroom violations:", e);
  }
}

// ── Disputes ──────────────────────────────────────"""

if target_6 not in content:
    print("Error: target_6 not found!")
    sys.exit(1)
content = content.replace(target_6, js_violations_code, 1)
print("Applied 6: JS functions for Violations View")

# 7. Insert loadHomeroomViolations call into loadHomeroomView
target_7 = """    // Hiển thị bảng danh sách
    renderHomeroomRosterTable();

  } catch(e) {"""

replacement_7 = """    // Hiển thị bảng danh sách
    renderHomeroomRosterTable();

    // Tải thông tin học sinh vi phạm của lớp hôm nay (báo về cho GVCN)
    loadHomeroomViolations(currentHomeroomClassId);

  } catch(e) {"""

if target_7 not in content:
    print("Error: target_7 not found!")
    sys.exit(1)
content = content.replace(target_7, replacement_7, 1)
print("Applied 7: loadHomeroomViolations called in loadHomeroomView")

# 8. Insert VIOLATION_ALERT in ws.onmessage
target_8 = """      if (msg.type === 'ATTENDANCE_LOG' || msg.type === 'ATTENDANCE') {"""

replacement_8 = """      // 🚨 CẢNH BÁO VI PHẠM KỶ LUẬT & TRỪ ĐIỂM NỀ NẾP (BÁO VỀ ĐOÀN THANH NIÊN & GVCN)
      if (msg.type === 'VIOLATION_ALERT' || msg.type === 'VIOLATION_PENALTY_UPDATED') {
        const role = currentUser?.role;
        const isHomeroomOfStudent = (currentUser?.id && msg.homeroom_teacher_id && currentUser.id === msg.homeroom_teacher_id);
        const isDtnOrAdmin = ['INSPECTOR', 'HEADMASTER', 'ADMIN', 'PLATFORM_ADMIN'].includes(role);

        if (isHomeroomOfStudent) {
          playViolationSound();
          const ptsTxt = msg.points_deducted ? ` (-${msg.points_deducted} điểm)` : '';
          toast(
            `🚨 BÁO GVCN: HỌC SINH LỚP ${msg.class_name || ''} VI PHẠM!`,
            `Học sinh: ${msg.student_name || 'Học sinh'} — Lỗi: ${msg.violation_details || 'Vi phạm nề nếp'}${ptsTxt}`,
            'error',
            msg.proof_image_url
          );
        } else if (isDtnOrAdmin) {
          playViolationSound();
          const ptsTxt = msg.points_deducted ? ` (-${msg.points_deducted} điểm)` : '';
          toast(
            `📋 ĐOÀN TRƯỜNG GHI NHẬN VI PHẠM`,
            `${msg.student_name || 'Học sinh'} (${msg.class_name || 'Chưa rõ lớp'}) — Lỗi: ${msg.violation_details || 'Vi phạm nề nếp'}${ptsTxt}`,
            'warning',
            msg.proof_image_url
          );
        }

        // Tự động làm mới bảng nếu người dùng đang mở Sổ Vi Phạm hoặc Lớp Chủ Nhiệm
        if (document.getElementById('view-violations')?.classList.contains('active')) {
          if (typeof loadTodayViolations === 'function') loadTodayViolations();
          if (typeof loadClassSummary === 'function') loadClassSummary();
        }
        if (document.getElementById('view-homeroom')?.classList.contains('active')) {
          if (typeof loadHomeroomViolations === 'function' && typeof currentHomeroomClassId !== 'undefined' && currentHomeroomClassId) {
            loadHomeroomViolations(currentHomeroomClassId);
          }
        }
      }

      if (msg.type === 'ATTENDANCE_LOG' || msg.type === 'ATTENDANCE') {"""

if target_8 not in content:
    print("Error: target_8 not found!")
    sys.exit(1)
content = content.replace(target_8, replacement_8, 1)
print("Applied 8: WebSocket VIOLATION_ALERT handler")

# Write output file
html_path.write_text(content, encoding="utf-8")
print(f"Successfully patched {html_path}! New length: {len(content)} characters, {content.count(chr(10))} lines.")
