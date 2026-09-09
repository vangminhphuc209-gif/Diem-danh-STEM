import React from 'react';
import { NotificationBell } from '../notifications/NotificationBell';
import { Button } from '../common/Button';
import { GraduationCap, LogOut, LayoutDashboard } from 'lucide-react';

export function Navbar({ user, onOpenLogin, onOpenRegister, onOpenSearchSchool, onLogout }) {
  const hasSchool = !!(user?.schoolId || user?.school_id);

  return (
    <nav className="fixed top-0 left-0 right-0 h-16 bg-[#0f1117]/90 backdrop-blur-md border-b border-white/10 z-40 px-6 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400">
          <GraduationCap className="w-6 h-6" />
        </div>
        <div>
          <h1 className="text-base font-bold text-white tracking-wide">Điểm Danh STEM</h1>
          <p className="text-[10px] text-gray-400">School Micro-Social Platform</p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {user ? (
          <>
            {hasSchool ? (
              <>
                <a
                  href={`/app/index.html?school_id=${user.schoolId || user.school_id}`}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold shadow-md shadow-blue-500/20 transition"
                  title="Vào Dashboard Điểm Danh"
                >
                  <LayoutDashboard className="w-3.5 h-3.5" />
                  <span>Dashboard Điểm Danh ↗</span>
                </a>

                <Button variant="outline" size="sm" onClick={onOpenSearchSchool}>
                  🔍 Tìm Trường
                </Button>
              </>
            ) : (
              <button
                onClick={onOpenSearchSchool}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-amber-500 to-purple-600 hover:from-amber-400 hover:to-purple-500 text-white text-xs font-bold shadow-lg shadow-purple-500/20 transition animate-pulse"
              >
                🏫 Chọn Trường Học Của Bạn
              </button>
            )}

            <NotificationBell userRole={user.role} notifications={[]} />

            <div className="flex items-center gap-2 pl-2 border-l border-white/10">
              <div className="text-right hidden sm:block">
                <p className="text-xs font-semibold text-white">{user.fullName || user.full_name || user.username}</p>
                <span className="text-[10px] text-blue-400 uppercase font-mono font-bold">
                  {user.memberCode || user.user_code || user.student_code || user.role}
                </span>
              </div>
              <button 
                onClick={onLogout}
                className="p-2 text-gray-400 hover:text-red-400 rounded-lg hover:bg-white/5 transition"
                title="Đăng xuất"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </>
        ) : (
          <>
            <Button variant="ghost" size="sm" onClick={onOpenSearchSchool}>
              🔍 Khám Phá Trường
            </Button>
            <Button variant="outline" size="sm" onClick={onOpenLogin}>
              🔑 Đăng Nhập
            </Button>
            <Button variant="primary" size="sm" onClick={onOpenRegister}>
              📝 Đăng Ký
            </Button>
          </>
        )}
      </div>
    </nav>
  );
}
