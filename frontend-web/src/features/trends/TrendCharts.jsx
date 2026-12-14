/**
 * src/features/trends/TrendCharts.jsx — Biểu đồ xu hướng vi phạm (SVG thuần, không thư viện)
 *  - WeeklyStackedChart: vi phạm theo tuần, cột chồng 3 loại (trễ / vắng / đồng phục)
 *  - WeekdayChart:       tổng vi phạm theo thứ trong tuần (1 chuỗi)
 * Màu theo bảng categorical 3 ô đầu (đã kiểm định CVD), chữ luôn dùng màu chữ hệ thống.
 */
import React, { useState } from 'react';
import { Table2, BarChart3 } from 'lucide-react';

export const SERIES = [
  { key: 'late', label: 'Đi trễ', fill: 'fill-[#257de0] dark:fill-[#338ced]', swatch: 'bg-[#257de0] dark:bg-[#338ced]' },
  { key: 'absent', label: 'Vắng không phép', fill: 'fill-[#f47230] dark:fill-[#e76624]', swatch: 'bg-[#f47230] dark:bg-[#e76624]' },
  { key: 'uniform', label: 'Đồng phục', fill: 'fill-[#00b894] dark:fill-[#00a888]', swatch: 'bg-[#00b894] dark:bg-[#00a888]' },
];

const WEEKDAYS = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật'];
const WEEKDAY_SHORT = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];

const fmtDay = (iso) => {
  const [, m, d] = iso.split('-');
  return `${d}/${m}`;
};

/** Hình chữ nhật bo tròn 2 góc trên (đầu dữ liệu), đáy vuông bám trục. */
function topRoundedPath(x, y, w, h, r = 4) {
  const rr = Math.min(r, w / 2, h);
  return `M${x},${y + h} V${y + rr} Q${x},${y} ${x + rr},${y} H${x + w - rr} Q${x + w},${y} ${x + w},${y + rr} V${y + h} Z`;
}

function niceMax(v) {
  if (v <= 4) return 4;
  if (v <= 6) return 6;
  if (v <= 10) return 10;
  return Math.ceil(v / 5) * 5;
}

function ChartFrame({ title, legend, table, children }) {
  const [showTable, setShowTable] = useState(false);
  return (
    <div className="bento-card p-4 sm:p-5 space-y-3">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h4 className="font-heading text-sm font-bold text-slate-900 dark:text-white">{title}</h4>
        <div className="flex items-center gap-3 flex-wrap">
          {legend}
          <button
            onClick={() => setShowTable((s) => !s)}
            className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white min-h-0"
          >
            {showTable ? <BarChart3 className="w-3.5 h-3.5" /> : <Table2 className="w-3.5 h-3.5" />}
            {showTable ? 'Xem biểu đồ' : 'Xem bảng'}
          </button>
        </div>
      </div>
      {showTable ? table : children}
    </div>
  );
}

function Legend({ series }) {
  return (
    <div className="flex items-center gap-3 flex-wrap">
      {series.map((s) => (
        <span key={s.key} className="inline-flex items-center gap-1.5 text-[11px] text-slate-600 dark:text-slate-300">
          <span className={`w-2.5 h-2.5 rounded-sm ${s.swatch}`} />
          {s.label}
        </span>
      ))}
    </div>
  );
}

function Tooltip({ left, children }) {
  return (
    <div
      className="pointer-events-none absolute top-1 z-10 -translate-x-1/2 rounded-lg border border-slate-200 dark:border-white/10 bg-white dark:bg-slate-900 px-2.5 py-1.5 text-[11px] shadow-lg text-slate-700 dark:text-slate-200 whitespace-nowrap"
      style={{ left: `${left}%` }}
    >
      {children}
    </div>
  );
}

export function WeeklyStackedChart({ weekly = [] }) {
  const [hover, setHover] = useState(null);
  const W = 640, H = 220, padL = 28, padR = 8, padT = 12, padB = 26;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const max = niceMax(Math.max(1, ...weekly.map((w) => w.late + w.absent + w.uniform)));
  const n = Math.max(weekly.length, 1);
  const slot = plotW / n;
  const barW = Math.min(36, slot * 0.6);
  const y = (v) => padT + plotH - (v / max) * plotH;
  const ticks = [0, max / 2, max];
  const labelEvery = n > 10 ? 2 : 1;

  const table = (
    <div className="overflow-x-auto">
      <table className="w-full text-xs text-slate-700 dark:text-slate-200">
        <thead>
          <tr className="text-left text-slate-500 dark:text-slate-400">
            <th className="py-1.5 pr-3 font-semibold">Tuần bắt đầu</th>
            {SERIES.map((s) => <th key={s.key} className="py-1.5 pr-3 font-semibold text-right">{s.label}</th>)}
            <th className="py-1.5 font-semibold text-right">Ngày vi phạm</th>
          </tr>
        </thead>
        <tbody>
          {weekly.map((w) => (
            <tr key={w.week_start} className="border-t border-slate-200/70 dark:border-white/[0.06]">
              <td className="py-1.5 pr-3 font-mono">{fmtDay(w.week_start)}</td>
              {SERIES.map((s) => <td key={s.key} className="py-1.5 pr-3 text-right font-mono">{w[s.key]}</td>)}
              <td className="py-1.5 text-right font-mono font-semibold">{w.total}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );

  return (
    <ChartFrame title="Vi phạm theo tuần" legend={<Legend series={SERIES} />} table={table}>
      <div className="relative" onMouseLeave={() => setHover(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto" role="img" aria-label="Biểu đồ số lần vi phạm theo tuần">
          {ticks.map((t) => (
            <g key={t}>
              <line x1={padL} x2={W - padR} y1={y(t)} y2={y(t)} className="stroke-slate-200 dark:stroke-white/[0.08]" strokeWidth="1" />
              <text x={padL - 6} y={y(t) + 3} textAnchor="end" className="fill-slate-400 dark:fill-slate-500 text-[10px]">{t}</text>
            </g>
          ))}
          {weekly.map((w, i) => {
            const cx = padL + slot * i + slot / 2;
            const x = cx - barW / 2;
            let acc = 0;
            const segs = SERIES.filter((s) => w[s.key] > 0);
            return (
              <g key={w.week_start}>
                {segs.map((s, si) => {
                  const v = w[s.key];
                  const top = y(acc + v);
                  const bottom = y(acc);
                  acc += v;
                  const isTop = si === segs.length - 1;
                  // Khe 2px giữa các đoạn: bớt 2px ở mép trên của đoạn bên dưới
                  const h = Math.max(0, bottom - top - (isTop ? 0 : 2));
                  const yy = isTop ? top : top + 2;
                  return isTop ? (
                    <path key={s.key} d={topRoundedPath(x, yy, barW, h)} className={`${s.fill} ${hover !== null && hover !== i ? 'opacity-40' : ''}`} />
                  ) : (
                    <rect key={s.key} x={x} y={yy} width={barW} height={h} className={`${s.fill} ${hover !== null && hover !== i ? 'opacity-40' : ''}`} />
                  );
                })}
                {i % labelEvery === 0 && (
                  <text x={cx} y={H - 8} textAnchor="middle" className="fill-slate-500 dark:fill-slate-400 text-[10px]">{fmtDay(w.week_start)}</text>
                )}
                <rect
                  x={padL + slot * i} y={padT} width={slot} height={plotH}
                  fill="transparent"
                  onMouseEnter={() => setHover(i)}
                  onFocus={() => setHover(i)}
                  tabIndex={0}
                  aria-label={`Tuần ${fmtDay(w.week_start)}: ${w.total} ngày vi phạm`}
                />
              </g>
            );
          })}
          <line x1={padL} x2={W - padR} y1={y(0)} y2={y(0)} className="stroke-slate-300 dark:stroke-white/20" strokeWidth="1" />
        </svg>
        {hover !== null && weekly[hover] && (
          <Tooltip left={((padL + slot * hover + slot / 2) / W) * 100}>
            <p className="font-semibold mb-0.5">Tuần từ {fmtDay(weekly[hover].week_start)}</p>
            {SERIES.map((s) => (
              <p key={s.key} className="flex items-center gap-1.5">
                <span className={`w-2 h-2 rounded-sm ${s.swatch}`} />
                {s.label}: <span className="font-mono font-semibold">{weekly[hover][s.key]}</span>
              </p>
            ))}
          </Tooltip>
        )}
      </div>
      <p className="text-[11px] text-slate-500 dark:text-slate-400">Một ngày có thể vừa trễ vừa sai đồng phục, nên tổng các loại có thể lớn hơn số ngày vi phạm.</p>
    </ChartFrame>
  );
}

export function WeekdayChart({ stats }) {
  const [hover, setHover] = useState(null);
  const by = WEEKDAYS.map((d) => ({
    day: d,
    late: stats?.late_by_weekday?.[d] || 0,
    absent: stats?.absent_by_weekday?.[d] || 0,
    uniform: stats?.uniform_by_weekday?.[d] || 0,
  })).map((r) => ({ ...r, total: r.late + r.absent + r.uniform }));
  // Ẩn Thứ Bảy / Chủ Nhật nếu không có dữ liệu
  const rows = by.filter((r, i) => i < 5 || r.total > 0);
  const W = 640, H = 180, padL = 28, padR = 8, padT = 12, padB = 24;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const max = niceMax(Math.max(1, ...rows.map((r) => r.total)));
  const slot = plotW / rows.length;
  const barW = Math.min(44, slot * 0.55);
  const y = (v) => padT + plotH - (v / max) * plotH;
  const peak = Math.max(...rows.map((r) => r.total));

  const table = (
    <table className="w-full text-xs text-slate-700 dark:text-slate-200">
      <thead>
        <tr className="text-left text-slate-500 dark:text-slate-400">
          <th className="py-1.5 pr-3 font-semibold">Thứ</th>
          {SERIES.map((s) => <th key={s.key} className="py-1.5 pr-3 font-semibold text-right">{s.label}</th>)}
          <th className="py-1.5 font-semibold text-right">Tổng</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.day} className="border-t border-slate-200/70 dark:border-white/[0.06]">
            <td className="py-1.5 pr-3">{r.day}</td>
            {SERIES.map((s) => <td key={s.key} className="py-1.5 pr-3 text-right font-mono">{r[s.key]}</td>)}
            <td className="py-1.5 text-right font-mono font-semibold">{r.total}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  return (
    <ChartFrame title="Vi phạm theo thứ trong tuần" table={table}>
      <div className="relative" onMouseLeave={() => setHover(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto" role="img" aria-label="Biểu đồ vi phạm theo thứ trong tuần">
          {[0, max / 2, max].map((t) => (
            <g key={t}>
              <line x1={padL} x2={W - padR} y1={y(t)} y2={y(t)} className="stroke-slate-200 dark:stroke-white/[0.08]" strokeWidth="1" />
              <text x={padL - 6} y={y(t) + 3} textAnchor="end" className="fill-slate-400 dark:fill-slate-500 text-[10px]">{t}</text>
            </g>
          ))}
          {rows.map((r, i) => {
            const cx = padL + slot * i + slot / 2;
            const h = y(0) - y(r.total);
            const idx = WEEKDAYS.indexOf(r.day);
            return (
              <g key={r.day}>
                {r.total > 0 && (
                  <path
                    d={topRoundedPath(cx - barW / 2, y(r.total), barW, h)}
                    className={`fill-[#257de0] dark:fill-[#338ced] ${hover !== null && hover !== i ? 'opacity-40' : ''}`}
                  />
                )}
                {r.total > 0 && r.total === peak && (
                  <text x={cx} y={y(r.total) - 5} textAnchor="middle" className="fill-slate-700 dark:fill-slate-200 text-[11px] font-semibold">{r.total}</text>
                )}
                <text x={cx} y={H - 7} textAnchor="middle" className="fill-slate-500 dark:fill-slate-400 text-[10px]">{WEEKDAY_SHORT[idx]}</text>
                <rect
                  x={padL + slot * i} y={padT} width={slot} height={plotH} fill="transparent"
                  onMouseEnter={() => setHover(i)} onFocus={() => setHover(i)} tabIndex={0}
                  aria-label={`${r.day}: ${r.total} lần vi phạm`}
                />
              </g>
            );
          })}
          <line x1={padL} x2={W - padR} y1={y(0)} y2={y(0)} className="stroke-slate-300 dark:stroke-white/20" strokeWidth="1" />
        </svg>
        {hover !== null && rows[hover] && (
          <Tooltip left={((padL + slot * hover + slot / 2) / W) * 100}>
            <p className="font-semibold mb-0.5">{rows[hover].day}</p>
            {SERIES.map((s) => (
              <p key={s.key}>{s.label}: <span className="font-mono font-semibold">{rows[hover][s.key]}</span></p>
            ))}
          </Tooltip>
        )}
      </div>
    </ChartFrame>
  );
}
