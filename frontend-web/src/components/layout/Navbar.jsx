import React, { useState, useRef, useEffect } from 'react';
import { NotificationBell } from '../notifications/NotificationBell';
import { Button } from '../common/Button';
import { useTheme } from '../../hooks/useTheme';
import { GraduationCap, LogOut, LayoutDashboard, KeyRound, School, ChevronDown, Search, Sun, Moon } from 'lucide-react';

// Role config: màu sắc & label Việt chuẩn WCAG 2.1 AA
const ROLE_CONFIG = {
  STUDENT:        { label: 'Học Sinh',    color: 'from-emerald-500 to-teal-500',  bg: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:border-emerald-500/30 dark:text-emerald-400' },
  PARENT:         { label: 'Phụ Huynh',   color: 'from-sky-500 to-blue-600',      bg: 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-500/15 dark:border-sky-500/30 dark:text-sky-400' },
  TEACHER:        { label: 'Giáo Viên',   color: 'from-violet-500 to-purple-600', bg: 'bg-violet-50 text-violet-700 border-violet-200 dark:bg-violet-500/15 dark:border-violet-500/30 dark:text-violet-400' },
  INSPECTOR:      { label: 'Giám Thị',    color: 'from-orange-500 to-amber-500',  bg: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:border-amber-500/30 dark:text-amber-400' },
  HEADMASTER:     { label: 'Hiệu Trưởng', color: 'from-rose-500 to-red-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  SCHOOL_ADMIN:   { label: 'Quản Lý',     color: 'from-rose-500 to-red-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  ADMIN:          { label: 'Super Admin', color: 'from-red-600 to-pink-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-red-500/15 dark:border-red-500/30 dark:text-red-400' },
  PLATFORM_ADMIN: { label: 'Super Admin', color: 'from-red-600 to-pink-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-red-500/15 dark:border-red-500/30 dark:text-red-400' },
};

function getInitials(name = '') {
  return name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?';
}

export function Navbar({ user, onOpenLogin, onOpenRegister, onOpenSearchSchool, onOpenChangePassword, onLogout }) {
  const { isDark, toggleTheme } = useTheme();
  const hasSchool = !!(user?.schoolId || user?.school_id);
  const isAdmin   = ['ADMIN', 'PLATFORM_ADMIN'].includes(user?.role);
  const roleConf  = ROLE_CONFIG[user?.role] || ROLE_CONFIG.STUDENT;
  const displayName = user?.fullName || user?.full_name || user?.username || '';
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    const handler = (e) => { if (!menuRef.current?.contains(e.target)) setMenuOpen(false); };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  return (
    <nav className="fixed top-0 left-0 right-0 z-40 h-16 px-4 sm:px-6 flex items-center justify-between">
      {/* Frosted glass background */}
      <div className="absolute inset-0 bg-white/80 dark:bg-[#0B0F19]/80 backdrop-blur-xl border-b border-slate-200/80 dark:border-white/[0.08] pointer-events-none transition-colors duration-200" />

      {/* Brand Logo */}
      <div className="relative flex items-center gap-3 shrink-0">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-600 via-blue-700 to-indigo-700 dark:from-sky-400 dark:to-blue-600 flex items-center justify-center shadow-lg shadow-blue-600/25 dark:shadow-sky-500/25">
          <GraduationCap className="w-5 h-5 text-white" />
        </div>
        <div className="hidden sm:block">
          <div className="flex items-center gap-1.5">
            <h1 className="font-heading text-[16px] font-extrabold text-slate-900 dark:text-white tracking-tight leading-none">
              EduSAMS
            </h1>
            <span className="px-1.5 py-0.5 rounded-md text-[9px] font-bold uppercase tracking-wider bg-blue-100 text-blue-700 dark:bg-sky-500/15 dark:text-sky-400">
              STEM AI
            </span>
          </div>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 font-medium tracking-wide">
            Điểm Danh Thông Minh
          </p>
        </div>
      </div>

      {/* Right Actions */}
      <div className="relative flex items-center gap-2 sm:gap-3">
        {/* Theme Toggle Button */}
        <button
          onClick={toggleTheme}
          title={isDark ? 'Chuyển sang Giao diện Sáng' : 'Chuyển sang Giao diện Tối'}
          aria-label={isDark ? 'Chuyển sang Giao diện Sáng' : 'Chuyển sang Giao diện Tối'}
          className="w-10 h-10 rounded-xl flex items-center justify-center text-slate-600 dark:text-slate-300 hover:text-slate-950 dark:hover:text-white bg-slate-100/80 dark:bg-white/[0.05] hover:bg-slate-200/80 dark:hover:bg-white/[0.1] border border-slate-200/80 dark:border-white/[0.08] transition-all duration-150"
        >
          {isDark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-blue-700" />}
        </button>

        {user ? (
          <>
            {isAdmin ? (
              <a
                href="/app/index.html?school_id=1&view=view-platform-admin"
                className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-rose-600 to-purple-600 hover:opacity-95 text-white text-xs font-bold shadow-md shadow-rose-500/20 transition-all duration-150"
              >
                <LayoutDashboard className="w-3.5 h-3.5" />
                <span>Toàn Sàn</span>
              </a>
            ) : hasSchool ? (
              <a
                href={`/app/index.html?school_id=${user.schoolId || user.school_id}`}
                className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:opacity-95 text-white text-xs font-bold shadow-md shadow-blue-600/20 transition-all duration-150"
              >
                <LayoutDashboard className="w-3.5 h-3.5" />
                <span>Dashboard</span>
              </a>
            ) : (
              <button
                onClick={onOpenSearchSchool}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-amber-500 to-orange-600 hover:opacity-95 text-white text-xs font-bold shadow-md shadow-amber-500/25 transition-all duration-150"
              >
                <School className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Chọn Trường</span>
              </button>
            )}

            <NotificationBell userRole={user.role} notifications={[]} />

            {/* User Profile Dropdown */}
            <div className="relative" ref={menuRef}>
              <button
                onClick={() => setMenuOpen((o) => !o)}
                className="flex items-center gap-2 pl-1.5 pr-2.5 py-1 rounded-2xl hover:bg-slate-100 dark:hover:bg-white/[0.06] border border-transparent hover:border-slate-200/80 dark:hover:border-white/[0.08] transition-all duration-150"
              >
                <div className={`w-8 h-8 rounded-full bg-gradient-to-br ${roleConf.color} flex items-center justify-center text-white text-xs font-extrabold shadow-md shrink-0 overflow-hidden`}>
                  {user.avatar_url || user.face_photo_url ? (
                    <img src={user.avatar_url || user.face_photo_url} alt="Avatar" className="w-full h-full object-cover" onError={(e) => { e.currentTarget.style.display = 'none'; }} />
                  ) : (
                    getInitials(displayName)
                  )}
                </div>
                <div className="hidden sm:flex flex-col items-start leading-none">
                  <span className="text-[13px] font-semibold text-slate-900 dark:text-white truncate max-w-[120px]">{displayName}</span>
                  <span className={`mt-1 px-1.5 py-0.5 rounded text-[9px] font-bold uppercase border ${roleConf.bg}`}>
                    {roleConf.label}
                  </span>
                </div>
                <ChevronDown className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${menuOpen ? 'rotate-180' : ''}`} />
              </button>

              {menuOpen && (
                <div className="absolute right-0 mt-2 w-60 bg-white/95 dark:bg-[#111827]/95 backdrop-blur-xl border border-slate-200 dark:border-white/10 rounded-2xl shadow-2xl shadow-slate-900/15 dark:shadow-black/50 overflow-hidden z-50 animate-fadeIn">
                  <div className="p-4 border-b border-slate-200/80 dark:border-white/[0.08]">
                    <div className="flex items-center gap-3">
                      <div className={`w-10 h-10 rounded-full bg-gradient-to-br ${roleConf.color} flex items-center justify-center text-white text-sm font-extrabold shrink-0 overflow-hidden`}>
                        {user.avatar_url || user.face_photo_url ? (
                          <img src={user.avatar_url || user.face_photo_url} alt="Avatar" className="w-full h-full object-cover" onError={(e) => { e.currentTarget.style.display = 'none'; }} />
                        ) : (
                          getInitials(displayName)
                        )}
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-bold text-slate-900 dark:text-white truncate">{displayName}</p>
                        <span className={`mt-1 px-2 py-0.5 rounded-full text-[9px] font-bold uppercase border inline-block ${roleConf.bg}`}>
                          {roleConf.label}
                        </span>
                      </div>
                    </div>
                    {user.memberCode && (
                      <p className="mt-2.5 text-xs font-mono text-slate-500 dark:text-slate-300 font-semibold">
                        #{user.memberCode}
                      </p>
                    )}
                  </div>

                  <div className="p-1.5 space-y-0.5">
                    {(hasSchool || isAdmin) && (
                      <a
                        href={isAdmin ? "/app/index.html?school_id=1&view=view-platform-admin" : `/app/index.html?school_id=${user.schoolId || user.school_id}`}
                        className="sm:hidden w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-blue-600 dark:text-sky-400 font-semibold hover:bg-blue-50 dark:hover:bg-sky-500/10 transition"
                      >
                        <LayoutDashboard className="w-4 h-4" />
                        Vào Bảng Quản Trị
                      </a>
                    )}
                    {!hasSchool && !isAdmin && (
                      <button
                        onClick={() => { onOpenSearchSchool(); setMenuOpen(false); }}
                        className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-amber-600 dark:text-amber-400 font-semibold hover:bg-amber-50 dark:hover:bg-amber-500/10 transition"
                      >
                        <School className="w-4 h-4" />
                        Tham Gia Trường Học
                      </button>
                    )}
                    <button
                      onClick={() => { onOpenChangePassword(); setMenuOpen(false); }}
                      className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-slate-700 dark:text-slate-300 font-medium hover:bg-slate-100 dark:hover:bg-white/[0.06] transition"
                    >
                      <KeyRound className="w-4 h-4" />
                      Đổi Mật Khẩu
                    </button>
                    <div className="h-px bg-slate-200/80 dark:bg-white/[0.06] mx-2 my-1" />
                    <button
                      onClick={() => { onLogout(); setMenuOpen(false); }}
                      className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-rose-600 dark:text-rose-400 font-semibold hover:bg-rose-50 dark:hover:bg-rose-500/10 transition"
                    >
                      <LogOut className="w-4 h-4" />
                      Đăng Xuất
                    </button>
                  </div>
                </div>
              )}
            </div>
          </>
        ) : (
          <>
            <button
              onClick={onOpenSearchSchool}
              className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-slate-600 dark:text-slate-300 hover:text-slate-950 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/[0.06] text-xs font-medium transition"
            >
              <Search className="w-3.5 h-3.5 text-blue-600 dark:text-sky-400" />
              <span>Khám Phá Trường</span>
            </button>
            <Button variant="outline" size="sm" onClick={onOpenLogin}>
              Đăng Nhập
            </Button>
            <Button variant="cta" size="sm" onClick={onOpenRegister}>
              Đăng Ký
            </Button>
          </>
        )}
      </div>
    </nav>
  );
}
