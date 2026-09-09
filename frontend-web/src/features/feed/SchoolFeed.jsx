import React, { useState } from 'react';
import { useRoleAccess } from '../../hooks/useRoleAccess';
import { AdminPendingRequests } from '../admin/AdminPendingRequests';
import { MessageSquare, Heart, Share2, Award, Calendar } from 'lucide-react';
import { Button } from '../../components/common/Button';

export function SchoolFeed({ currentUser, onOpenSearchSchool }) {
  const { tabs } = useRoleAccess(currentUser?.role || 'STUDENT');
  const [activeTab, setActiveTab] = useState(tabs[0]?.id || 'feed');
  const hasSchool = !!(currentUser?.school_id || currentUser?.schoolId);

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-6">
      {/* Onboarding Banner if user has not joined any school yet */}
      {!hasSchool && (
        <div className="p-6 bg-gradient-to-r from-blue-900/40 via-purple-900/30 to-indigo-900/40 border border-blue-500/30 rounded-2xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 shadow-xl">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-500/20 text-blue-300 text-xs font-semibold">
              ✨ Bước tiếp theo
            </div>
            <h3 className="text-base font-bold text-white">Bạn chưa tham gia trường học nào</h3>
            <p className="text-xs text-gray-300 max-w-lg">
              Hãy tìm kiếm và chọn ngôi trường của bạn để xem bảng tin học đường, thời khóa biểu và đồng bộ điểm danh AI Camera.
            </p>
          </div>
          <Button onClick={onOpenSearchSchool} className="whitespace-nowrap shadow-lg shadow-blue-500/20">
            🏫 Tìm & Tham Gia Trường →
          </Button>
        </div>
      )}
      {/* Role Navigation Bar (Dynamic Tab Rendering) */}
      <div className="flex gap-2 overflow-x-auto pb-2 border-b border-white/10 scrollbar-none">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold transition whitespace-nowrap ${
                isActive
                  ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/25'
                  : 'bg-white/5 hover:bg-white/10 text-gray-400 hover:text-white'
              }`}
            >
              {Icon && <Icon className="w-4 h-4" />}
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Content Display */}
      {activeTab === 'approvals' && (
        <AdminPendingRequests schoolId={currentUser?.school_id || currentUser?.schoolId} />
      )}

      {activeTab === 'feed' && (
        <div className="space-y-6">
          {/* Create Post Box */}
          {['TEACHER', 'SCHOOL_ADMIN', 'HEADMASTER', 'ADMIN'].includes(currentUser?.role) && (
            <div className="bg-[#1a1d27] border border-white/10 rounded-2xl p-4 space-y-3">
              <textarea
                className="w-full bg-[#0f1117] border border-white/10 rounded-xl p-3 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 resize-none h-24"
                placeholder="Đăng thông báo chính thức hoặc chia sẻ tin tức mới..."
              />
              <div className="flex justify-between items-center pt-2">
                <span className="text-xs text-purple-400 font-medium">📢 Đăng với tư cách {currentUser?.role}</span>
                <Button size="sm">Đăng Tin</Button>
              </div>
            </div>
          )}

          {/* Sample Feed Post */}
          <div className="bg-[#1a1d27] border border-white/10 rounded-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-purple-500/20 text-purple-300 font-bold flex items-center justify-center">
                  HT
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white">Ban Giám Hiệu</h4>
                  <p className="text-xs text-gray-400">2 giờ trước · Toàn trường</p>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full text-[10px] font-bold bg-blue-500/10 text-blue-400 border border-blue-500/20">
                Thông Báo Chung
              </span>
            </div>

            <p className="text-sm text-gray-200 leading-relaxed">
              Chào mừng quý thầy cô, phụ huynh và các em học sinh tham gia nền tảng số hóa học đường. Hệ thống AI Camera điểm danh khuôn mặt tại cổng trường đã kích hoạt thành công.
            </p>

            <div className="flex items-center gap-6 pt-4 border-t border-white/10 text-xs text-gray-400">
              <button className="flex items-center gap-1.5 hover:text-red-400 transition">
                <Heart className="w-4 h-4" /> 42 Yêu thích
              </button>
              <button className="flex items-center gap-1.5 hover:text-blue-400 transition">
                <MessageSquare className="w-4 h-4" /> 8 Thảo luận
              </button>
              <button className="flex items-center gap-1.5 hover:text-gray-200 transition ml-auto">
                <Share2 className="w-4 h-4" /> Chia sẻ
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'attendance_history' && (
        <div className="bg-[#1a1d27] border border-white/10 rounded-2xl p-8 text-center text-gray-400 space-y-4 shadow-xl">
          <Calendar className="w-10 h-10 text-blue-400 mx-auto" />
          <div>
            <h4 className="text-white text-base font-bold">Lịch Sử Điểm Danh Cá Nhân</h4>
            <p className="text-xs text-gray-400 mt-1">Dữ liệu ghi nhận từ camera AI tại cổng trường cập nhật thời gian thực.</p>
          </div>
          <div>
            <a
              href={`/app/index.html?school_id=${currentUser?.school_id || currentUser?.schoolId || 1}`}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold transition shadow-md"
            >
              Xem Chi Tiết Lịch Sử & Thẻ QR ↗
            </a>
          </div>
        </div>
      )}

      {activeTab === 'child_attendance' && (
        <div className="bg-[#1a1d27] border border-white/10 rounded-2xl p-8 text-center text-gray-400 space-y-4 shadow-xl">
          <Calendar className="w-10 h-10 text-green-400 mx-auto" />
          <div>
            <h4 className="text-white text-base font-bold">Nhật Ký Điểm Danh Của Con</h4>
            <p className="text-xs text-gray-400 mt-1">Thông báo tự động gửi qua Zalo / Push khi con bước qua cổng trường.</p>
          </div>
          <div>
            <a
              href={`/app/index.html?school_id=${currentUser?.school_id || currentUser?.schoolId || 1}`}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-green-600 hover:bg-green-500 text-white text-xs font-bold transition shadow-md"
            >
              Xem Nhật Ký Điểm Danh Của Con ↗
            </a>
          </div>
        </div>
      )}

      {/* Fallback cho các Tab nghiệp vụ khác */}
      {!['approvals', 'feed', 'attendance_history', 'child_attendance'].includes(activeTab) && (
        <div className="bg-[#1a1d27] border border-white/10 rounded-2xl p-8 text-center space-y-4 shadow-xl">
          <div className="w-12 h-12 rounded-2xl bg-blue-500/10 border border-blue-500/20 text-blue-400 flex items-center justify-center mx-auto">
            <Calendar className="w-6 h-6" />
          </div>
          <div className="space-y-1">
            <h4 className="text-white text-base font-bold">
              Phân Hệ Nghiệp Vụ: {tabs.find((t) => t.id === activeTab)?.label || activeTab}
            </h4>
            <p className="text-gray-400 text-xs max-w-md mx-auto">
              Tính năng này được vận hành trực quan và quản lý đầy đủ trên trang Dashboard Chuyên Sâu theo phân quyền của bạn.
            </p>
          </div>
          <div className="pt-2">
            <a
              href={`/app/index.html?school_id=${currentUser?.school_id || currentUser?.schoolId || 1}`}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold shadow-lg shadow-blue-500/25 transition"
            >
              Mở Trên Dashboard Điểm Danh ↗
            </a>
          </div>
        </div>
      )}
    </div>
  );
}
