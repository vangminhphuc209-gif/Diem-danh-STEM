/**
 * src/components/common/FlameStreakBadge.jsx
 * Hiệu ứng Huy Hiệu Chuỗi Lửa Chuyên Cần (Streak Flame) đa cấp độ màu sắc
 */
import React from 'react';
import { Flame, Sparkles } from 'lucide-react';

export const FLAME_TIERS = {
  PURPLE: {
    label: 'Lửa Tím Tối Thượng',
    cls: 'text-purple-700 bg-purple-50 border-purple-200 shadow-sm dark:text-purple-300 dark:bg-purple-950/50 dark:border-purple-500/50 dark:shadow-[0_0_20px_rgba(168,85,247,0.45)]',
    flameCls: 'text-purple-600 fill-purple-500 dark:text-purple-400 dark:fill-purple-400 dark:drop-shadow-[0_0_8px_rgba(168,85,247,0.8)]',
    dot: 'bg-purple-500 dark:bg-purple-400',
    min: 30,
  },
  RED: {
    label: 'Lửa Đỏ Rực',
    cls: 'text-rose-700 bg-rose-50 border-rose-200 shadow-sm dark:text-rose-300 dark:bg-rose-950/40 dark:border-rose-500/50 dark:shadow-[0_0_16px_rgba(244,63,94,0.4)]',
    flameCls: 'text-rose-600 fill-rose-500 dark:text-rose-400 dark:fill-rose-400 dark:drop-shadow-[0_0_6px_rgba(244,63,94,0.8)]',
    dot: 'bg-rose-500 dark:bg-rose-400',
    min: 14,
  },
  ORANGE: {
    label: 'Lửa Cam Nhiệt Huyết',
    cls: 'text-amber-700 bg-amber-50 border-amber-200 shadow-sm dark:text-amber-300 dark:bg-amber-950/40 dark:border-amber-500/50 dark:shadow-[0_0_14px_rgba(245,158,11,0.35)]',
    flameCls: 'text-amber-600 fill-amber-500 dark:text-amber-400 dark:fill-amber-400 dark:drop-shadow-[0_0_5px_rgba(245,158,11,0.7)]',
    dot: 'bg-amber-500 dark:bg-amber-400',
    min: 7,
  },
  GREEN: {
    label: 'Lửa Xanh Lá',
    cls: 'text-emerald-700 bg-emerald-50 border-emerald-200 shadow-sm dark:text-emerald-300 dark:bg-emerald-950/40 dark:border-emerald-500/40 dark:shadow-[0_0_12px_rgba(16,185,129,0.3)]',
    flameCls: 'text-emerald-600 fill-emerald-500 dark:text-emerald-400 dark:fill-emerald-400 dark:drop-shadow-[0_0_5px_rgba(16,185,129,0.7)]',
    dot: 'bg-emerald-500 dark:bg-emerald-400',
    min: 3,
  },
  BLUE: {
    label: 'Lửa Mầm',
    cls: 'text-sky-700 bg-sky-50 border-sky-200 shadow-sm dark:text-sky-300 dark:bg-sky-950/30 dark:border-sky-500/30 dark:shadow-[0_0_8px_rgba(14,165,233,0.2)]',
    flameCls: 'text-sky-600 fill-sky-500 dark:text-sky-400 dark:fill-sky-400',
    dot: 'bg-sky-500 dark:bg-sky-400',
    min: 1,
  },
  NONE: {
    label: 'Chưa Có Lửa',
    cls: 'text-slate-600 bg-slate-100 border-slate-200 dark:text-gray-400 dark:bg-white/5 dark:border-white/10',
    flameCls: 'text-slate-400 dark:text-gray-500',
    dot: 'bg-slate-400 dark:bg-gray-500',
    min: 0,
  }
};

export function getFlameTierFromDays(days = 0) {
  if (days >= 30) return FLAME_TIERS.PURPLE;
  if (days >= 14) return FLAME_TIERS.RED;
  if (days >= 7)  return FLAME_TIERS.ORANGE;
  if (days >= 3)  return FLAME_TIERS.GREEN;
  if (days >= 1)  return FLAME_TIERS.BLUE;
  return FLAME_TIERS.NONE;
}

export function FlameStreakBadge({ streak = 0, size = 'md', showLabel = true, className = '' }) {
  const tier = getFlameTierFromDays(streak);

  const sizeStyles = {
    sm: 'px-2 py-0.5 text-[11px] gap-1',
    md: 'px-3 py-1 text-xs gap-1.5',
    lg: 'px-4 py-1.5 text-sm gap-2 font-bold',
  };

  const iconSizes = {
    sm: 'w-3.5 h-3.5',
    md: 'w-4 h-4',
    lg: 'w-5 h-5',
  };

  return (
    <div
      className={`inline-flex items-center rounded-full border transition-all duration-300 ${tier.cls} ${sizeStyles[size] || sizeStyles.md} ${className}`}
      title={`${tier.label}: Chuỗi ${streak} ngày đúng giờ liên tiếp`}
    >
      {/* Animated Flame Icon */}
      <div className="relative flex items-center justify-center">
        <Flame
          className={`${iconSizes[size] || iconSizes.md} ${tier.flameCls} ${
            streak >= 3 ? 'animate-[bounce_2s_infinite]' : ''
          }`}
        />
        {streak >= 14 && (
          <Sparkles className="w-2.5 h-2.5 absolute -top-1 -right-1 text-amber-300 animate-spin" />
        )}
      </div>

      {/* Streak Counter */}
      <span className="font-extrabold tracking-tight">
        {streak} {showLabel ? (streak === 1 ? 'ngày' : 'ngày liên tục') : 'd'}
      </span>
    </div>
  );
}
