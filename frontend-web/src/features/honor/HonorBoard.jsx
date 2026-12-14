/**
 * src/features/honor/HonorBoard.jsx
 * Bảng Vinh Danh Học Đường & Hệ Thống Chuỗi Lửa Chuyên Cần (Streak Flames)
 */
import React, { useState, useEffect, useCallback } from 'react';
import {
  Award, Flame, Crown, Sparkles,
  ShieldCheck, Star, Loader2, AlertCircle, RefreshCw, Trophy, Medal
} from 'lucide-react';
import { honorService } from '../../services/honorService';
import { FlameStreakBadge, getFlameTierFromDays } from '../../components/common/FlameStreakBadge';

function getInitials(name = '') {
  return name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?';
}

export function HonorBoard({ currentUser }) {
  const schoolId = currentUser?.school_id || currentUser?.schoolId;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [honorData, setHonorData] = useState(null);
  const [activeTab, setActiveTab] = useState('streaks'); // 'streaks' | 'points' | 'classes'

  const fetchHonorData = useCallback(async () => {
    if (!schoolId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await honorService.getHonorBoard(schoolId);
      if (res?.status === 'success' && res.data) {
        setHonorData(res.data);
      } else {
        setError(res?.message || 'Không tải được dữ liệu Bảng Vinh Danh.');
      }
    } catch (err) {
      console.error('Failed to load honor board:', err);
      setError(err?.message || 'Không thể kết nối máy chủ để tải Bảng Vinh Danh.');
    } finally {
      setLoading(false);
    }
  }, [schoolId]);

  useEffect(() => {
    fetchHonorData();
  }, [fetchHonorData]);

  if (loading) {
    return (
      <div className="py-20 text-center space-y-3">
        <Loader2 className="w-8 h-8 animate-spin text-amber-500 dark:text-amber-400 mx-auto" />
        <p className="text-sm text-slate-600 dark:text-gray-400">Đang đồng bộ dữ liệu Bảng Vinh Danh &amp; Chuỗi Lửa...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bento-card p-6 text-center space-y-3 max-w-4xl mx-auto">
        <AlertCircle className="w-8 h-8 text-rose-500 mx-auto" />
        <p className="text-sm font-semibold text-slate-900 dark:text-white">{error}</p>
        <button
          type="button"
          onClick={fetchHonorData}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold min-h-0"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Thử lại
        </button>
      </div>
    );
  }

  const myStreak = honorData?.my_streak;
  const streakLeaders = honorData?.streak_leaders || [];
  const pointsLeaders = honorData?.points_leaders || [];
  const classRankings = honorData?.class_rankings || [];

  const top1 = streakLeaders[0];
  const top2 = streakLeaders[1];
  const top3 = streakLeaders[2];

  const curDays = myStreak?.current_streak || 0;
  const flameTier = getFlameTierFromDays(curDays);
  let nextTarget = 3;
  let targetName = 'Lửa Xanh Lá (3 ngày)';
  if (curDays >= 30) {
    nextTarget = 30;
    targetName = 'Đã đạt Cấp Tối Thượng';
  } else if (curDays >= 14) {
    nextTarget = 30;
    targetName = 'Lửa Tím Tối Thượng (30 ngày)';
  } else if (curDays >= 7) {
    nextTarget = 14;
    targetName = 'Lửa Đỏ Rực (14 ngày)';
  } else if (curDays >= 3) {
    nextTarget = 7;
    targetName = 'Lửa Cam Nhiệt Huyết (7 ngày)';
  }
  const progressPercent = Math.min(100, Math.round((curDays / nextTarget) * 100));

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* ── 1. MY STREAK SHOWCASE BANNER (Dành cho Học Sinh) ── */}
      {myStreak && (
        <div className="relative overflow-hidden rounded-3xl bg-white dark:bg-[#0F172A] border border-amber-300/80 dark:border-amber-500/25 p-5 sm:p-7 shadow-lg">
          <div className="absolute top-0 left-0 right-0 h-1.5 bg-gradient-to-r from-[#EA580C] via-amber-500 to-emerald-500" />
          <div className="relative flex flex-col md:flex-row items-center justify-between gap-6">
            <div className="flex items-center gap-4 sm:gap-5 w-full md:w-auto">
              {/* Flame Emblem */}
              <div className="relative flex items-center justify-center shrink-0">
                <div className="w-16 h-16 sm:w-18 sm:h-18 rounded-2xl bg-amber-50 dark:bg-amber-500/15 border border-amber-200 dark:border-amber-500/30 flex items-center justify-center">
                  <Flame className="w-9 h-9 sm:w-10 sm:h-10 text-[#EA580C] dark:text-amber-400 fill-amber-500/80" />
                </div>
              </div>

              {/* Text info */}
              <div className="space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-xs text-slate-600 dark:text-slate-400 font-semibold">Chuỗi chuyên cần cá nhân</span>
                  <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold border ${flameTier.cls}`}>
                    {myStreak.flame?.tier_name || 'Khởi động'}
                  </span>
                </div>
                <h3 className="text-xl sm:text-2xl font-extrabold text-slate-900 dark:text-white">
                  {curDays} ngày đúng giờ liên tiếp
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-300">
                  {myStreak.full_name} • Lớp {myStreak.class_name} • Điểm nề nếp:{' '}
                  <strong className="font-mono text-emerald-700 dark:text-emerald-400">{myStreak.current_points} điểm</strong>
                </p>
              </div>
            </div>

            {/* Progress to Next Flame Tier */}
            <div className="w-full md:w-72 bg-slate-50 dark:bg-slate-900/80 border border-slate-200/90 dark:border-white/[0.08] rounded-2xl p-4 space-y-2 shrink-0">
              <div className="flex items-center justify-between text-xs gap-2">
                <span className="text-slate-500 dark:text-slate-400 text-[11px]">Cột mốc kế tiếp</span>
                <span className="font-bold text-[#EA580C] dark:text-amber-300 text-[11px]">{targetName}</span>
              </div>
              <div className="w-full h-2 bg-slate-200 dark:bg-white/10 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-[#EA580C] to-amber-500 rounded-full transition-all duration-500"
                  style={{ width: `${progressPercent}%` }}
                />
              </div>
              <p className="text-[11px] text-slate-600 dark:text-slate-400 text-right">
                {curDays >= 30
                  ? 'Bạn đã đạt mốc chuỗi chuyên cần cao nhất'
                  : `Còn ${nextTarget - curDays} ngày học hợp lệ để thăng hạng`}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ── 2. PODIUM TOP 3 SHOWCASE ── */}
      {streakLeaders.length >= 3 && (
        <div className="pt-2 pb-1">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 mb-5">
            <div>
              <span className="px-2.5 py-1 rounded-md text-[11px] font-bold bg-amber-50 dark:bg-amber-500/15 border border-amber-200 dark:border-amber-500/30 text-amber-800 dark:text-amber-300 inline-flex items-center gap-1.5">
                <Trophy className="w-3.5 h-3.5" />
                <span>Bảng vàng chuyên cần toàn trường</span>
              </span>
              <h2 className="text-lg sm:text-xl font-extrabold text-slate-900 dark:text-white mt-1.5">
                Dẫn đầu chuỗi ngày đến trường đúng giờ
              </h2>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2.5 sm:gap-4 items-end">
            {/* Top 2: Bạc */}
            {top2 && (
              <div className="bento-card p-3 sm:p-5 text-center space-y-2.5 h-48 sm:h-56 flex flex-col justify-between border-t-4 border-t-slate-400">
                <span className="inline-flex items-center justify-center gap-1 mx-auto px-2 py-0.5 rounded-md bg-slate-100 dark:bg-white/10 text-[10px] font-bold text-slate-700 dark:text-slate-200">
                  <Medal className="w-3 h-3 text-slate-500 dark:text-slate-300" />
                  Hạng 2
                </span>
                <div className="space-y-1.5">
                  <div className="w-11 h-11 sm:w-13 sm:h-13 rounded-2xl bg-gradient-to-br from-slate-500 to-slate-700 flex items-center justify-center mx-auto text-white font-extrabold text-xs sm:text-sm shadow-sm">
                    {getInitials(top2.full_name)}
                  </div>
                  <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate">{top2.full_name}</h4>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">Lớp {top2.class_name}</p>
                </div>
                <div className="pt-1 flex justify-center">
                  <FlameStreakBadge streak={top2.streak} size="sm" />
                </div>
              </div>
            )}

            {/* Top 1: Vàng (Cao nhất) */}
            {top1 && (
              <div className="relative bg-white dark:bg-[#131D33] border-2 border-amber-400 dark:border-amber-500/50 rounded-2xl p-3 sm:p-5 text-center space-y-2.5 h-56 sm:h-64 flex flex-col justify-between shadow-xl shadow-amber-500/10">
                <span className="inline-flex items-center justify-center gap-1 mx-auto px-2.5 py-0.5 rounded-md bg-amber-100 dark:bg-amber-500/20 text-[11px] font-extrabold text-amber-800 dark:text-amber-300">
                  <Crown className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
                  Quán quân
                </span>
                <div className="space-y-1.5">
                  <div className="w-13 h-13 sm:w-16 sm:h-16 rounded-2xl bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center mx-auto text-white font-extrabold text-sm sm:text-base shadow-md shadow-amber-500/30">
                    {getInitials(top1.full_name)}
                  </div>
                  <h4 className="text-xs sm:text-base font-extrabold text-slate-900 dark:text-white truncate">{top1.full_name}</h4>
                  <p className="text-[11px] sm:text-xs text-slate-600 dark:text-slate-300">Lớp {top1.class_name}</p>
                </div>
                <div className="pt-1 flex justify-center">
                  <FlameStreakBadge streak={top1.streak} size="md" />
                </div>
              </div>
            )}

            {/* Top 3: Đồng */}
            {top3 && (
              <div className="bento-card p-3 sm:p-5 text-center space-y-2.5 h-44 sm:h-52 flex flex-col justify-between border-t-4 border-t-amber-700">
                <span className="inline-flex items-center justify-center gap-1 mx-auto px-2 py-0.5 rounded-md bg-amber-50 dark:bg-amber-900/30 text-[10px] font-bold text-amber-800 dark:text-amber-400">
                  <Medal className="w-3 h-3 text-amber-700 dark:text-amber-500" />
                  Hạng 3
                </span>
                <div className="space-y-1.5">
                  <div className="w-11 h-11 sm:w-12 sm:h-12 rounded-2xl bg-gradient-to-br from-amber-700 to-orange-800 flex items-center justify-center mx-auto text-white font-extrabold text-xs sm:text-sm shadow-sm">
                    {getInitials(top3.full_name)}
                  </div>
                  <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate">{top3.full_name}</h4>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">Lớp {top3.class_name}</p>
                </div>
                <div className="pt-1 flex justify-center">
                  <FlameStreakBadge streak={top3.streak} size="sm" />
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── 3. TABS LEADERBOARDS ── */}
      <div className="space-y-4 pt-2">
        <div className="flex border-b border-slate-200 dark:border-white/[0.08] gap-2 sm:gap-4 overflow-x-auto pb-1 scrollbar-none">
          <button
            type="button"
            onClick={() => setActiveTab('streaks')}
            className={`flex items-center gap-2 px-4 py-2 text-xs sm:text-sm font-semibold border-b-2 transition-all cursor-pointer whitespace-nowrap min-h-0 ${
              activeTab === 'streaks'
                ? 'border-amber-600 dark:border-amber-500 text-amber-700 dark:text-amber-400'
                : 'border-transparent text-slate-500 dark:text-gray-400 hover:text-slate-900 dark:hover:text-gray-200'
            }`}
          >
            <Flame className="w-4 h-4" />
            <span>Chuỗi Lửa Chuyên Cần</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('points')}
            className={`flex items-center gap-2 px-4 py-2 text-xs sm:text-sm font-semibold border-b-2 transition-all cursor-pointer whitespace-nowrap min-h-0 ${
              activeTab === 'points'
                ? 'border-emerald-600 dark:border-emerald-500 text-emerald-700 dark:text-emerald-400'
                : 'border-transparent text-slate-500 dark:text-gray-400 hover:text-slate-900 dark:hover:text-gray-200'
            }`}
          >
            <Star className="w-4 h-4" />
            <span>Gương Mẫu 100 Điểm</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('classes')}
            className={`flex items-center gap-2 px-4 py-2 text-xs sm:text-sm font-semibold border-b-2 transition-all cursor-pointer whitespace-nowrap min-h-0 ${
              activeTab === 'classes'
                ? 'border-blue-600 dark:border-blue-500 text-blue-700 dark:text-blue-400'
                : 'border-transparent text-slate-500 dark:text-gray-400 hover:text-slate-900 dark:hover:text-gray-200'
            }`}
          >
            <Award className="w-4 h-4" />
            <span>Thi Đua Tập Thể Lớp</span>
          </button>
        </div>

        {/* Tab 1: Streaks Leaderboard */}
        {activeTab === 'streaks' && (
          <div className="space-y-4">
            <div className="bg-gradient-to-r from-amber-50 via-rose-50 to-indigo-50 dark:from-amber-500/10 dark:via-rose-500/10 dark:to-indigo-500/10 border border-amber-200 dark:border-amber-500/20 rounded-2xl p-4 sm:p-5 space-y-3">
              <div className="flex items-start gap-3">
                <div className="p-2 rounded-xl bg-amber-100 dark:bg-amber-500/20 text-amber-700 dark:text-amber-400 shrink-0 mt-0.5">
                  <ShieldCheck className="w-5 h-5" />
                </div>
                <div className="space-y-1 text-xs">
                  <h4 className="text-slate-900 dark:text-white font-bold text-sm flex items-center gap-1.5">
                    <span>Quy Tắc Chuỗi Lửa: Yêu Cầu 1 Ngày Học Trọn Vẹn Hợp Lệ</span>
                    <Sparkles className="w-3.5 h-3.5 text-amber-500 dark:text-amber-400" />
                  </h4>
                  <p className="text-slate-700 dark:text-gray-300 leading-relaxed">
                    Ngọn lửa chỉ được thắp thêm khi bạn hoàn thành <strong>nguyên cả 1 ngày trọn vẹn hợp lệ</strong>: Đến trường đúng giờ (ON_TIME), tác phong đồng phục chuẩn chỉ (OK) và tham dự đầy đủ mọi tiết học.
                  </p>
                  <p className="text-rose-700 dark:text-rose-300 font-medium flex items-start gap-1.5">
                    <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span>Nếu trong ngày có vi phạm (đi muộn, sai đồng phục, vắng không phép), chuỗi ngày sẽ đặt lại từ đầu.</span>
                  </p>
                </div>
              </div>
            </div>

            <div className="bento-card rounded-2xl overflow-hidden divide-y divide-slate-200/70 dark:divide-white/[0.05]">
              {streakLeaders.map((s, idx) => (
                <div
                  key={s.student_id || idx}
                  className="p-3.5 sm:p-4 flex items-center justify-between gap-3 hover:bg-slate-50 dark:hover:bg-white/[0.02] transition"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className={`w-6 text-center font-extrabold text-sm ${
                      idx === 0 ? 'text-amber-500 dark:text-amber-400' : idx === 1 ? 'text-slate-500 dark:text-slate-300' : idx === 2 ? 'text-amber-700 dark:text-amber-600' : 'text-slate-400 dark:text-gray-500'
                    }`}>
                      #{idx + 1}
                    </span>
                    <div className="w-9 h-9 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white font-bold text-xs shrink-0">
                      {getInitials(s.full_name)}
                    </div>
                    <div className="min-w-0">
                      <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate">{s.full_name}</h4>
                      <p className="text-[11px] text-slate-500 dark:text-gray-400">
                        Mã: <span className="font-mono text-slate-700 dark:text-gray-300">{s.student_code}</span> · Lớp {s.class_name}
                      </p>
                    </div>
                  </div>

                  <div className="shrink-0 flex items-center gap-2">
                    <FlameStreakBadge streak={s.streak} size="sm" />
                  </div>
                </div>
              ))}

              {streakLeaders.length === 0 && (
                <p className="text-center text-xs text-slate-500 dark:text-gray-400 py-8">Chưa có dữ liệu chuỗi ngày.</p>
              )}
            </div>
          </div>
        )}

        {/* Tab 2: Points Leaderboard */}
        {activeTab === 'points' && (
          <div className="bento-card rounded-2xl overflow-hidden divide-y divide-slate-200/70 dark:divide-white/[0.05]">
            {pointsLeaders.map((s, idx) => (
              <div
                key={s.student_id || idx}
                className="p-3.5 sm:p-4 flex items-center justify-between gap-3 hover:bg-slate-50 dark:hover:bg-white/[0.02] transition"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span className="w-6 text-center font-extrabold text-sm text-slate-500 dark:text-gray-400">
                    #{idx + 1}
                  </span>
                  <div className="w-9 h-9 rounded-full bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center text-white font-bold text-xs shrink-0">
                    {getInitials(s.full_name)}
                  </div>
                  <div className="min-w-0">
                    <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate">{s.full_name}</h4>
                    <p className="text-[11px] text-slate-500 dark:text-gray-400">
                      Mã: <span className="font-mono text-slate-700 dark:text-gray-300">{s.student_code}</span> · Lớp {s.class_name}
                    </p>
                  </div>
                </div>

                <span className="inline-flex items-center gap-1 px-3 py-1 rounded-lg text-xs font-extrabold bg-emerald-50 dark:bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-500/30">
                  <Star className="w-3.5 h-3.5 fill-emerald-500/30" />
                  <span>{s.current_points} điểm</span>
                </span>
              </div>
            ))}
            {pointsLeaders.length === 0 && (
              <p className="text-center text-xs text-slate-500 dark:text-gray-400 py-8">Chưa có dữ liệu điểm nề nếp.</p>
            )}
          </div>
        )}

        {/* Tab 3: Class Rankings */}
        {activeTab === 'classes' && (
          <div className="bento-card rounded-2xl overflow-hidden divide-y divide-slate-200/70 dark:divide-white/[0.05]">
            {classRankings.map((c) => (
              <div
                key={c.class_id}
                className="p-3.5 sm:p-4 flex items-center justify-between gap-3 hover:bg-slate-50 dark:hover:bg-white/[0.02] transition"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  <span className={`w-8 h-8 rounded-xl flex items-center justify-center font-mono font-extrabold text-xs shrink-0 border ${
                    c.rank === 1
                      ? 'bg-amber-50 text-amber-700 border-amber-300 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30'
                      : c.rank === 2
                      ? 'bg-slate-100 text-slate-700 border-slate-300 dark:bg-white/10 dark:text-slate-200 dark:border-white/20'
                      : c.rank === 3
                      ? 'bg-orange-50 text-orange-800 border-orange-200 dark:bg-orange-500/15 dark:text-orange-300 dark:border-orange-500/30'
                      : 'bg-slate-50 text-slate-500 border-slate-200 dark:bg-white/[0.04] dark:text-slate-400 dark:border-white/10'
                  }`}>
                    #{c.rank}
                  </span>
                  <div>
                    <h4 className="text-sm sm:text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      <span>Lớp {c.class_name}</span>
                      <span className="text-[10px] font-normal px-2 py-0.5 rounded-full bg-slate-100 dark:bg-white/5 text-slate-600 dark:text-gray-400">
                        Khối {c.grade_level}
                      </span>
                    </h4>
                    <p className="text-xs text-slate-500 dark:text-gray-400 mt-0.5">
                      GVCN: <strong className="text-slate-800 dark:text-gray-200">{c.teacher_name}</strong> · Sĩ số: {c.student_count} HS
                    </p>
                  </div>
                </div>

                <div className="text-right shrink-0">
                  <div className="text-base sm:text-lg font-black text-amber-600 dark:text-amber-400">
                    {c.score} <span className="text-xs text-slate-500 dark:text-gray-400 font-normal">điểm</span>
                  </div>
                  <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-medium">Thi đua tuần</span>
                </div>
              </div>
            ))}

            {classRankings.length === 0 && (
              <p className="text-center text-xs text-slate-500 dark:text-gray-400 py-8">Chưa có dữ liệu thi đua lớp.</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
