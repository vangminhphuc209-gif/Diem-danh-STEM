/**
 * StudentQRCard.jsx
 * Thẻ QR điểm danh cá nhân của Học Sinh — Mobile First, Touch-optimised
 *
 * Tiêu chuẩn:
 *  - Touch target tối thiểu 44×44 px cho mọi button
 *  - QR code 240×240 px (to rõ ràng cho máy quét camera)
 *  - Viền trắng tương phản cao cho camera scanner
 *  - Nút "Lưu ảnh QR" dùng canvas export (offline-safe)
 */
import React, { useRef, useState, useEffect, useCallback } from 'react';
import { QRCodeCanvas } from 'qrcode.react';
import {
  Download, RefreshCw, ShieldCheck, User,
  Clock, CheckCircle2, XCircle, AlertCircle, Loader2
} from 'lucide-react';
import { attendanceService, studentService } from '../../services/attendanceService';

// ── Status badge ───────────────────────────────────────────────────────────────
const STATUS_MAP = {
  ON_TIME: { label: 'Đúng giờ',  cls: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-400 dark:border-emerald-500/30', Icon: CheckCircle2 },
  LATE:    { label: 'Đi muộn',   cls: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:text-amber-400 dark:border-amber-500/30', Icon: AlertCircle },
  ABSENT:  { label: 'Vắng mặt', cls: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-red-500/15 dark:text-red-400 dark:border-red-500/30', Icon: XCircle },
};
const UNIFORM_MAP = {
  OK:        { label: 'Đúng đồng phục', cls: 'text-emerald-700 dark:text-emerald-400' },
  VIOLATION: { label: 'Vi phạm ĐP',     cls: 'text-rose-700 dark:text-red-400' },
  UNKNOWN:   { label: 'Chưa xác định',  cls: 'text-slate-500 dark:text-gray-400' },
};

function friendlyTime(iso) {
  if (!iso) return '';
  const raw = String(iso).trim();
  const normalized = /^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}/.test(raw) ? raw.replace(' ', 'T') : raw;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return String(iso);
  const now = new Date();
  const diffD = Math.floor((now - d) / 86400000);
  const hhmm = d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  if (diffD === 0) return `Hôm nay ${hhmm}`;
  if (diffD === 1) return `Hôm qua ${hhmm}`;
  return d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' }) + ` ${hhmm}`;
}

// ── QR Canvas ref ──────────────────────────────────────────────────────────────
function useQRDownload(canvasRef, studentCode) {
  const [saving, setSaving] = useState(false);
  const [saved, setSaved]   = useState(false);

  const save = useCallback(async () => {
    setSaving(true);
    try {
      const canvas = canvasRef.current?.querySelector('canvas');
      if (!canvas) return;

      const padding = 24;
      const footerH = 48;
      const src = canvas;
      const out = document.createElement('canvas');
      out.width  = src.width  + padding * 2;
      out.height = src.height + padding * 2 + footerH;
      const ctx = out.getContext('2d');

      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, out.width, out.height);
      ctx.drawImage(src, padding, padding);

      ctx.fillStyle = '#111827';
      ctx.font = 'bold 14px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(`Mã HS: ${studentCode}`, out.width / 2, src.height + padding + 22);
      ctx.font = '11px sans-serif';
      ctx.fillStyle = '#6b7280';
      ctx.fillText('EduSAMS — School Attendance Platform', out.width / 2, src.height + padding + 40);

      const link = document.createElement('a');
      link.download = `qr-${studentCode || 'student'}.png`;
      link.href = out.toDataURL('image/png');
      link.click();
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } finally {
      setSaving(false);
    }
  }, [canvasRef, studentCode]);

  return { save, saving, saved };
}

// ── Mini Timeline row ──────────────────────────────────────────────────────────
function TimelineRow({ record, isFirst }) {
  const st = STATUS_MAP[record.status] || STATUS_MAP.ABSENT;
  const uni = UNIFORM_MAP[record.uniform_status] || UNIFORM_MAP.UNKNOWN;
  const StIcon = st.Icon;

  return (
    <div className="relative flex gap-4">
      {/* Timeline line */}
      <div className="flex flex-col items-center shrink-0">
        <div className={`w-9 h-9 rounded-full border-2 ${isFirst ? 'border-blue-500 bg-blue-50 dark:bg-blue-500/20' : 'border-slate-200 dark:border-white/10 bg-slate-100 dark:bg-white/5'} flex items-center justify-center`}>
          <StIcon className={`w-4 h-4 ${isFirst ? 'text-blue-600 dark:text-blue-400' : 'text-slate-500 dark:text-gray-400'}`} />
        </div>
        {!isFirst && <div className="w-px flex-1 bg-slate-200 dark:bg-white/5 mt-1" />}
      </div>

      {/* Content */}
      <div className="flex-1 pb-4 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold border ${st.cls}`}>
            {st.label}
          </span>
          <span className={`text-[11px] font-medium ${uni.cls}`}>
            · {uni.label}
          </span>
        </div>
        <p className="text-xs text-slate-600 dark:text-gray-300 mt-1 flex items-center gap-1 flex-wrap">
          <Clock className="w-3 h-3 shrink-0 text-slate-400" />
          {friendlyTime(record.timestamp)}
          {record.check_type && (
            <span className="ml-1 px-1.5 py-0.5 rounded bg-slate-100 dark:bg-white/5 text-[10px] text-slate-600 dark:text-gray-400 font-mono">
              {record.check_type.replace('_', ' ')}
            </span>
          )}
        </p>
      </div>
    </div>
  );
}

// ── Main Component ─────────────────────────────────────────────────────────────
export function StudentQRCard({ currentUser }) {
  const sp = currentUser?.student_profile;
  const schoolId = currentUser?.school_id || currentUser?.schoolId;

  const [resolvedProfile, setResolvedProfile] = useState(sp || null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (sp) setResolvedProfile(sp);
  }, [sp]);

  const activeProfile = resolvedProfile || sp;
  const studentId = activeProfile?.id || currentUser?.student_id || null;
  const qrToken = activeProfile?.qr_token || currentUser?.qr_token;
  const studentCode =
    activeProfile?.student_code ||
    currentUser?.student_code ||
    currentUser?.memberCode ||
    currentUser?.user_code ||
    (studentId ? `#${studentId}` : '');
  const fullName = activeProfile?.full_name || currentUser?.fullName || currentUser?.full_name || currentUser?.username || '';

  const qrWrapRef = useRef(null);
  const { save, saving, saved } = useQRDownload(qrWrapRef, studentCode);

  const fetchHistory = useCallback(async () => {
    if (!schoolId) return;
    setLoading(true);
    setError('');
    try {
      let targetSid = studentId;
      if (!targetSid) {
        const profile = await studentService.getMyProfile();
        if (profile?.id) {
          setResolvedProfile(profile);
          targetSid = profile.id;
        }
      }
      if (!targetSid) {
        setHistory([]);
        return;
      }
      const rows = await attendanceService.getStudentHistory(schoolId, targetSid, 20);
      setHistory(Array.isArray(rows) ? rows : []);
    } catch (err) {
      setError(err?.message || 'Không thể tải lịch sử điểm danh.');
      setHistory([]);
    } finally {
      setLoading(false);
    }
  }, [schoolId, studentId]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  const qrValue = qrToken || `EDUSAMS:${schoolId || 0}:${studentCode || currentUser?.id || ''}`;
  const avatarUrl = currentUser?.avatar_url || currentUser?.face_photo_url || activeProfile?.face_photo_url;
  const todayRecord = history[0];

  return (
    <div className="space-y-5 pb-6 max-w-xl mx-auto">
      {/* ── Official Digital Student ID Pass ─────────────────────────── */}
      <div className="bento-card rounded-3xl overflow-hidden border-slate-300/80 dark:border-sky-500/25 shadow-xl">
        {/* Official Academic Cobalt Ribbon */}
        <div className="bg-[#1E40AF] dark:bg-[#132554] px-5 py-3.5 flex items-center justify-between text-white">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-sky-200" />
            <span className="text-xs font-bold tracking-wide">Thẻ học sinh điện tử • EduSAMS</span>
          </div>
          <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-white/15 text-sky-100 font-semibold">
            {studentCode || 'CHƯA CẤP MÃ'}
          </span>
        </div>

        {/* Student Identity & Optical QR Zone */}
        <div className="px-5 pt-5 pb-6 text-center bg-gradient-to-b from-blue-50/60 via-white to-slate-50/70 dark:from-[#0F172A] dark:via-[#0F172A] dark:to-[#0B1222]">
          {/* Avatar + Name */}
          <div className="flex items-center gap-3.5 text-left p-3.5 rounded-2xl bg-white dark:bg-slate-900/85 border border-slate-200/90 dark:border-white/10 shadow-sm mb-5">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-[#1E40AF] to-[#0284C7] flex items-center justify-center text-white text-lg font-extrabold shadow-sm overflow-hidden shrink-0">
              {avatarUrl ? (
                <img src={avatarUrl} alt={fullName} className="w-full h-full object-cover" onError={(e) => { e.currentTarget.style.display = 'none'; }} />
              ) : (
                fullName.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || 'HS'
              )}
            </div>
            <div className="min-w-0 flex-1">
              <h3 className="text-base font-extrabold text-slate-900 dark:text-white truncate">{fullName}</h3>
              <div className="flex items-center gap-1.5 mt-1 flex-wrap">
                <span className="px-2 py-0.5 rounded-md bg-blue-50 dark:bg-sky-500/15 border border-blue-200 dark:border-sky-500/30 text-[#1E40AF] dark:text-sky-300 text-[11px] font-bold">
                  Học sinh
                </span>
                {activeProfile?.class_name && (
                  <span className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-white/10 border border-slate-200 dark:border-white/15 text-slate-700 dark:text-slate-200 text-[11px] font-semibold">
                    Lớp {activeProfile.class_name}
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* Optical Viewfinder around High-Contrast White QR Zone */}
          <div className="optical-corners inline-block p-3 rounded-3xl bg-slate-100/80 dark:bg-white/[0.04] border border-slate-200/80 dark:border-white/10">
            <div
              ref={qrWrapRef}
              className="p-4 bg-white rounded-2xl shadow-md border border-slate-200/80 mx-auto"
              style={{ touchAction: 'none' }}
            >
              <QRCodeCanvas
                value={qrValue}
                size={220}
                level="H"
                includeMargin={false}
                bgColor="#ffffff"
                fgColor="#0f172a"
              />
            </div>
          </div>

          <p className="mt-3.5 text-xs text-slate-600 dark:text-slate-300 font-medium">
            Đưa mã QR này trước camera tại cổng trường hoặc quầy Giám thị để điểm danh
          </p>
        </div>

        {/* Today status strip */}
        {todayRecord && (
          <div className={`px-5 py-3 flex items-center gap-3 border-t border-b border-slate-200/80 dark:border-white/[0.06] ${
            todayRecord.status === 'ON_TIME' ? 'bg-emerald-50/80 dark:bg-emerald-500/10' :
            todayRecord.status === 'LATE'    ? 'bg-amber-50/80 dark:bg-amber-500/10' : 'bg-rose-50/80 dark:bg-red-500/10'
          }`}>
            {(() => { const S = STATUS_MAP[todayRecord.status] || STATUS_MAP.ABSENT; const I = S.Icon; return <I className={`w-5 h-5 shrink-0 ${S.cls.split(' ').find(c => c.startsWith('text-'))}`} />; })()}
            <div className="flex-1 min-w-0">
              <p className="text-xs font-bold text-slate-900 dark:text-white">
                Trạng thái hôm nay: {(STATUS_MAP[todayRecord.status] || STATUS_MAP.ABSENT).label}
              </p>
              <p className="text-xs text-slate-600 dark:text-slate-300 flex items-center gap-1 mt-0.5">
                <Clock className="w-3 h-3 text-slate-400" />
                {friendlyTime(todayRecord.timestamp)}
              </p>
            </div>
            <ShieldCheck className="w-4 h-4 text-slate-400 dark:text-gray-500 shrink-0" />
          </div>
        )}

        {/* Actions */}
        <div className="p-4 flex gap-3 bg-white dark:bg-[#0F172A]">
          <button
            type="button"
            onClick={save}
            disabled={saving}
            className="flex-1 min-h-[48px] flex items-center justify-center gap-2 rounded-2xl bg-[#1E40AF] hover:bg-blue-900 dark:bg-sky-500 dark:hover:bg-sky-400 dark:text-slate-950 disabled:opacity-60 text-white text-sm font-bold shadow-md shadow-blue-900/15 transition-all duration-150 active:scale-[0.99] cursor-pointer"
          >
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : saved ? <CheckCircle2 className="w-4 h-4" /> : <Download className="w-4 h-4" />}
            {saving ? 'Đang lưu...' : saved ? 'Đã lưu thẻ QR!' : 'Lưu thẻ QR về máy'}
          </button>

          <button
            type="button"
            onClick={fetchHistory}
            disabled={loading}
            className="min-w-[48px] min-h-[48px] flex items-center justify-center rounded-2xl bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-slate-600 dark:text-gray-300 hover:text-slate-900 dark:hover:text-white transition-all duration-150 active:scale-95 cursor-pointer"
            title="Làm mới lịch sử"
            aria-label="Làm mới lịch sử"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* ── Attendance History ─────────────────────────────────── */}
      <div className="bento-card rounded-3xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200/80 dark:border-white/[0.06] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <h4 className="text-sm font-bold text-slate-900 dark:text-white">Lịch Sử Điểm Danh</h4>
          </div>
          <span className="text-xs text-slate-500 dark:text-gray-300 font-medium">{history.length} lần gần nhất</span>
        </div>

        <div className="px-5 py-4">
          {error && (
            <div className="mb-3 p-3 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center justify-between gap-2">
              <span className="flex items-center gap-1.5">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </span>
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
            <div className="space-y-3">
              {[1, 2, 3].map(i => (
                <div key={i} className="flex gap-4 animate-pulse">
                  <div className="w-9 h-9 rounded-full bg-slate-200 dark:bg-white/5 shrink-0" />
                  <div className="flex-1 space-y-2 pt-1">
                    <div className="h-3 w-24 bg-slate-200 dark:bg-white/5 rounded-full" />
                    <div className="h-2.5 w-32 bg-slate-100 dark:bg-white/5 rounded-full" />
                  </div>
                </div>
              ))}
            </div>
          ) : history.length === 0 ? (
            <div className="py-8 text-center space-y-2">
              <User className="w-8 h-8 text-slate-400 dark:text-gray-600 mx-auto" />
              <p className="text-xs text-slate-600 dark:text-gray-300">
                {!studentId ? 'Hồ sơ học sinh chưa được liên kết với lớp học.' : 'Chưa có dữ liệu điểm danh'}
              </p>
            </div>
          ) : (
            <div className="space-y-0">
              {history.map((r, i) => (
                <TimelineRow key={r.id || i} record={r} isFirst={i === 0} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
