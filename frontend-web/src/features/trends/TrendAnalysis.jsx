/**
 * src/features/trends/TrendAnalysis.jsx — Màn hình Phân Tích Xu Hướng Nề Nếp
 *  - Cán bộ (GVCN, giám thị, BGH): danh sách học sinh vi phạm nhiều lần → chi tiết
 *  - Phụ huynh: chọn con → chi tiết
 *  - Học sinh: chi tiết của chính mình
 * Chi tiết gồm: ô số liệu, biểu đồ theo tuần / theo thứ, dấu hiệu, và nút "Phân tích bằng AI".
 */
import React, { useEffect, useState, useCallback } from 'react';
import {
  Loader2, ArrowLeft, Sparkles, AlertTriangle, AlertCircle, Info, CheckCircle2,
  TrendingUp, TrendingDown, Minus, Clock, UserX, Shirt, CalendarCheck, Copy, Check,
  ChevronRight, Users, Lightbulb, ListChecks, MessageSquareText,
} from 'lucide-react';
import { trendService } from '../../services/trendService';
import { WeeklyStackedChart, WeekdayChart } from './TrendCharts';

const STAFF_ROLES = ['TEACHER', 'INSPECTOR', 'HEADMASTER', 'VICE_PRINCIPAL', 'SCHOOL_ADMIN', 'ADMIN', 'PLATFORM_ADMIN'];

const RISK = {
  HIGH: { label: 'Cần quan tâm ngay', icon: AlertTriangle, cls: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:text-rose-300 dark:border-rose-500/30' },
  MEDIUM: { label: 'Cần theo dõi', icon: AlertCircle, cls: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30' },
  LOW: { label: 'Mức nhẹ', icon: Info, cls: 'bg-slate-100 text-slate-700 border-slate-200 dark:bg-white/[0.06] dark:text-slate-300 dark:border-white/10' },
  NONE: { label: 'Tốt', icon: CheckCircle2, cls: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30' },
};

const TREND_ICON = { INCREASING: TrendingUp, DECREASING: TrendingDown, STABLE: Minus, NONE: Minus };

const selectCls = 'rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 min-h-0';

function RiskBadge({ level }) {
  const r = RISK[level] || RISK.NONE;
  const Icon = r.icon;
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full border text-[11px] font-semibold ${r.cls}`}>
      <Icon className="w-3.5 h-3.5" />
      {r.label}
    </span>
  );
}

function TrendBadge({ trend }) {
  if (!trend) return null;
  const Icon = TREND_ICON[trend.direction] || Minus;
  return (
    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-600 dark:text-slate-300">
      <Icon className="w-3.5 h-3.5" />
      Xu hướng {trend.label}
    </span>
  );
}

function Loading({ text }) {
  return (
    <div className="py-16 text-center space-y-3">
      <Loader2 className="w-7 h-7 animate-spin text-blue-600 dark:text-sky-400 mx-auto" />
      <p className="text-sm text-slate-500 dark:text-slate-400">{text}</p>
    </div>
  );
}

function ErrorBox({ message, onRetry }) {
  return (
    <div className="bento-card p-5 text-sm text-rose-700 dark:text-rose-300 flex items-center justify-between gap-3 flex-wrap">
      <div className="flex items-start gap-2">
        <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="px-3 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold shrink-0 min-h-0"
        >
          Thử lại
        </button>
      )}
    </div>
  );
}

function DaysSelect({ value, onChange, options = [30, 60, 90] }) {
  return (
    <select value={value} onChange={(e) => onChange(Number(e.target.value))} className={selectCls} aria-label="Khoảng thời gian">
      {options.map((d) => <option key={d} value={d}>{d} ngày gần nhất</option>)}
    </select>
  );
}

// ─── Danh sách học sinh vi phạm nhiều lần (cán bộ) ───────────────────────────
function RepeatViolatorList({ schoolId, onSelect }) {
  const [days, setDays] = useState(30);
  const [minDays, setMinDays] = useState(3);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [reloadNonce, setReloadNonce] = useState(0);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError('');
    trendService.getRepeatViolators(schoolId, { days, minViolationDays: minDays })
      .then((res) => alive && setData(res))
      .catch((e) => alive && setError(e.message || 'Không tải được dữ liệu.'))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [schoolId, days, minDays, reloadNonce]);

  const students = data?.students || [];
  const counts = students.reduce((acc, s) => ({ ...acc, [s.risk_level]: (acc[s.risk_level] || 0) + 1 }), {});

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 flex-wrap">
        <DaysSelect value={days} onChange={setDays} />
        <select value={minDays} onChange={(e) => setMinDays(Number(e.target.value))} className={selectCls} aria-label="Số ngày vi phạm tối thiểu">
          {[2, 3, 5, 8].map((n) => <option key={n} value={n}>Từ {n} ngày vi phạm</option>)}
        </select>
      </div>

      {loading ? <Loading text="Đang phân tích dữ liệu điểm danh..." /> : error ? <ErrorBox message={error} onRetry={() => setReloadNonce((n) => n + 1)} /> : (
        <>
          <div className="grid grid-cols-3 gap-3">
            {['HIGH', 'MEDIUM', 'LOW'].map((lv) => (
              <div key={lv} className="bento-card p-4 space-y-1">
                <RiskBadge level={lv} />
                <p className="font-heading text-2xl font-extrabold text-slate-900 dark:text-white">{counts[lv] || 0}</p>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">học sinh</p>
              </div>
            ))}
          </div>

          {students.length === 0 ? (
            <div className="bento-card p-8 text-center space-y-2">
              <CheckCircle2 className="w-8 h-8 text-emerald-600 dark:text-emerald-400 mx-auto" />
              <p className="text-sm font-semibold text-slate-900 dark:text-white">Không có học sinh nào vi phạm từ {minDays} ngày trở lên</p>
              <p className="text-xs text-slate-500 dark:text-slate-400">trong {days} ngày gần nhất.</p>
            </div>
          ) : (
            <div className="space-y-2.5">
              {students.map((s) => (
                <button
                  key={s.student_id}
                  onClick={() => onSelect(s.student_id)}
                  className="w-full text-left bento-card bento-card-hover p-4 flex items-center gap-4 min-h-0"
                >
                  <div className="flex-1 min-w-0 space-y-1.5">
                    <div className="flex items-center gap-2 flex-wrap">
                      <p className="font-heading text-sm font-bold text-slate-900 dark:text-white">{s.full_name}</p>
                      <span className="font-mono text-[11px] text-slate-500 dark:text-slate-400">{s.student_code} · {s.class_name || '—'}</span>
                      <RiskBadge level={s.risk_level} />
                    </div>
                    <div className="flex items-center gap-4 flex-wrap text-[11px] text-slate-600 dark:text-slate-300">
                      <span><strong className="font-mono">{s.counts.violation_days}</strong> ngày vi phạm</span>
                      <span>Trễ <strong className="font-mono">{s.counts.late}</strong></span>
                      <span>Vắng <strong className="font-mono">{s.counts.absent_unexcused}</strong></span>
                      <span>Đồng phục <strong className="font-mono">{s.counts.uniform_violation}</strong></span>
                      <TrendBadge trend={s.trend} />
                    </div>
                    {s.patterns?.[0] && (
                      <p className="text-xs text-slate-500 dark:text-slate-400 truncate">{s.patterns[0].text}</p>
                    )}
                  </div>
                  <ChevronRight className="w-4 h-4 text-slate-400 shrink-0" />
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

// ─── Khung nhận xét AI ───────────────────────────────────────────────────────
function InsightPanel({ insight }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    const text = insight.parent_message_draft;
    if (!text) return;
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        const el = document.createElement('textarea');
        el.value = text;
        el.setAttribute('readonly', '');
        el.style.position = 'fixed';
        el.style.opacity = '0';
        document.body.appendChild(el);
        el.select();
        document.execCommand('copy');
        document.body.removeChild(el);
      }
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch { /* bỏ qua */ }
  };
  return (
    <div className="bento-card p-5 space-y-4 border-indigo-200 dark:border-indigo-500/30">
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <h4 className="font-heading text-sm font-bold text-slate-900 dark:text-white inline-flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
          Nhận xét & đề xuất
        </h4>
        <span className="text-[11px] text-slate-500 dark:text-slate-400">
          {insight.source === 'gemini' ? 'Do AI (Gemini) gợi ý' : 'Gợi ý theo quy tắc (chưa bật AI)'}
        </span>
      </div>

      <p className="text-sm text-slate-700 dark:text-slate-200 leading-relaxed">{insight.summary}</p>

      {insight.possible_causes?.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-xs font-bold text-slate-900 dark:text-white inline-flex items-center gap-1.5"><Lightbulb className="w-3.5 h-3.5" />Nguyên nhân có thể (cần xác minh)</p>
          <ul className="list-disc pl-5 space-y-1 text-xs text-slate-600 dark:text-slate-300">
            {insight.possible_causes.map((c, i) => <li key={i}>{c}</li>)}
          </ul>
        </div>
      )}

      {insight.recommendations?.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-xs font-bold text-slate-900 dark:text-white inline-flex items-center gap-1.5"><ListChecks className="w-3.5 h-3.5" />Nên làm</p>
          <ol className="space-y-1.5">
            {insight.recommendations.map((r, i) => (
              <li key={i} className="flex gap-2.5 text-xs text-slate-700 dark:text-slate-200">
                <span className="w-5 h-5 rounded-full bg-indigo-50 dark:bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 font-bold flex items-center justify-center shrink-0 text-[10px]">{i + 1}</span>
                <span>
                  {r.step}
                  {(r.who || r.when) && (
                    <span className="text-slate-500 dark:text-slate-400"> — {[r.who, r.when].filter(Boolean).join(', ')}</span>
                  )}
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {insight.parent_message_draft && (
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <p className="text-xs font-bold text-slate-900 dark:text-white inline-flex items-center gap-1.5"><MessageSquareText className="w-3.5 h-3.5" />Tin nhắn nháp gửi phụ huynh</p>
            <button onClick={copy} className="inline-flex items-center gap-1 text-[11px] font-semibold text-blue-700 dark:text-sky-400 hover:underline min-h-0">
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? 'Đã chép' : 'Chép'}
            </button>
          </div>
          <p className="rounded-xl bg-slate-50 dark:bg-white/[0.04] border border-slate-200 dark:border-white/10 p-3 text-xs text-slate-700 dark:text-slate-200 leading-relaxed whitespace-pre-line">
            {insight.parent_message_draft}
          </p>
        </div>
      )}

      <p className="text-[11px] text-slate-500 dark:text-slate-400 italic">
        {insight.note || 'Đây là gợi ý, cần thầy cô xác minh trước khi áp dụng.'}
      </p>
    </div>
  );
}

// ─── Chi tiết xu hướng 1 học sinh ────────────────────────────────────────────
function StatTile({ icon: Icon, label, value }) {
  return (
    <div className="bento-card p-4 space-y-1.5">
      <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 inline-flex items-center gap-1.5"><Icon className="w-3.5 h-3.5" />{label}</p>
      <p className="font-heading text-2xl font-extrabold text-slate-900 dark:text-white">{value}</p>
    </div>
  );
}

function StudentTrendDetail({ load, onBack, aiLabel = 'Phân tích bằng AI' }) {
  const [days, setDays] = useState(60);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [insight, setInsight] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState('');
  const [reloadNonce, setReloadNonce] = useState(0);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError('');
    setInsight(null);
    load({ days, ai: false })
      .then((res) => alive && setData(res))
      .catch((e) => alive && setError(e.message || 'Không tải được dữ liệu.'))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [load, days, reloadNonce]);

  const runAi = async () => {
    setAiLoading(true);
    setAiError('');
    try {
      const res = await load({ days, ai: true });
      setInsight(res.ai_insight);
    } catch (e) {
      setAiError(e.message || 'Không phân tích được, vui lòng thử lại.');
    } finally {
      setAiLoading(false);
    }
  };

  const s = data?.stats;
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3 flex-wrap">
        {onBack && (
          <button onClick={onBack} className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white min-h-0">
            <ArrowLeft className="w-4 h-4" />Danh sách
          </button>
        )}
        <div className="ml-auto"><DaysSelect value={days} onChange={setDays} options={[30, 60, 90, 180]} /></div>
      </div>

      {loading ? <Loading text="Đang phân tích xu hướng..." /> : error ? <ErrorBox message={error} onRetry={() => setReloadNonce((n) => n + 1)} /> : data && (
        <>
          <div className="bento-card p-5 flex items-center justify-between gap-4 flex-wrap">
            <div className="space-y-1">
              <h3 className="font-heading text-lg font-bold text-slate-900 dark:text-white">{data.student.full_name}</h3>
              <p className="font-mono text-[11px] text-slate-500 dark:text-slate-400">
                {data.student.student_code} · Lớp {data.student.class_name || '—'} · {fmtRange(data.period)}
              </p>
              <div className="flex items-center gap-3 flex-wrap pt-1">
                <RiskBadge level={data.risk_level} />
                <TrendBadge trend={s.trend} />
              </div>
            </div>
            <button
              onClick={runAi}
              disabled={aiLoading}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 hover:opacity-95 disabled:opacity-60 text-white text-xs font-bold shadow-lg shadow-indigo-500/25 min-h-0"
            >
              {aiLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {aiLoading ? 'Đang phân tích...' : insight ? 'Phân tích lại' : aiLabel}
            </button>
          </div>

          {aiError && <ErrorBox message={aiError} />}
          {insight && <InsightPanel insight={insight} />}

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <StatTile icon={Clock} label="Đi trễ" value={s.counts.late} />
            <StatTile icon={UserX} label="Vắng không phép" value={s.counts.absent_unexcused} />
            <StatTile icon={Shirt} label="Sai đồng phục" value={s.counts.uniform_violation} />
            <StatTile icon={CalendarCheck} label="Nghỉ có phép" value={s.counts.excused} />
          </div>

          {s.counts.violation_days === 0 ? (
            <div className="bento-card p-8 text-center space-y-2">
              <CheckCircle2 className="w-8 h-8 text-emerald-600 dark:text-emerald-400 mx-auto" />
              <p className="text-sm font-semibold text-slate-900 dark:text-white">Không có vi phạm trong khoảng thời gian này</p>
            </div>
          ) : (
            <>
              {data.patterns?.length > 0 && (
                <div className="bento-card p-5 space-y-2.5">
                  <h4 className="font-heading text-sm font-bold text-slate-900 dark:text-white">Dấu hiệu phát hiện</h4>
                  <ul className="space-y-2">
                    {data.patterns.map((p) => {
                      const lv = p.severity === 'INFO' ? 'NONE' : p.severity;
                      const Icon = (RISK[lv] || RISK.LOW).icon;
                      return (
                        <li key={p.code} className="flex items-start gap-2 text-xs text-slate-700 dark:text-slate-200">
                          <span className={`mt-0.5 inline-flex p-0.5 rounded-full border ${(RISK[lv] || RISK.LOW).cls}`}><Icon className="w-3 h-3" /></span>
                          <span>{p.text}</span>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}
              <WeeklyStackedChart weekly={s.weekly} />
              <WeekdayChart stats={s} />
              {s.late_minutes.average > 0 && (
                <p className="text-xs text-slate-500 dark:text-slate-400 px-1">
                  Trễ trung bình <strong className="font-mono">{s.late_minutes.average}</strong> phút, lâu nhất <strong className="font-mono">{s.late_minutes.max}</strong> phút.
                  Chuỗi vi phạm dài nhất: <strong className="font-mono">{s.streak.longest}</strong> ngày.
                </p>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}

function fmtRange(period) {
  if (!period) return '';
  const f = (iso) => iso.split('-').reverse().join('/');
  return `${f(period.from)} – ${f(period.to)}`;
}

// ─── Phụ huynh: chọn con ─────────────────────────────────────────────────────
function ParentView({ schoolId }) {
  const [children, setChildren] = useState(null);
  const [childId, setChildId] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    trendService.getMyChildren(schoolId)
      .then((list) => {
        setChildren(list || []);
        if (list?.length) setChildId(list[0].id);
      })
      .catch((e) => setError(e.message || 'Không tải được danh sách con.'));
  }, [schoolId]);

  const load = useCallback(
    (opts) => trendService.getStudentTrends(schoolId, childId, opts),
    [schoolId, childId],
  );

  if (error) return <ErrorBox message={error} />;
  if (!children) return <Loading text="Đang tải danh sách con..." />;
  if (!children.length) {
    return (
      <div className="bento-card p-8 text-center space-y-2">
        <Users className="w-8 h-8 text-slate-400 mx-auto" />
        <p className="text-sm font-semibold text-slate-900 dark:text-white">Chưa liên kết với học sinh nào</p>
        <p className="text-xs text-slate-500 dark:text-slate-400">Hãy dùng mã liên kết do nhà trường cung cấp.</p>
      </div>
    );
  }
  return (
    <div className="space-y-4">
      {children.length > 1 && (
        <select value={childId || ''} onChange={(e) => setChildId(Number(e.target.value))} className={selectCls} aria-label="Chọn con">
          {children.map((c) => <option key={c.id} value={c.id}>{c.full_name} — {c.class_name || ''}</option>)}
        </select>
      )}
      {childId && <StudentTrendDetail key={childId} load={load} aiLabel="Nhờ AI giải thích" />}
    </div>
  );
}

// ─── Main ────────────────────────────────────────────────────────────────────
export function TrendAnalysis({ currentUser }) {
  const schoolId = currentUser?.school_id || currentUser?.schoolId;
  const role = (currentUser?.role || '').toUpperCase();
  const [selected, setSelected] = useState(null);

  const loadSelected = useCallback(
    (opts) => trendService.getStudentTrends(schoolId, selected, opts),
    [schoolId, selected],
  );
  const loadMine = useCallback((opts) => trendService.getMyTrends(schoolId, opts), [schoolId]);

  if (!schoolId) return <ErrorBox message="Tài khoản chưa thuộc trường nào." />;

  const header = (
    <div className="space-y-1">
      <h2 className="font-heading text-lg font-bold text-slate-900 dark:text-white inline-flex items-center gap-2">
        <TrendingUp className="w-5 h-5 text-blue-700 dark:text-sky-400" />
        Phân Tích Xu Hướng Nề Nếp
      </h2>
      <p className="text-xs text-slate-500 dark:text-slate-400">
        {STAFF_ROLES.includes(role)
          ? 'Phát hiện học sinh vi phạm nhiều lần, xem xu hướng và nhận gợi ý cách hỗ trợ.'
          : role === 'PARENT'
            ? 'Theo dõi nề nếp của con và nhận gợi ý cách đồng hành cùng con.'
            : 'Xem lại nề nếp của bạn và một vài mẹo nhỏ để tiến bộ.'}
      </p>
    </div>
  );

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      {header}
      {STAFF_ROLES.includes(role) ? (
        selected
          ? <StudentTrendDetail key={selected} load={loadSelected} onBack={() => setSelected(null)} />
          : <RepeatViolatorList schoolId={schoolId} onSelect={setSelected} />
      ) : role === 'PARENT' ? (
        <ParentView schoolId={schoolId} />
      ) : (
        <StudentTrendDetail load={loadMine} aiLabel="Nhờ AI gợi ý" />
      )}
    </div>
  );
}
