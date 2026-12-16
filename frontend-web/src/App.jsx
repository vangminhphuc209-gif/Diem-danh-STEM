import React, { useState, useEffect, useRef, Suspense, lazy } from 'react';
import { Navbar } from './components/layout/Navbar';
import { useAuth } from './hooks/useAuth';
import { Button } from './components/common/Button';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import {
  GraduationCap,
  ShieldCheck,
  UserPlus,
  LogIn,
  Compass,
  ScanFace,
  CheckCircle2,
  Clock,
  Shirt,
  Flame,
  BellRing,
  Loader2,
  AlertCircle,
  QrCode,
  Camera,
  Users,
  BookOpenCheck,
} from 'lucide-react';

const GATE_SCENARIOS = [
  {
    id: 'ontime',
    tabLabel: 'Đúng giờ & Đồng phục',
    gateName: 'Cổng chính A1 • Trạm AI #01',
    timestamp: '06:58:14',
    studentName: 'Nguyễn Minh Anh',
    studentCode: 'HS-2026-104',
    className: 'Lớp 12A1',
    initials: 'MA',
    avatarTone: 'from-[#1E40AF] to-[#0284C7]',
    confidence: '99.4% khớp FaceID',
    attendanceBadge: 'Đúng giờ ca sáng',
    attendanceCls: 'bg-emerald-50 text-emerald-800 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30',
    uniformLabel: 'Áo sơ mi & phù hiệu chuẩn trường',
    uniformOk: true,
    streakNote: 'Cộng +1 ngày Chuỗi lửa chuyên cần (18 ngày liên tiếp)',
    parentNotice: 'Đã gửi thông báo đến Phụ huynh: Minh Anh đã vào trường lúc 06:58.',
    modeIcon: ScanFace,
  },
  {
    id: 'uniform',
    tabLabel: 'Nhắc nhở đồng phục',
    gateName: 'Cổng phụ B2 • Trạm AI #02',
    timestamp: '07:06:42',
    studentName: 'Lê Thảo Linh',
    studentCode: 'HS-2026-412',
    className: 'Lớp 10C1',
    initials: 'TL',
    avatarTone: 'from-amber-500 to-orange-600',
    confidence: '98.9% khớp FaceID',
    attendanceBadge: 'Đúng giờ • Cần lưu ý ĐP',
    attendanceCls: 'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30',
    uniformLabel: 'Thiếu khăn quàng / phù hiệu theo quy định thứ Hai',
    uniformOk: false,
    streakNote: 'Ghi nhận nhắc nhở nhẹ cho Giám thị & Giáo viên chủ nhiệm',
    parentNotice: 'GVCN lớp 10C1 nhận bản tin tự động kèm khung giờ qua cổng.',
    modeIcon: Shirt,
  },
  {
    id: 'qrpass',
    tabLabel: 'Thẻ QR dự phòng',
    gateName: 'Quầy Giám thị • Trạm Quét QR',
    timestamp: '07:03:09',
    studentName: 'Trần Quốc Huy',
    studentCode: 'HS-2026-289',
    className: 'Lớp 11B2',
    initials: 'QH',
    avatarTone: 'from-emerald-600 to-teal-600',
    confidence: 'Xác thực chữ ký QR hợp lệ',
    attendanceBadge: 'Quét thẻ thành công',
    attendanceCls: 'bg-sky-50 text-sky-800 border-sky-200 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30',
    uniformLabel: 'Đồng phục thể dục đúng lịch học buổi sáng',
    uniformOk: true,
    streakNote: 'Đồng bộ ngay khi học sinh đeo khẩu trang hoặc chưa đăng ký FaceID',
    parentNotice: 'Nhật ký điểm danh cập nhật tức thì trên sổ liên lạc điện tử.',
    modeIcon: QrCode,
  },
];

const SchoolSearchModal = lazy(() =>
  import('./components/schools/SchoolSearchModal').then((m) => ({ default: m.SchoolSearchModal }))
);
const LoginModal = lazy(() =>
  import('./features/auth/LoginModal').then((m) => ({ default: m.LoginModal }))
);
const RegisterModal = lazy(() =>
  import('./features/auth/RegisterModal').then((m) => ({ default: m.RegisterModal }))
);
const ChangePasswordModal = lazy(() =>
  import('./features/auth/ChangePasswordModal').then((m) => ({ default: m.ChangePasswordModal }))
);
const EditProfileModal = lazy(() =>
  import('./features/auth/EditProfileModal').then((m) => ({ default: m.EditProfileModal }))
);
const ForgotPasswordModal = lazy(() =>
  import('./features/auth/ForgotPasswordModal').then((m) => ({ default: m.ForgotPasswordModal }))
);
const SchoolFeed = lazy(() =>
  import('./features/feed/SchoolFeed').then((m) => ({ default: m.SchoolFeed }))
);
const AssistantWidget = lazy(() =>
  import('./features/assistant/AssistantWidget').then((m) => ({ default: m.AssistantWidget }))
);

function SectionLoader({ label = 'Đang tải...' }) {
  return (
    <div className="py-24 flex flex-col items-center justify-center gap-3 text-slate-600 dark:text-slate-300">
      <Loader2 className="w-7 h-7 animate-spin text-blue-600 dark:text-sky-400" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}

export default function App() {
  const { user, isAuthenticated, loading, authError, logout, refreshUser, setSessionUser } = useAuth();
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isLoginOpen, setIsLoginOpen] = useState(false);
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);
  const [isForgotPasswordOpen, setIsForgotPasswordOpen] = useState(false);
  const [isChangePasswordOpen, setIsChangePasswordOpen] = useState(false);
  const [isEditProfileOpen, setIsEditProfileOpen] = useState(false);
  const [activeScenarioId, setActiveScenarioId] = useState('ontime');
  const checkedRegisterParamRef = useRef(false);
  const activeScenario = GATE_SCENARIOS.find((s) => s.id === activeScenarioId) || GATE_SCENARIOS[0];
  const ScenarioIcon = activeScenario.modeIcon;

  // Chỉ tự động mở modal đăng ký khi đã xác định chắc chắn chưa đăng nhập
  useEffect(() => {
    if (isAuthenticated) {
      setIsRegisterOpen(false);
      return;
    }
    if (!loading && !checkedRegisterParamRef.current) {
      checkedRegisterParamRef.current = true;
      try {
        const q = new URLSearchParams(window.location.search);
        if (q.has('dang-ky') || q.has('register')) {
          setIsRegisterOpen(true);
        }
      } catch {
        // ignore URL parsing errors
      }
    }
  }, [loading, isAuthenticated]);

  return (
    <ErrorBoundary>
      <div className="relative min-h-screen bg-[#F4F7FB] dark:bg-[#080D1A] campus-grid-bg text-slate-900 dark:text-slate-50 flex flex-col font-sans overflow-x-hidden transition-colors duration-200">
        {/* Subtle Architectural Daylight / Night Accents */}
        <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
          <div className="absolute -top-48 left-1/4 w-[520px] h-[360px] rounded-full bg-blue-600/[0.06] dark:bg-sky-500/[0.08] blur-[120px]" />
          <div className="absolute top-1/2 -right-36 w-[420px] h-[420px] rounded-full bg-sky-500/[0.05] dark:bg-blue-600/[0.08] blur-[120px]" />
        </div>

        {/* Navigation Header */}
        <Navbar
          user={user}
          onOpenLogin={() => setIsLoginOpen(true)}
          onOpenRegister={() => setIsRegisterOpen(true)}
          onOpenSearchSchool={() => setIsSearchOpen(true)}
          onOpenEditProfile={() => setIsEditProfileOpen(true)}
          onOpenChangePassword={() => setIsChangePasswordOpen(true)}
          onLogout={logout}
        />

        {/* Main Content Area */}
        <main className="relative z-10 flex-1 pt-16">
          {authError && !isAuthenticated && (
            <div className="max-w-3xl mx-auto px-4 sm:px-6 pt-4">
              <div className="p-3.5 rounded-2xl bg-amber-50 dark:bg-amber-500/10 border border-amber-200 dark:border-amber-500/30 text-amber-800 dark:text-amber-200 text-xs flex items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0 text-amber-600 dark:text-amber-400" />
                  <span>{authError}</span>
                </div>
                <button
                  type="button"
                  onClick={() => window.location.reload()}
                  className="px-3 py-1 rounded-lg bg-amber-600 hover:bg-amber-700 text-white font-semibold shrink-0 min-h-0"
                >
                  Thử lại
                </button>
              </div>
            </div>
          )}

          {loading ? (
            <SectionLoader label="Đang khôi phục phiên đăng nhập..." />
          ) : isAuthenticated ? (
            <Suspense fallback={<SectionLoader label="Đang tải cổng trường học..." />}>
              <SchoolFeed
                currentUser={user}
                onOpenSearchSchool={() => setIsSearchOpen(true)}
              />
            </Suspense>
          ) : (
            /* Guest Campus Showcase: Asymmetric Editorial Hero + Interactive AI Gate Terminal */
            <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 sm:py-14 space-y-14 sm:space-y-20">
              {/* 1. Asymmetric Hero */}
              <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center animate-slideUp">
                {/* Left Column: Vietnamese School Identity & Primary Actions */}
                <div className="lg:col-span-6 space-y-6 text-left">
                  <div className="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-white dark:bg-slate-900/90 border border-slate-200/90 dark:border-white/15 shadow-sm">
                    <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                    <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">
                      Hệ thống điểm danh học đường thông minh
                    </span>
                    <span className="font-mono text-[11px] font-semibold text-[#1E40AF] dark:text-sky-400 pl-2 border-l border-slate-200 dark:border-white/10">
                      Ca sáng 06:45 – 07:15
                    </span>
                  </div>

                  <h1 className="font-heading text-3xl sm:text-4xl xl:text-[2.45rem] font-extrabold tracking-tight leading-[1.3] text-slate-900 dark:text-white">
                    Điểm danh khuôn mặt, kiểm tra đồng phục và kết nối phụ huynh ngay tại cổng trường.
                  </h1>

                  <p className="text-slate-600 dark:text-slate-300 text-base leading-relaxed max-w-xl">
                    EduSAMS thiết kế riêng một không gian số độc lập cho từng trường học Việt Nam: tự động ghi nhận giờ vào lớp bằng Camera AI hoặc thẻ QR, theo dõi nề nếp minh bạch và báo tin tức thì tới gia đình.
                  </p>

                  <div className="flex flex-col sm:flex-row flex-wrap items-stretch sm:items-center gap-3 pt-1">
                    <Button variant="cta" size="lg" onClick={() => setIsRegisterOpen(true)} className="justify-center">
                      <UserPlus className="w-5 h-5" />
                      <span>Đăng ký tài khoản</span>
                    </Button>
                    <Button variant="primary" size="lg" onClick={() => setIsLoginOpen(true)} className="justify-center">
                      <LogIn className="w-5 h-5" />
                      <span>Đăng nhập</span>
                    </Button>
                    <Button variant="outline" size="lg" onClick={() => setIsSearchOpen(true)} className="justify-center">
                      <Compass className="w-5 h-5 text-[#1E40AF] dark:text-sky-400" />
                      <span>Tra cứu trường học</span>
                    </Button>
                  </div>

                  {/* Factual Campus Metrics Strip */}
                  <div className="pt-3 grid grid-cols-3 gap-3 sm:gap-5 border-t border-slate-200/90 dark:border-white/10">
                    <div>
                      <p className="font-mono text-lg sm:text-xl font-bold text-[#1E40AF] dark:text-sky-400">&lt; 0.4 giây</p>
                      <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">Nhận diện qua cổng</p>
                    </div>
                    <div>
                      <p className="font-mono text-lg sm:text-xl font-bold text-slate-900 dark:text-white">FaceID + QR</p>
                      <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">Hai lớp xác thực linh hoạt</p>
                    </div>
                    <div>
                      <p className="font-mono text-lg sm:text-xl font-bold text-emerald-700 dark:text-emerald-400">54 dân tộc</p>
                      <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">Hỗ trợ đồng phục đặc thù</p>
                    </div>
                  </div>
                </div>

                {/* Right Column: Interactive AI School Gate Terminal (Signature Centerpiece) */}
                <div className="lg:col-span-6">
                  <div className="bento-card p-4 sm:p-6 space-y-4 border-slate-300/80 dark:border-sky-500/25 shadow-xl shadow-blue-950/[0.06] dark:shadow-black/50">
                    {/* Top Viewfinder Header */}
                    <div className="flex items-center justify-between gap-3 flex-wrap">
                      <div className="flex items-center gap-2.5">
                        <div className="w-9 h-9 rounded-xl bg-[#1E40AF]/10 dark:bg-sky-500/15 border border-[#1E40AF]/20 dark:border-sky-400/30 flex items-center justify-center">
                          <Camera className="w-4 h-4 text-[#1E40AF] dark:text-sky-400" />
                        </div>
                        <div>
                          <p className="text-xs font-bold text-slate-900 dark:text-white leading-tight">
                            Mô phỏng Trạm Cổng Trường AI
                          </p>
                          <p className="font-mono text-[11px] text-slate-500 dark:text-slate-400">
                            {activeScenario.gateName}
                          </p>
                        </div>
                      </div>
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30 font-mono text-[11px] font-semibold">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                        TRỰC TUYẾN • {activeScenario.timestamp}
                      </span>
                    </div>

                    {/* Interactive Scenario Switcher */}
                    <div
                      role="tablist"
                      aria-label="Chọn tình huống điểm danh mẫu"
                      className="grid grid-cols-3 gap-1.5 p-1 rounded-xl bg-slate-100 dark:bg-slate-900/90 border border-slate-200/80 dark:border-white/10"
                    >
                      {GATE_SCENARIOS.map((sc) => {
                        const active = sc.id === activeScenario.id;
                        return (
                          <button
                            key={sc.id}
                            type="button"
                            role="tab"
                            aria-selected={active}
                            onClick={() => setActiveScenarioId(sc.id)}
                            className={`px-2.5 py-2 rounded-lg text-[11px] sm:text-xs font-semibold transition-all min-h-[40px] leading-tight ${
                              active
                                ? 'bg-white dark:bg-[#182338] text-[#1E40AF] dark:text-sky-300 shadow-sm border border-slate-200/80 dark:border-sky-500/30'
                                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                            }`}
                          >
                            {sc.tabLabel}
                          </button>
                        );
                      })}
                    </div>

                    {/* Optical Detection Frame */}
                    <div className="optical-corners rounded-2xl bg-slate-50/90 dark:bg-[#0B1222] border border-slate-200/90 dark:border-white/10 p-4 sm:p-5 space-y-4">
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-3.5 min-w-0">
                          <div className={`w-13 h-13 sm:w-14 sm:h-14 rounded-2xl bg-gradient-to-br ${activeScenario.avatarTone} flex items-center justify-center text-white font-bold text-base shadow-md shrink-0 p-3.5`}>
                            {activeScenario.initials}
                          </div>
                          <div className="min-w-0">
                            <div className="flex items-center gap-2 flex-wrap">
                              <h2 className="font-heading text-base sm:text-lg font-bold text-slate-900 dark:text-white truncate">
                                {activeScenario.studentName}
                              </h2>
                              <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-blue-50 text-[#1E40AF] border border-blue-200/80 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30">
                                {activeScenario.className}
                              </span>
                            </div>
                            <p className="font-mono text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                              Mã định danh: {activeScenario.studentCode}
                            </p>
                            <p className="text-xs font-medium text-[#0284C7] dark:text-sky-400 mt-1 flex items-center gap-1.5">
                              <ScenarioIcon className="w-3.5 h-3.5 shrink-0" />
                              <span>{activeScenario.confidence}</span>
                            </p>
                          </div>
                        </div>

                        <span className={`px-2.5 py-1 rounded-lg text-xs font-bold border shrink-0 ${activeScenario.attendanceCls}`}>
                          {activeScenario.attendanceBadge}
                        </span>
                      </div>

                      {/* Uniform & Streak Telemetry Grid */}
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        <div className="p-3 rounded-xl bg-white dark:bg-slate-900/80 border border-slate-200/80 dark:border-white/[0.07] flex items-start gap-2.5">
                          <Shirt className={`w-4 h-4 mt-0.5 shrink-0 ${activeScenario.uniformOk ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'}`} />
                          <div>
                            <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">Kiểm tra tác phong</p>
                            <p className="text-xs font-semibold text-slate-800 dark:text-slate-100 mt-0.5 leading-snug">
                              {activeScenario.uniformLabel}
                            </p>
                          </div>
                        </div>

                        <div className="p-3 rounded-xl bg-white dark:bg-slate-900/80 border border-slate-200/80 dark:border-white/[0.07] flex items-start gap-2.5">
                          <Flame className="w-4 h-4 mt-0.5 shrink-0 text-[#EA580C] dark:text-amber-400" />
                          <div>
                            <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">Điểm thi đua &amp; Chuỗi lửa</p>
                            <p className="text-xs font-semibold text-slate-800 dark:text-slate-100 mt-0.5 leading-snug">
                              {activeScenario.streakNote}
                            </p>
                          </div>
                        </div>
                      </div>

                      {/* Instant Parent Dispatch Line */}
                      <div className="px-3.5 py-2.5 rounded-xl bg-blue-50/80 dark:bg-sky-500/10 border border-blue-200/70 dark:border-sky-500/20 flex items-center gap-2.5 text-xs text-slate-700 dark:text-slate-200">
                        <BellRing className="w-4 h-4 text-[#1E40AF] dark:text-sky-400 shrink-0" />
                        <span className="leading-snug">{activeScenario.parentNotice}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </section>

              {/* 2. Role-Grounded School Workspaces */}
              <section className="space-y-6">
                <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 border-b border-slate-200/90 dark:border-white/10 pb-4">
                  <div>
                    <h2 className="font-heading text-xl sm:text-2xl font-extrabold text-slate-900 dark:text-white">
                      Đồng bộ cho mọi vai trò trong nhà trường
                    </h2>
                    <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                      Mỗi tài khoản được phân quyền đúng chức năng ngay sau khi Ban Giám Hiệu phê duyệt.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setIsSearchOpen(true)}
                    className="self-start sm:self-auto inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white dark:bg-white/[0.05] border border-slate-200/90 dark:border-white/10 text-xs font-bold text-[#1E40AF] dark:text-sky-400 hover:border-blue-400 transition min-h-[40px]"
                  >
                    <Compass className="w-4 h-4" />
                    <span>Xem danh sách trường đang hoạt động</span>
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                  {/* Card 1: Ban Giám Hiệu & Giám Thị */}
                  <div className="bento-card bento-card-hover p-6 flex flex-col justify-between gap-5">
                    <div className="space-y-3">
                      <div className="w-11 h-11 rounded-xl bg-blue-50 dark:bg-sky-500/15 border border-blue-200/80 dark:border-sky-500/30 flex items-center justify-center">
                        <ShieldCheck className="w-5 h-5 text-[#1E40AF] dark:text-sky-400" />
                      </div>
                      <h3 className="font-heading text-lg font-bold text-slate-900 dark:text-white">
                        Ban Giám Hiệu &amp; Giám Thị
                      </h3>
                      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                        Quan sát trực tiếp lưới Camera AI tại các cổng, duyệt thành viên gia nhập trường với 1 chạm và xuất báo cáo chuyên cần ra Word hoặc PDF.
                      </p>
                    </div>
                    <ul className="space-y-2 pt-3 border-t border-slate-200/80 dark:border-white/[0.07] text-xs text-slate-700 dark:text-slate-300 font-medium">
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                        <span>Thống kê sĩ số, đi trễ và đồng phục theo giờ thực</span>
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                        <span>Cảnh báo che khuất camera và người lạ tại cổng</span>
                      </li>
                    </ul>
                  </div>

                  {/* Card 2: Giáo Viên Chủ Nhiệm */}
                  <div className="bento-card bento-card-hover p-6 flex flex-col justify-between gap-5">
                    <div className="space-y-3">
                      <div className="w-11 h-11 rounded-xl bg-indigo-50 dark:bg-indigo-500/15 border border-indigo-200/80 dark:border-indigo-500/30 flex items-center justify-center">
                        <BookOpenCheck className="w-5 h-5 text-indigo-700 dark:text-indigo-400" />
                      </div>
                      <h3 className="font-heading text-lg font-bold text-slate-900 dark:text-white">
                        Giáo Viên Chủ Nhiệm
                      </h3>
                      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                        Nắm sĩ số lớp ngay đầu tiết 1 mà không cần điểm danh giấy, duyệt đơn xin nghỉ phép trực tuyến và trao đổi bài tập trong Không gian lớp.
                      </p>
                    </div>
                    <ul className="space-y-2 pt-3 border-t border-slate-200/80 dark:border-white/[0.07] text-xs text-slate-700 dark:text-slate-300 font-medium">
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                        <span>Điểm danh bổ sung &amp; in bộ thẻ QR cho cả lớp</span>
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                        <span>Đăng thông báo khẩn gửi tới toàn bộ phụ huynh</span>
                      </li>
                    </ul>
                  </div>

                  {/* Card 3: Phụ Huynh & Học Sinh */}
                  <div className="bento-card bento-card-hover p-6 flex flex-col justify-between gap-5">
                    <div className="space-y-3">
                      <div className="w-11 h-11 rounded-xl bg-amber-50 dark:bg-amber-500/15 border border-amber-200/80 dark:border-amber-500/30 flex items-center justify-center">
                        <Users className="w-5 h-5 text-[#EA580C] dark:text-amber-400" />
                      </div>
                      <h3 className="font-heading text-lg font-bold text-slate-900 dark:text-white">
                        Phụ Huynh &amp; Học Sinh
                      </h3>
                      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                        Phụ huynh yên tâm biết con đã tới trường an toàn và nộp đơn xin phép ngay trên điện thoại; học sinh tích lũy Chuỗi lửa thi đua mỗi ngày.
                      </p>
                    </div>
                    <ul className="space-y-2 pt-3 border-t border-slate-200/80 dark:border-white/[0.07] text-xs text-slate-700 dark:text-slate-300 font-medium">
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                        <span>Thẻ học sinh QR điện tử lưu sẵn ngoại tuyến</span>
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                        <span>Bảng vinh danh chuyên cần và thi đua tập thể lớp</span>
                      </li>
                    </ul>
                  </div>
                </div>
              </section>

              {/* 3. Clean Campus Footer */}
              <footer className="pt-6 pb-4 border-t border-slate-200/80 dark:border-white/[0.08] flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-500 dark:text-slate-400">
                <div className="flex items-center gap-2">
                  <GraduationCap className="w-4 h-4 text-[#1E40AF] dark:text-sky-400" />
                  <span className="font-semibold text-slate-700 dark:text-slate-300">EduSAMS STEM</span>
                  <span>— Hệ thống điểm danh AI &amp; quản trị nề nếp học đường</span>
                </div>
                <p>Bảo mật dữ liệu khuôn mặt &amp; phân tách độc lập theo từng trường học</p>
              </footer>
            </div>
          )}
        </main>

        {/* Trợ lý AI nổi — mọi tài khoản đã đăng nhập */}
        {isAuthenticated && (
          <Suspense fallback={null}>
            <AssistantWidget currentUser={user} />
          </Suspense>
        )}

        {/* Global Modals (Lazy-loaded on demand) */}
        <Suspense fallback={null}>
          {isSearchOpen && (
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
              onJoinedSuccess={(school, joinedUser) => {
                if (joinedUser) setSessionUser(joinedUser);
                refreshUser();
                setIsSearchOpen(false);
              }}
            />
          )}

          {isLoginOpen && (
            <LoginModal
              isOpen={isLoginOpen}
              onClose={() => setIsLoginOpen(false)}
              onLoginSuccess={(loggedUser) => {
                if (loggedUser) setSessionUser(loggedUser);
                refreshUser();
              }}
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
          )}

          {isForgotPasswordOpen && (
            <ForgotPasswordModal
              isOpen={isForgotPasswordOpen}
              onClose={() => setIsForgotPasswordOpen(false)}
              onSwitchToLogin={() => {
                setIsForgotPasswordOpen(false);
                setIsLoginOpen(true);
              }}
            />
          )}

          {isRegisterOpen && (
            <RegisterModal
              isOpen={isRegisterOpen}
              onClose={() => setIsRegisterOpen(false)}
              onRegisterSuccess={(newUser) => {
                if (newUser) setSessionUser(newUser);
                refreshUser();
                setIsRegisterOpen(false);
                setIsSearchOpen(true);
              }}
              onSwitchToLogin={() => {
                setIsRegisterOpen(false);
                setIsLoginOpen(true);
              }}
            />
          )}

          {isChangePasswordOpen && (
            <ChangePasswordModal
              isOpen={isChangePasswordOpen}
              onClose={() => setIsChangePasswordOpen(false)}
              user={user}
            />
          )}

          {isEditProfileOpen && (
            <EditProfileModal
              isOpen={isEditProfileOpen}
              onClose={() => setIsEditProfileOpen(false)}
              user={user}
              onUpdated={() => refreshUser()}
            />
          )}
        </Suspense>
      </div>
    </ErrorBoundary>
  );
}
