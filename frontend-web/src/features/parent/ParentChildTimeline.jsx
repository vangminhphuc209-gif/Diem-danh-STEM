/**
 * ParentChildTimeline.jsx
 * Giao diện Timeline điểm danh của Con dành cho Phụ Huynh — Mobile First
 *
 * Tiêu chuẩn:
 *  - Touch target tối thiểu 44×44px
 *  - Sticky FAB "Nộp đơn xin nghỉ" ở đáy màn hình
 *  - Timeline trực quan: icon trạng thái, giờ vào, đồng phục
 *  - Modal nộp đơn xin nghỉ inline (không redirect)
 */
import React, { useState, useEffect, useCallback } from 'react';
import {
  Clock, CheckCircle2, XCircle, AlertCircle, User,
  Shield, Calendar, X, Loader2, CheckCheck,
  Shirt, Camera, FileText, Check, HelpCircle, RefreshCw
} from 'lucide-react';
import { attendanceService, leaveService, studentService } from '../../services/attendanceService';

function getLocalToday() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

// ─── Status maps ──────────────────────────────────────────────────────────────
const STATUS = {
  ON_TIME:  { label: 'Đúng giờ',   Icon: CheckCircle2, ring: 'border-emerald-300 bg-emerald-50 dark:border-emerald-500/50 dark:bg-emerald-500/10', text: 'text-emerald-600 dark:text-emerald-400', badge: 'bg-emerald-50 border-emerald-200 text-emerald-700 dark:bg-emerald-500/15 dark:border-emerald-500/30 dark:text-emerald-400' },
  LATE:     { label: 'Đi muộn',    Icon: AlertCircle,  ring: 'border-amber-300 bg-amber-50 dark:border-amber-500/50 dark:bg-amber-500/10', text: 'text-amber-600 dark:text-amber-400', badge: 'bg-amber-50 border-amber-200 text-amber-700 dark:bg-amber-500/15 dark:border-amber-500/30 dark:text-amber-400' },
  ABSENT:   { label: 'Vắng mặt',   Icon: XCircle,      ring: 'border-rose-300 bg-rose-50 dark:border-red-500/50 dark:bg-red-500/10', text: 'text-rose-600 dark:text-red-400', badge: 'bg-rose-50 border-rose-200 text-rose-700 dark:bg-red-500/15 dark:border-red-500/30 dark:text-red-400' },
  EXCUSED:  { label: 'Có phép',    Icon: CheckCheck,   ring: 'border-blue-300 bg-blue-50 dark:border-blue-500/50 dark:bg-blue-500/10', text: 'text-blue-600 dark:text-blue-400', badge: 'bg-blue-50 border-blue-200 text-blue-700 dark:bg-blue-500/15 dark:border-blue-500/30 dark:text-blue-400' },
};
const UNIFORM = {
  OK:        { label: 'Đúng đồng phục', Icon: Check,      cls: 'text-emerald-700 dark:text-emerald-400' },
  VIOLATION: { label: 'Vi phạm ĐP',     Icon: X,          cls: 'text-rose-700 dark:text-rose-400' },
  UNKNOWN:   { label: 'Chưa xác định',  Icon: HelpCircle, cls: 'text-slate-500 dark:text-gray-400' },
};
const CHECK_TYPE = {
  FACE_AI: { label: 'AI Camera', Icon: Camera },
  QR_SCAN: { label: 'Quét QR',   Icon: Shield },
  MANUAL:  { label: 'Thủ công',  Icon: User },
};

function parseSafeDate(iso) {
  if (!iso) return null;
  const raw = String(iso).trim();
  const normalized = /^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}/.test(raw) ? raw.replace(' ', 'T') : raw;
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? null : d;
}

function friendlyDate(iso) {
  if (!iso) return '';
  const d = parseSafeDate(iso);
  if (!d) return String(iso);
  const now = new Date();
  const diffD = Math.floor((now - d) / 86400000);
  const hhmm = d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  const ddmm = d.toLocaleDateString('vi-VN', { weekday: 'short', day: '2-digit', month: '2-digit' });
  if (diffD === 0) return { primary: `Hôm nay — ${hhmm}`, secondary: null };
  if (diffD === 1) return { primary: `Hôm qua — ${hhmm}`, secondary: null };
  return { primary: hhmm, secondary: ddmm };
}

// ─── Leave Request Modal ───────────────────────────────────────────────────────
function LeaveModal({ isOpen, onClose, onSubmit, childrenList, activeChildId, loading, externalError }) {
  const [form, setForm] = useState({ student_id: '', start_date: getLocalToday(), end_date: getLocalToday(), reason: '' });
  const [localError, setLocalError] = useState('');

  // Reset form & errors whenever modal opens
  useEffect(() => {
    if (isOpen) {
      const today = getLocalToday();
      const defaultId = activeChildId || childrenList?.[0]?.id || '';
      setForm({
        student_id: defaultId ? String(defaultId) : '',
        start_date: today,
        end_date: today,
        reason: '',
      });
      setLocalError('');
    }
  }, [isOpen, activeChildId, childrenList]);

  if (!isOpen) return null;

  const handleConfirm = () => {
    setLocalError('');
    if (!form.student_id) {
      setLocalError('Không tìm thấy học sinh để nộp đơn.');
      return;
    }
    if (!form.start_date || !form.end_date) {
      setLocalError('Vui lòng chọn đầy đủ ngày bắt đầu và ngày kết thúc.');
      return;
    }
    if (form.end_date < form.start_date) {
      setLocalError('Ngày kết thúc phải lớn hơn hoặc bằng ngày bắt đầu.');
      return;
    }
    if (!form.reason.trim()) {
      setLocalError('Vui lòng nhập lý do xin nghỉ.');
      return;
    }
    onSubmit(form);
  };

  const displayError = localError || externalError;

  return (
    <div className="fixed inset-0 z-50 flex flex-col justify-end sm:justify-center sm:items-center px-0 sm:px-4">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-slate-950/60 dark:bg-black/65 backdrop-blur-sm cursor-pointer" onClick={onClose} />

      {/* Sheet */}
      <div className="relative w-full sm:max-w-md bg-white dark:bg-[#111827] border border-slate-200 dark:border-white/10 rounded-t-3xl sm:rounded-3xl shadow-2xl overflow-hidden">
        {/* Drag handle */}
        <div className="flex justify-center pt-3 pb-1 sm:hidden">
          <div className="w-10 h-1 rounded-full bg-slate-300 dark:bg-white/20" />
        </div>

        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200/80 dark:border-white/[0.07]">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">Nộp Đơn Xin Nghỉ</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng"
            className="w-9 h-9 flex items-center justify-center rounded-xl text-slate-500 dark:text-gray-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/5 transition cursor-pointer min-h-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Form */}
        <div className="px-5 py-4 space-y-4 max-h-[70vh] overflow-y-auto">
          {displayError && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-600 dark:text-rose-400" />
              <span>{displayError}</span>
            </div>
          )}

          {/* Chọn con */}
          {childrenList?.length > 1 && (
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-gray-300 mb-1.5 block">Học sinh</label>
              <select
                value={form.student_id}
                onChange={e => setForm(f => ({ ...f, student_id: e.target.value }))}
                className="w-full min-h-[48px] bg-slate-100/80 dark:bg-white/5 border border-slate-200 dark:border-white/10 rounded-2xl px-4 text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-600 dark:focus:border-blue-500/60 cursor-pointer"
              >
                {childrenList.map(c => (
                  <option key={c.id} value={String(c.id)} className="bg-white dark:bg-[#111827] text-slate-900 dark:text-white">
                    {c.full_name || c.fullName} — {c.student_code}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Ngày bắt đầu / kết thúc */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-gray-300 mb-1.5 block">Từ ngày</label>
              <input
                type="date"
                value={form.start_date}
                onChange={e => {
                  setLocalError('');
                  setForm(f => ({ ...f, start_date: e.target.value }));
                }}
                className="w-full min-h-[48px] bg-slate-100/80 dark:bg-white/5 border border-slate-200 dark:border-white/10 rounded-2xl px-3 text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-600 dark:focus:border-blue-500/60 cursor-pointer"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-gray-300 mb-1.5 block">Đến ngày</label>
              <input
                type="date"
                min={form.start_date || undefined}
                value={form.end_date}
                onChange={e => {
                  setLocalError('');
                  setForm(f => ({ ...f, end_date: e.target.value }));
                }}
                className="w-full min-h-[48px] bg-slate-100/80 dark:bg-white/5 border border-slate-200 dark:border-white/10 rounded-2xl px-3 text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-600 dark:focus:border-blue-500/60 cursor-pointer"
              />
            </div>
          </div>

          {/* Lý do */}
          <div>
            <label className="text-xs font-semibold text-slate-700 dark:text-gray-300 mb-1.5 block">Lý do xin nghỉ</label>
            <textarea
              rows={3}
              value={form.reason}
              onChange={e => {
                setLocalError('');
                setForm(f => ({ ...f, reason: e.target.value }));
              }}
              placeholder="Ghi rõ lý do (ốm đau, việc gia đình...)"
              className="w-full bg-slate-100/80 dark:bg-white/5 border border-slate-200 dark:border-white/10 rounded-2xl p-3.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-gray-500 focus:outline-none focus:border-blue-600 dark:focus:border-blue-500/60 resize-none"
            />
          </div>

          {/* Submit button */}
          <div className="pt-1">
            <button
              type="button"
              disabled={loading || !form.reason.trim()}
              onClick={handleConfirm}
              className="w-full min-h-[50px] flex items-center justify-center gap-2 rounded-2xl bg-blue-600 hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed text-white font-bold text-sm shadow-lg shadow-blue-600/30 transition-all cursor-pointer"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <FileText className="w-4 h-4" />
              )}
              {loading ? 'Đang gửi đơn...' : 'Gửi Đơn Xin Nghỉ'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Timeline record row ──────────────────────────────────────────────────────
function TimelineRecord({ record, isFirst, isLast }) {
  const st    = STATUS[record.status]       || STATUS.ABSENT;
  const uni   = UNIFORM[record.uniform_status] || UNIFORM.UNKNOWN;
  const chk   = CHECK_TYPE[record.check_type] || CHECK_TYPE.MANUAL;
  const ChkIcon = chk.Icon;
  const StIcon  = st.Icon;
  const time    = friendlyDate(record.timestamp);

  return (
    <div className="relative flex gap-4 group">
      {/* Left: timeline track */}
      <div className="flex flex-col items-center shrink-0" style={{ width: 44 }}>
        <div className={`w-10 h-10 rounded-full border-2 ${st.ring} flex items-center justify-center shrink-0 z-10 transition-transform group-hover:scale-105`}>
          <StIcon className={`w-4 h-4 ${st.text}`} />
        </div>
        {!isLast && <div className="w-px flex-1 bg-slate-200 dark:bg-white/[0.06] mt-1.5" style={{ minHeight: 24 }} />}
      </div>

      {/* Right: content */}
      <div className="flex-1 pb-5 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className={`px-2.5 py-1 rounded-xl text-xs font-bold border ${st.badge}`}>
            {st.label}
          </span>
          {isFirst && (
            <span className="px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-500/15 border border-blue-200 dark:border-blue-500/30 text-blue-700 dark:text-blue-400 text-[10px] font-bold">
              MỚI NHẤT
            </span>
          )}
        </div>

        <div className="mt-1.5 flex items-center gap-1.5 text-xs text-slate-600 dark:text-gray-300">
          <Clock className="w-3.5 h-3.5 shrink-0 text-slate-400" />
          <span className="font-medium">{typeof time === 'object' ? time.primary : time}</span>
          {typeof time === 'object' && time.secondary && (
            <span className="text-slate-500 dark:text-gray-400">· {time.secondary}</span>
          )}
        </div>

        <div className="mt-2 flex items-center gap-3 flex-wrap text-[11px]">
          <div className="flex items-center gap-1.5">
            <Shirt className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className={`inline-flex items-center gap-1 font-medium ${uni.cls}`}>
              {uni.Icon && <uni.Icon className="w-3 h-3 shrink-0" />}
              <span>{uni.label}</span>
            </span>
          </div>
          <div className="flex items-center gap-1">
            <ChkIcon className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className="text-slate-600 dark:text-gray-300 font-medium">{chk.label}</span>
          </div>
          {record.confidence_score > 0 && (
            <div className="flex items-center gap-1">
              <span className="text-slate-500 dark:text-gray-400">AI</span>
              <span className="text-slate-800 dark:text-gray-300 font-semibold">{Math.round(record.confidence_score * 100)}%</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Main Component ───────────────────────────────────────────────────────────
export function ParentChildTimeline({ currentUser }) {
  const schoolId = currentUser?.school_id || currentUser?.schoolId;

  const [children, setChildren]       = useState([]);
  const [activeChild, setActiveChild] = useState(null);
  const [history, setHistory]         = useState([]);
  const [loading, setLoading]         = useState(false);
  const [historyErr, setHistoryErr]   = useState('');
  const [showModal, setShowModal]     = useState(false);
  const [submitting, setSubmitting]   = useState(false);
  const [submitOk, setSubmitOk]       = useState(false);
  const [submitErr, setSubmitErr]     = useState('');

  // Fetch danh sách con
  useEffect(() => {
    if (!schoolId) return;
    studentService.getMyChildren(schoolId)
      .then(data => {
        const list = Array.isArray(data) ? data : (Array.isArray(data?.data) ? data.data : []);
        if (list.length > 0) {
          setChildren(list);
          setActiveChild(list[0]);
        } else if (currentUser?.linked_student_id) {
          const stub = { id: currentUser.linked_student_id, full_name: 'Con của bạn', student_code: '—' };
          setChildren([stub]);
          setActiveChild(stub);
        }
      })
      .catch(() => {
        if (currentUser?.linked_student_id) {
          const stub = { id: currentUser.linked_student_id, full_name: 'Con của bạn', student_code: '—' };
          setChildren([stub]);
          setActiveChild(stub);
        }
      });
  }, [schoolId, currentUser]);

  const fetchHistory = useCallback(async () => {
    if (!schoolId || !activeChild?.id) return;
    setLoading(true);
    setHistoryErr('');
    try {
      const rows = await attendanceService.getStudentHistory(schoolId, activeChild.id, 20);
      setHistory(Array.isArray(rows) ? rows : []);
    } catch (err) {
      setHistoryErr(err?.message || 'Không tải được lịch sử điểm danh.');
      setHistory([]);
    } finally {
      setLoading(false);
    }
  }, [schoolId, activeChild]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  const handleSubmitLeave = async (form) => {
    setSubmitting(true);
    setSubmitErr('');
    try {
      await leaveService.create(schoolId, form);
      setSubmitOk(true);
      setShowModal(false);
      setTimeout(() => setSubmitOk(false), 3000);
    } catch (err) {
      setSubmitErr(err?.message || 'Không thể gửi đơn. Vui lòng thử lại.');
    } finally {
      setSubmitting(false);
    }
  };

  const todayRecord = history[0];
  const todayRecordDate = parseSafeDate(todayRecord?.timestamp);
  const hasTodayRecord = !!(todayRecordDate && todayRecordDate.toDateString() === new Date().toDateString());

  return (
    <div className={`${activeChild ? 'pb-32' : 'pb-8'} space-y-4`}>

      {/* ── Today summary card ─────────────────────────────────── */}
      {activeChild && (
        <div className={`bento-card rounded-3xl p-5 space-y-3 border ${
          hasTodayRecord
            ? todayRecord.status === 'ON_TIME' ? 'bg-emerald-50/70 dark:bg-emerald-500/5 border-emerald-200 dark:border-emerald-500/20'
            : todayRecord.status === 'LATE'    ? 'bg-amber-50/70 dark:bg-amber-500/5 border-amber-200 dark:border-amber-500/20'
            : 'bg-rose-50/70 dark:bg-red-500/5 border-rose-200 dark:border-red-500/20'
            : ''
        }`}>
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-full bg-gradient-to-br from-sky-500 to-blue-600 flex items-center justify-center text-white text-sm font-extrabold shrink-0">
                {(activeChild.full_name || 'C').split(' ').pop()[0]?.toUpperCase() || 'C'}
              </div>
              <div>
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">{activeChild.full_name || 'Con của bạn'}</h3>
                <p className="text-[11px] text-slate-500 dark:text-gray-400 font-mono">{activeChild.student_code}</p>
              </div>
            </div>
            {children.length > 1 && (
              <select
                value={activeChild.id}
                onChange={e => setActiveChild(children.find(c => c.id === Number(e.target.value)))}
                className="min-h-[44px] bg-white dark:bg-white/10 border border-slate-200 dark:border-white/10 rounded-xl px-3 text-xs text-slate-800 dark:text-white focus:outline-none"
              >
                {children.map(c => (
                  <option key={c.id} value={c.id} className="bg-white dark:bg-[#111827] text-slate-900 dark:text-white">{c.full_name}</option>
                ))}
              </select>
            )}
          </div>

          {hasTodayRecord ? (() => {
            const st = STATUS[todayRecord.status] || STATUS.ABSENT;
            const StIcon = st.Icon;
            const uni = UNIFORM[todayRecord.uniform_status] || UNIFORM.UNKNOWN;
            return (
              <div className="space-y-2">
                <div className="flex items-center gap-2 flex-wrap">
                  <StIcon className={`w-5 h-5 ${st.text}`} />
                  <span className="text-sm font-bold text-slate-900 dark:text-white">Hôm nay: {st.label}</span>
                  <span className={`text-[11px] font-medium inline-flex items-center gap-1 ${uni.cls}`}>
                    {uni.Icon && <uni.Icon className="w-3 h-3 shrink-0" />}
                    <span>{uni.label}</span>
                  </span>
                </div>
                <p className="text-xs text-slate-600 dark:text-gray-400 flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5 text-slate-400 dark:text-gray-500" />
                  Vào trường lúc&nbsp;
                  <span className="font-bold text-slate-900 dark:text-white">
                    {todayRecordDate ? todayRecordDate.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) : ''}
                  </span>
                </p>
              </div>
            );
          })() : (
            <p className="text-xs text-slate-600 dark:text-gray-400 flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-slate-400" />
              Chưa có dữ liệu điểm danh hôm nay
            </p>
          )}
        </div>
      )}

      {/* Success toast */}
      {submitOk && (
        <div className="flex items-center gap-3 px-4 py-3 rounded-2xl bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-200 dark:border-emerald-500/20 text-emerald-700 dark:text-emerald-400 text-sm font-semibold">
          <CheckCircle2 className="w-5 h-5 shrink-0" />
          Đã gửi đơn xin nghỉ thành công! Giáo viên sẽ xem xét sớm.
        </div>
      )}
      {submitErr && !showModal && (
        <div className="flex items-center gap-3 px-4 py-3 rounded-2xl bg-rose-50 dark:bg-red-500/10 border border-rose-200 dark:border-red-500/20 text-rose-700 dark:text-red-400 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {submitErr}
        </div>
      )}

      {/* ── Timeline ────────────────────────────────────────────── */}
      <div className="bento-card rounded-3xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200/80 dark:border-white/[0.06] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <h4 className="text-sm font-bold text-slate-900 dark:text-white">Nhật Ký Điểm Danh</h4>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-slate-500 dark:text-gray-400 font-medium">{history.length} lần</span>
            {activeChild && (
              <button
                type="button"
                onClick={fetchHistory}
                disabled={loading}
                aria-label="Làm mới"
                className="p-1.5 rounded-lg text-slate-500 dark:text-gray-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/10 transition min-h-0"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              </button>
            )}
          </div>
        </div>

        <div className="px-5 pt-5 pb-4">
          {historyErr && (
            <div className="mb-3 p-3 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center justify-between gap-2">
              <span>{historyErr}</span>
              <button
                type="button"
                onClick={fetchHistory}
                className="px-2.5 py-1 rounded-lg bg-rose-600 hover:bg-rose-700 text-white font-semibold shrink-0 min-h-0"
              >
                Thử lại
              </button>
            </div>
          )}

          {loading ? (
            <div className="space-y-4 animate-pulse">
              {[1, 2, 3].map(i => (
                <div key={i} className="flex gap-4">
                  <div className="w-10 h-10 rounded-full bg-slate-200 dark:bg-white/5 shrink-0" />
                  <div className="flex-1 space-y-2 pt-1">
                    <div className="h-3 w-20 bg-slate-200 dark:bg-white/5 rounded-full" />
                    <div className="h-2.5 w-32 bg-slate-100 dark:bg-white/5 rounded-full" />
                    <div className="h-2.5 w-48 bg-slate-100 dark:bg-white/5 rounded-full" />
                  </div>
                </div>
              ))}
            </div>
          ) : !activeChild ? (
            <div className="py-10 text-center space-y-2">
              <User className="w-8 h-8 text-slate-400 dark:text-gray-600 mx-auto" />
              <p className="text-xs font-medium text-slate-700 dark:text-gray-300">Chưa liên kết thông tin học sinh</p>
              <p className="text-[11px] text-slate-500 dark:text-gray-400">Liên hệ nhà trường để được hỗ trợ liên kết tài khoản phụ huynh</p>
            </div>
          ) : history.length === 0 ? (
            <div className="py-10 text-center space-y-2">
              <Calendar className="w-8 h-8 text-slate-400 dark:text-gray-600 mx-auto" />
              <p className="text-xs text-slate-600 dark:text-gray-300">Chưa có dữ liệu điểm danh</p>
            </div>
          ) : (
            history.map((r, i) => (
              <TimelineRecord
                key={r.id || i}
                record={r}
                isFirst={i === 0}
                isLast={i === history.length - 1}
              />
            ))
          )}
        </div>
      </div>

      {/* ── Floating Action Button — chỉ hiển thị khi đã có activeChild & tránh đè AssistantWidget ── */}
      {activeChild && (
        <div className="fixed bottom-0 left-0 right-0 z-30 pl-4 pr-20 sm:pr-44 pb-safe pb-5 pointer-events-none">
          <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-[#F4F7FB] dark:from-[#080D1A] to-transparent pointer-events-none" />
          <div className="relative pointer-events-auto max-w-xl mx-auto">
            <button
              type="button"
              onClick={() => {
                setSubmitErr('');
                setShowModal(true);
              }}
              className="w-full min-h-[52px] flex items-center justify-center gap-2.5 rounded-2xl bg-[#1E40AF] hover:bg-blue-900 dark:bg-sky-500 dark:hover:bg-sky-400 dark:text-slate-950 text-white font-bold text-sm shadow-xl shadow-blue-900/25 dark:shadow-sky-500/25 transition-all duration-150 active:scale-[0.98] cursor-pointer"
            >
              <FileText className="w-5 h-5" />
              Nộp đơn xin nghỉ phép cho con
            </button>
          </div>
        </div>
      )}

      {/* Leave Modal */}
      <LeaveModal
        isOpen={showModal}
        onClose={() => { setShowModal(false); setSubmitErr(''); }}
        onSubmit={handleSubmitLeave}
        childrenList={children}
        activeChildId={activeChild?.id}
        loading={submitting}
        externalError={submitErr}
      />
    </div>
  );
}
