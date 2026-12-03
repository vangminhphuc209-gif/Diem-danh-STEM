import React, { useState } from 'react';
import { Navbar } from './components/layout/Navbar';
import { SchoolSearchModal } from './components/schools/SchoolSearchModal';
import { LoginModal } from './features/auth/LoginModal';
import { RegisterModal } from './features/auth/RegisterModal';
import { ChangePasswordModal } from './features/auth/ChangePasswordModal';
import { ForgotPasswordModal } from './features/auth/ForgotPasswordModal';
import { SchoolFeed } from './features/feed/SchoolFeed';
import { useAuth } from './hooks/useAuth';
import { Button } from './components/common/Button';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import {
  GraduationCap,
  ShieldCheck,
  Sparkles,
  UserPlus,
  LogIn,
  Compass,
  ScanFace,
  CheckCircle2,
  Clock,
  Shirt,
  Flame,
  BellRing,
  ArrowUpRight,
} from 'lucide-react';

export default function App() {
  const { user, isAuthenticated, logout } = useAuth();
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isLoginOpen, setIsLoginOpen] = useState(false);
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);
  const [isForgotPasswordOpen, setIsForgotPasswordOpen] = useState(false);
  const [isChangePasswordOpen, setIsChangePasswordOpen] = useState(false);

  return (
    <ErrorBoundary>
      <div className="relative min-h-screen bg-[#F8FAFC] dark:bg-[#0B0F19] text-slate-900 dark:text-slate-50 flex flex-col font-sans overflow-x-hidden transition-colors duration-200">
        {/* Ambient Background Glows for Glassmorphism */}
        <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
          <div className="absolute -top-40 -left-32 w-[480px] h-[480px] rounded-full bg-blue-500/10 dark:bg-sky-500/10 blur-[120px]" />
          <div className="absolute top-1/3 -right-32 w-[420px] h-[420px] rounded-full bg-indigo-500/10 dark:bg-indigo-500/10 blur-[120px]" />
          <div className="absolute -bottom-40 left-1/3 w-[380px] h-[380px] rounded-full bg-amber-500/5 dark:bg-cyan-500/10 blur-[110px]" />
        </div>

        {/* Navigation Header */}
        <Navbar
          user={user}
          onOpenLogin={() => setIsLoginOpen(true)}
          onOpenRegister={() => setIsRegisterOpen(true)}
          onOpenSearchSchool={() => setIsSearchOpen(true)}
          onOpenChangePassword={() => setIsChangePasswordOpen(true)}
          onLogout={logout}
        />

        {/* Main Content Area */}
        <main className="relative z-10 flex-1 pt-16">
          {isAuthenticated ? (
            <SchoolFeed
              currentUser={user}
              onOpenSearchSchool={() => setIsSearchOpen(true)}
            />
          ) : (
            /* Guest Hero & Bento Grid Showcase */
            <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-16 space-y-12 sm:space-y-16">
              {/* Hero Header */}
              <section className="text-center space-y-6 max-w-3xl mx-auto animate-slideUp">
                <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-blue-50 dark:bg-sky-500/10 border border-blue-200 dark:border-sky-500/25 text-blue-700 dark:text-sky-400 text-xs font-semibold shadow-sm">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Nền Tảng EdTech & Điểm Danh AI Thế Hệ Mới</span>
                </div>

                <h1 className="font-heading text-3xl sm:text-5xl md:text-6xl font-extrabold tracking-tight leading-[1.12] text-slate-900 dark:text-white">
                  Kết Nối Học Đường &{' '}
                  <span className="bg-gradient-to-r from-blue-600 via-indigo-600 to-cyan-500 dark:from-sky-400 dark:via-blue-400 dark:to-cyan-300 bg-clip-text text-transparent">
                    Điểm Danh AI Tự Động
                  </span>
                </h1>

                <p className="text-slate-600 dark:text-slate-300 text-sm sm:text-lg max-w-2xl mx-auto leading-relaxed">
                  Mỗi trường học một không gian số độc lập. Giám sát điểm danh camera AI theo thời gian thực, kết nối phụ huynh tức thì và quản trị phân quyền chặt chẽ.
                </p>

                <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-center gap-3 sm:gap-4 pt-2 max-w-xs sm:max-w-none mx-auto">
                  <Button variant="cta" size="lg" onClick={() => setIsRegisterOpen(true)} className="justify-center">
                    <UserPlus className="w-5 h-5" />
                    <span>Đăng Ký Tài Khoản</span>
                  </Button>
                  <Button variant="outline" size="lg" onClick={() => setIsLoginOpen(true)} className="justify-center">
                    <LogIn className="w-5 h-5" />
                    <span>Đăng Nhập</span>
                  </Button>
                  <Button variant="ghost" size="lg" onClick={() => setIsSearchOpen(true)} className="justify-center">
                    <Compass className="w-5 h-5 text-blue-600 dark:text-sky-400" />
                    <span>Khám Phá Trường Học</span>
                  </Button>
                </div>
              </section>

              {/* Bento Grid 12 Columns */}
              <section className="grid grid-cols-1 lg:grid-cols-12 gap-5 sm:gap-6">
                {/* Hero Bento Tile: AI Camera Live Telemetry Preview (7 cols) */}
                <div className="lg:col-span-7 bento-card bento-card-hover p-6 sm:p-7 flex flex-col justify-between gap-6">
                  <div className="flex items-start justify-between gap-4">
                    <div className="space-y-1.5">
                      <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-400 dark:border-emerald-500/30 text-[11px] font-semibold">
                        <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                        <span>Trạm Camera AI #1 • ONLINE</span>
                      </div>
                      <h2 className="font-heading text-xl sm:text-2xl font-bold text-slate-900 dark:text-white">
                        Nhận Diện Khuôn Mặt & Đồng Phục Thời Gian Thực
                      </h2>
                    </div>
                    <div className="w-11 h-11 rounded-2xl bg-blue-50 dark:bg-sky-500/15 border border-blue-200/80 dark:border-sky-500/30 flex items-center justify-center shrink-0">
                      <ScanFace className="w-5 h-5 text-blue-700 dark:text-sky-400" />
                    </div>
                  </div>

                  {/* Live Telemetry Sample Rows */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-3 p-3.5 rounded-xl bg-slate-100/80 dark:bg-slate-900/70 border border-slate-200/80 dark:border-white/[0.06]">
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center text-white text-xs font-bold shrink-0">
                          NA
                        </div>
                        <div className="min-w-0">
                          <p className="font-heading text-sm font-semibold text-slate-900 dark:text-white truncate">Nguyễn Minh Anh</p>
                          <p className="font-mono text-[11px] text-slate-500 dark:text-slate-400">HS-2026-104 • 12A1 • 07:08:14</p>
                        </div>
                      </div>
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-400 dark:border-emerald-500/30 shrink-0">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Đúng giờ
                      </span>
                    </div>

                    <div className="flex items-center justify-between gap-3 p-3.5 rounded-xl bg-slate-100/80 dark:bg-slate-900/70 border border-slate-200/80 dark:border-white/[0.06]">
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center text-white text-xs font-bold shrink-0">
                          KH
                        </div>
                        <div className="min-w-0">
                          <p className="font-heading text-sm font-semibold text-slate-900 dark:text-white truncate">Trần Quốc Huy</p>
                          <p className="font-mono text-[11px] text-slate-500 dark:text-slate-400">HS-2026-289 • 11B2 • 07:21:05</p>
                        </div>
                      </div>
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-500/15 dark:text-amber-400 dark:border-amber-500/30 shrink-0">
                        <Clock className="w-3.5 h-3.5" />
                        Đi trễ
                      </span>
                    </div>

                    <div className="flex items-center justify-between gap-3 p-3.5 rounded-xl bg-slate-100/80 dark:bg-slate-900/70 border border-slate-200/80 dark:border-white/[0.06]">
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-purple-500 to-violet-600 flex items-center justify-center text-white text-xs font-bold shrink-0">
                          PL
                        </div>
                        <div className="min-w-0">
                          <p className="font-heading text-sm font-semibold text-slate-900 dark:text-white truncate">Lê Thảo Linh</p>
                          <p className="font-mono text-[11px] text-slate-500 dark:text-slate-400">HS-2026-412 • 10C1 • 07:11:39</p>
                        </div>
                      </div>
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-purple-50 text-purple-700 border border-purple-200 dark:bg-purple-500/15 dark:text-purple-400 dark:border-purple-500/30 shrink-0">
                        <Shirt className="w-3.5 h-3.5" />
                        Lỗi đồng phục
                      </span>
                    </div>
                  </div>
                </div>

                {/* Right Stacked Bento Column (5 cols) */}
                <div className="lg:col-span-5 flex flex-col gap-5 sm:gap-6">
                  <div className="bento-card bento-card-hover p-6 flex-1 flex flex-col justify-between gap-4">
                    <div className="flex items-center justify-between">
                      <div className="w-11 h-11 rounded-2xl bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-200 dark:border-emerald-500/30 flex items-center justify-center">
                        <ShieldCheck className="w-5 h-5 text-emerald-700 dark:text-emerald-400" />
                      </div>
                      <span className="font-mono text-xs font-semibold text-slate-500 dark:text-slate-400">RBAC • Multi-Tenant</span>
                    </div>
                    <div className="space-y-1.5">
                      <h3 className="font-heading text-lg font-bold text-slate-900 dark:text-white">
                        Mã Định Danh & Phân Quyền Tự Động
                      </h3>
                      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                        Tự động cấp mã chuẩn Học Sinh, Giáo Viên, Phụ Huynh, Giám Thị ngay khi đăng ký và kiểm soát duyệt 1-click bởi Hiệu Trưởng.
                      </p>
                    </div>
                  </div>

                  <div className="bento-card bento-card-hover p-6 flex-1 flex flex-col justify-between gap-4">
                    <div className="flex items-center justify-between">
                      <div className="w-11 h-11 rounded-2xl bg-amber-50 dark:bg-amber-500/15 border border-amber-200 dark:border-amber-500/30 flex items-center justify-center">
                        <BellRing className="w-5 h-5 text-amber-700 dark:text-amber-400" />
                      </div>
                      <button
                        onClick={() => setIsSearchOpen(true)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 dark:text-sky-400 hover:underline min-h-0"
                      >
                        <span>Tìm trường</span>
                        <ArrowUpRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                    <div className="space-y-1.5">
                      <h3 className="font-heading text-lg font-bold text-slate-900 dark:text-white">
                        Đồng Bộ Phụ Huynh & Nhà Trường
                      </h3>
                      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                        Cập nhật lịch sử điểm danh, thông báo khẩn, đơn xin phép và bảng vinh danh chuyên cần tức thì trên Web & Mobile.
                      </p>
                    </div>
                  </div>
                </div>

                {/* Bottom 3 Compact Bento Tiles */}
                <div className="lg:col-span-4 bento-card bento-card-hover p-5 flex items-start gap-4">
                  <div className="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-500/15 border border-indigo-200 dark:border-indigo-500/30 flex items-center justify-center shrink-0">
                    <GraduationCap className="w-5 h-5 text-indigo-700 dark:text-indigo-400" />
                  </div>
                  <div className="space-y-1">
                    <h4 className="font-heading text-sm font-bold text-slate-900 dark:text-white">Hiệu Trưởng 1-Click Duyệt</h4>
                    <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                      Phê duyệt thành viên gia nhập trường nhanh chóng, minh bạch theo từng lớp.
                    </p>
                  </div>
                </div>

                <div className="lg:col-span-4 bento-card bento-card-hover p-5 flex items-start gap-4">
                  <div className="w-10 h-10 rounded-xl bg-orange-50 dark:bg-amber-500/15 border border-orange-200 dark:border-amber-500/30 flex items-center justify-center shrink-0">
                    <Flame className="w-5 h-5 text-orange-600 dark:text-amber-400" />
                  </div>
                  <div className="space-y-1">
                    <h4 className="font-heading text-sm font-bold text-slate-900 dark:text-white">Chuỗi Chuyên Cần & Vinh Danh</h4>
                    <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                      Khuyến khích học sinh đi học đúng giờ qua bảng xếp hạng và huy hiệu chuyên cần.
                    </p>
                  </div>
                </div>

                <div className="lg:col-span-4 bento-card bento-card-hover p-5 flex items-start gap-4">
                  <div className="w-10 h-10 rounded-xl bg-cyan-50 dark:bg-cyan-500/15 border border-cyan-200 dark:border-cyan-500/30 flex items-center justify-center shrink-0">
                    <Sparkles className="w-5 h-5 text-cyan-700 dark:text-cyan-400" />
                  </div>
                  <div className="space-y-1">
                    <h4 className="font-heading text-sm font-bold text-slate-900 dark:text-white">Chuẩn Giao Diện Sáng & Tối</h4>
                    <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                      Chuyển đổi linh hoạt giữa Obsidian Navy dịu mắt và Light Mode thanh thoát.
                    </p>
                  </div>
                </div>
              </section>
            </div>
          )}
        </main>

        {/* Global Modals */}
        <SchoolSearchModal
          isOpen={isSearchOpen}
          onClose={() => setIsSearchOpen(false)}
          currentUser={user || {}}
          onOpenLogin={() => {
            setIsSearchOpen(false);
            setIsLoginOpen(true);
          }}
          onOpenRegister={() => {
            setIsSearchOpen(false);
            setIsRegisterOpen(true);
          }}
          onJoinedSuccess={() => {
            setIsSearchOpen(false);
          }}
        />

        <LoginModal
          isOpen={isLoginOpen}
          onClose={() => setIsLoginOpen(false)}
          onSwitchToRegister={() => {
            setIsLoginOpen(false);
            setIsRegisterOpen(true);
          }}
          onForgotPassword={() => {
            setIsLoginOpen(false);
            setIsForgotPasswordOpen(true);
          }}
          onNeedJoinSchool={() => {
            setIsSearchOpen(true);
          }}
        />

        <ForgotPasswordModal
          isOpen={isForgotPasswordOpen}
          onClose={() => setIsForgotPasswordOpen(false)}
          onSwitchToLogin={() => {
            setIsForgotPasswordOpen(false);
            setIsLoginOpen(true);
          }}
        />

        <RegisterModal
          isOpen={isRegisterOpen}
          onClose={() => setIsRegisterOpen(false)}
          onRegisterSuccess={() => {
            setIsRegisterOpen(false);
            setIsSearchOpen(true);
          }}
          onSwitchToLogin={() => {
            setIsRegisterOpen(false);
            setIsLoginOpen(true);
          }}
        />

        <ChangePasswordModal
          isOpen={isChangePasswordOpen}
          onClose={() => setIsChangePasswordOpen(false)}
          user={user}
        />
      </div>
    </ErrorBoundary>
  );
}
