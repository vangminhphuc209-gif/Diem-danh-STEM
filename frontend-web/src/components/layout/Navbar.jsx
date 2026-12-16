import React, { useState, useRef, useEffect } from 'react';
import { NotificationBell } from '../notifications/NotificationBell';
import { Button } from '../common/Button';
import { useTheme } from '../../hooks/useTheme';
import { GraduationCap, LogOut, LayoutDashboard, KeyRound, User, School, ChevronDown, Search, Sun, Moon } from 'lucide-react';

// Role config: màu sắc & label Việt chuẩn WCAG 2.1 AA
const ROLE_CONFIG = {
  STUDENT:        { label: 'Học Sinh',    color: 'from-emerald-500 to-teal-500',  bg: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:border-emerald-500/30 dark:text-emerald-400' },
  PARENT:         { label: 'Phụ Huynh',   color: 'from-sky-500 to-blue-600',      bg: 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-500/15 dark:border-sky-500/30 dark:text-sky-400' },
  TEACHER:        { label: 'Giáo Viên',   color: 'from-violet-500 to-purple-600', bg: 'bg-violet-50 text-violet-700 border-violet-200 dark:bg-violet-500/15 dark:border-violet-500/30 dark:text-violet-400' },
  INSPECTOR:      { label: 'Giám Thị',    color: 'from-orange-500 to-amber-500',  bg: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:border-amber-500/30 dark:text-amber-400' },
  HEADMASTER:     { label: 'Hiệu Trưởng', color: 'from-rose-500 to-red-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  VICE_PRINCIPAL:     { label: 'Phó Hiệu Trưởng', color: 'from-rose-500 to-red-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  SCHOOL_ADMIN:   { label: 'Quản Lý',     color: 'from-rose-500 to-red-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  ADMIN:          { label: 'Super Admin', color: 'from-red-600 to-pink-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-red-500/15 dark:border-red-500/30 dark:text-red-400' },
  PLATFORM_ADMIN: { label: 'Super Admin', color: 'from-red-600 to-pink-600',      bg: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-red-500/15 dark:border-red-500/30 dark:text-red-400' },
};

function getInitials(name = '') {
  return name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?';
}

export function Navbar({ user, onOpenLogin, onOpenRegister, onOpenSearchSchool, onOpenEditProfile, onOpenChangePassword, onLogout }) {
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
    <nav className="fixed top-0 left-0 right-0 z-40 h-16">
      {/* Frosted academic bar */}
      <div className="absolute inset-0 bg-white/90 dark:bg-[#080D1A]/90 backdrop-blur-xl border-b border-slate-200/90 dark:border-white/10 shadow-[0_1px_3px_rgba(15,23,42,0.04)] pointer-events-none transition-colors duration-200" />

      <div className="relative max-w-6xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-3">
        {/* Brand Logo */}
        <a
          href="/"
          className="flex items-center gap-3 shrink-0 group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-700 rounded-xl"
        >
          <div className="relative w-10 h-10 rounded-xl bg-[#1E40AF] dark:bg-sky-500 flex items-center justify-center shadow-md shadow-blue-900/20 dark:shadow-sky-500/25 transition-transform duration-150 group-hover:scale-[1.03]">
            <GraduationCap className="w-5 h-5 text-white dark:text-slate-950" />
            <span className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-emerald-500 ring-2 ring-white dark:ring-[#080D1A]" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-heading text-[16px] font-extrabold text-slate-900 dark:text-white tracking-tight leading-none">
                EduSAMS
              </span>
              <span className="hidden xs:inline-flex sm:inline-flex px-2 py-0.5 rounded-md text-[10px] font-bold bg-blue-50 text-[#1E40AF] border border-blue-200/80 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30">
                STEM AI
              </span>
            </div>
            <p className="hidden sm:block text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 font-medium">
              {user?.school_name || user?.schoolName || 'Cổng điểm danh & kết nối học đường'}
            </p>
          </div>
        </a>

        {/* Right Actions */}
        <div className="flex items-center gap-2 sm:gap-2.5">
          {/* Theme Toggle Button */}
          <button
            type="button"
            onClick={toggleTheme}
            title={isDark ? 'Chuyển sang giao diện Sáng' : 'Chuyển sang giao diện Tối'}
            aria-label={isDark ? 'Chuyển sang giao diện Sáng' : 'Chuyển sang giao diện Tối'}
            className="w-10 h-10 rounded-xl flex items-center justify-center text-slate-600 dark:text-slate-300 hover:text-slate-950 dark:hover:text-white bg-slate-100/90 dark:bg-white/[0.06] hover:bg-slate-200/80 dark:hover:bg-white/[0.12] border border-slate-200/90 dark:border-white/[0.1] transition-all duration-150"
          >
            {isDark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-[#1E40AF]" />}
          </button>

          {user ? (
            <>
              {isAdmin ? (
                <a
                  href="/app/index.html?school_id=1&view=view-platform-admin"
                  title="Quản trị toàn sàn"
                  className="inline-flex items-center justify-center gap-1.5 px-3 sm:px-3.5 h-10 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold shadow-sm shadow-rose-600/20 transition-all duration-150"
                >
                  <LayoutDashboard className="w-4 h-4" />
                  <span className="hidden sm:inline">Toàn sàn</span>
                </a>
              ) : hasSchool ? (
                <a
                  href={`/app/index.html?school_id=${user.schoolId || user.school_id}`}
                  title="Mở Bảng điều khiển & Camera AI"
                  className="inline-flex items-center justify-center gap-1.5 px-3 sm:px-3.5 h-10 rounded-xl bg-[#1E40AF] hover:bg-blue-900 dark:bg-sky-500 dark:hover:bg-sky-400 text-white dark:text-slate-950 text-xs font-bold shadow-sm shadow-blue-900/15 dark:shadow-sky-500/20 transition-all duration-150"
                >
                  <LayoutDashboard className="w-4 h-4" />
                  <span className="hidden sm:inline">Bảng điều khiển</span>
                </a>
              ) : (
                <button
                  type="button"
                  onClick={onOpenSearchSchool}
                  className="inline-flex items-center justify-center gap-1.5 px-3 sm:px-3.5 h-10 rounded-xl bg-[#EA580C] hover:bg-[#C2410C] text-white text-xs font-bold shadow-sm shadow-orange-600/20 transition-all duration-150"
                >
                  <School className="w-4 h-4" />
                  <span className="hidden sm:inline">Chọn trường</span>
                </button>
              )}

              <NotificationBell userRole={user.role} notifications={[]} />

              {/* User Profile Dropdown */}
              <div className="relative" ref={menuRef}>
                <button
                  type="button"
                  onClick={() => setMenuOpen((o) => !o)}
                  aria-expanded={menuOpen}
                  className="flex items-center gap-2 pl-1.5 pr-2.5 h-11 rounded-2xl hover:bg-slate-100 dark:hover:bg-white/[0.06] border border-slate-200/70 dark:border-white/[0.08] bg-white/70 dark:bg-white/[0.03] transition-all duration-150"
                >
                  <div className={`w-8 h-8 rounded-xl bg-gradient-to-br ${roleConf.color} flex items-center justify-center text-white text-xs font-extrabold shadow-sm shrink-0 overflow-hidden`}>
                    {user.avatar_url || user.face_photo_url ? (
                      <img src={user.avatar_url || user.face_photo_url} alt="Avatar" className="w-full h-full object-cover" onError={(e) => { e.currentTarget.style.display = 'none'; }} />
                    ) : (
                      getInitials(displayName)
                    )}
                  </div>
                  <div className="hidden sm:flex flex-col items-start leading-none">
                    <span className="text-[13px] font-semibold text-slate-900 dark:text-white truncate max-w-[125px]">{displayName}</span>
                    <span className={`mt-1 px-1.5 py-0.5 rounded text-[10px] font-semibold border ${roleConf.bg}`}>
                      {roleConf.label}
                    </span>
                  </div>
                  <ChevronDown className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${menuOpen ? 'rotate-180' : ''}`} />
                </button>

                {menuOpen && (
                  <div className="absolute right-0 mt-2 w-64 bg-white dark:bg-[#0F172A] border border-slate-200 dark:border-white/15 rounded-2xl shadow-2xl shadow-slate-900/15 dark:shadow-black/60 overflow-hidden z-50 animate-fadeIn">
                    <div className="p-4 border-b border-slate-200/80 dark:border-white/[0.08] bg-slate-50/70 dark:bg-white/[0.02]">
                      <div className="flex items-center gap-3">
                        <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${roleConf.color} flex items-center justify-center text-white text-sm font-extrabold shrink-0 overflow-hidden`}>
                          {user.avatar_url || user.face_photo_url ? (
                            <img src={user.avatar_url || user.face_photo_url} alt="Avatar" className="w-full h-full object-cover" onError={(e) => { e.currentTarget.style.display = 'none'; }} />
                          ) : (
                            getInitials(displayName)
                          )}
                        </div>
                        <div className="min-w-0">
                          <p className="text-sm font-bold text-slate-900 dark:text-white truncate">{displayName}</p>
                          <span className={`mt-1 px-2 py-0.5 rounded-md text-[10px] font-semibold border inline-block ${roleConf.bg}`}>
                            {roleConf.label}
                          </span>
                        </div>
                      </div>
                      {(user.memberCode || user.user_code || user.student_code) && (
                        <p className="mt-2.5 text-xs font-mono text-slate-600 dark:text-slate-300 font-semibold">
                          Mã định danh: {user.memberCode || user.user_code || user.student_code}
                        </p>
                      )}
                    </div>

                    <div className="p-1.5 space-y-0.5">
                      {(hasSchool || isAdmin) && (
                        <a
                          href={isAdmin ? "/app/index.html?school_id=1&view=view-platform-admin" : `/app/index.html?school_id=${user.schoolId || user.school_id}`}
                          className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-[#1E40AF] dark:text-sky-400 font-semibold hover:bg-blue-50 dark:hover:bg-sky-500/10 transition"
                        >
                          <LayoutDashboard className="w-4 h-4" />
                          Mở Bảng điều khiển &amp; Camera AI
                        </a>
                      )}
                      {!hasSchool && !isAdmin && (
                        <button
                          type="button"
                          onClick={() => { onOpenSearchSchool(); setMenuOpen(false); }}
                          className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-amber-700 dark:text-amber-400 font-semibold hover:bg-amber-50 dark:hover:bg-amber-500/10 transition"
                        >
                          <School className="w-4 h-4" />
                          Tham gia trường học
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => { onOpenEditProfile && onOpenEditProfile(); setMenuOpen(false); }}
                        className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-slate-700 dark:text-slate-300 font-medium hover:bg-slate-100 dark:hover:bg-white/[0.06] transition"
                      >
                        <User className="w-4 h-4" />
                        Thông tin cá nhân
                      </button>
                      <button
                        type="button"
                        onClick={() => { onOpenChangePassword(); setMenuOpen(false); }}
                        className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-slate-700 dark:text-slate-300 font-medium hover:bg-slate-100 dark:hover:bg-white/[0.06] transition"
                      >
                        <KeyRound className="w-4 h-4" />
                        Đổi mật khẩu
                      </button>
                      <div className="h-px bg-slate-200/80 dark:bg-white/[0.06] mx-2 my-1" />
                      <button
                        type="button"
                        onClick={() => { onLogout(); setMenuOpen(false); }}
                        className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs text-rose-600 dark:text-rose-400 font-semibold hover:bg-rose-50 dark:hover:bg-rose-500/10 transition"
                      >
                        <LogOut className="w-4 h-4" />
                        Đăng xuất
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={onOpenSearchSchool}
                className="hidden md:inline-flex items-center gap-1.5 px-3.5 h-10 rounded-xl text-slate-700 dark:text-slate-300 hover:text-slate-950 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/[0.06] text-xs font-semibold transition"
              >
                <Search className="w-3.5 h-3.5 text-[#1E40AF] dark:text-sky-400" />
                <span>Tra cứu trường</span>
              </button>
              <Button variant="outline" size="sm" onClick={onOpenLogin}>
                Đăng nhập
              </Button>
              <Button variant="cta" size="sm" onClick={onOpenRegister}>
                Đăng ký
              </Button>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
