import React, { useState, useEffect, useRef } from 'react';
import { Bell, CheckSquare, UserCheck, Megaphone, Inbox, X } from 'lucide-react';
import { notifService } from '../../services/notifService';

// Hook để đóng dropdown khi click ra ngoài
function useClickOutside(ref, handler) {
  useEffect(() => {
    const listener = (e) => { if (!ref.current || ref.current.contains(e.target)) return; handler(e); };
    document.addEventListener('mousedown', listener);
    return () => document.removeEventListener('mousedown', listener);
  }, [ref, handler]);
}

export function NotificationBell({ userRole = 'STUDENT', notifications = [], onSelectCategory }) {
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState('ALL');
  const [items, setItems] = useState(notifications);
  const [shake, setShake] = useState(false);
  const wrapperRef = useRef(null);

  useClickOutside(wrapperRef, () => setIsOpen(false));

  useEffect(() => {
    notifService.getNotifications()
      .then((res) => { if (res?.data) setItems(res.data); })
      .catch(() => {});
  }, [userRole]);

  // Hiệu ứng rung nhẹ khi có thông báo mới
  useEffect(() => {
    if (items.some(n => !n.isRead)) {
      setShake(true);
      const t = setTimeout(() => setShake(false), 700);
      return () => clearTimeout(t);
    }
  }, [items.length]);

  const handleMarkAllRead = async () => {
    try {
      await notifService.markAllAsRead();
      setItems((prev) => prev.map((item) => ({ ...item, isRead: true })));
    } catch {}
  };

  const unreadCount = items.filter((n) => !n.isRead).length;

  const filterTabs = [
    { id: 'ALL', label: 'Tất cả' },
    ...(['SCHOOL_ADMIN','HEADMASTER','ADMIN','PLATFORM_ADMIN','INSPECTOR'].includes(userRole)
      ? [{ id: 'APPROVALS', label: 'Duyệt đơn', icon: UserCheck }] : []),
    ...(['STUDENT','PARENT'].includes(userRole)
      ? [{ id: 'ATTENDANCE', label: 'Điểm danh', icon: CheckSquare }] : []),
    ...(userRole === 'TEACHER'
      ? [{ id: 'CLASS_UPDATES', label: 'Báo cáo lớp', icon: Megaphone }] : []),
  ];

  const filteredNotifications = activeTab === 'ALL' ? items : items.filter((n) => n.category === activeTab);

  return (
    <div className="relative" ref={wrapperRef}>
      {/* Bell Button */}
      <button
        onClick={() => setIsOpen((o) => !o)}
        className={`relative p-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-gray-300 hover:text-white transition-all duration-200 ${shake ? 'animate-[wiggle_0.5s_ease-in-out]' : ''}`}
        aria-label="Thông báo"
      >
        <Bell className={`w-5 h-5 transition-transform ${shake ? 'rotate-12' : ''}`} />
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 bg-red-500 text-white text-[9px] font-extrabold min-w-[18px] h-[18px] px-0.5 rounded-full flex items-center justify-center border-2 border-[#0f1117]">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {/* Dropdown Panel */}
      {isOpen && (
        <div className="absolute right-0 mt-3 w-[calc(100vw-32px)] sm:w-96 max-w-sm bg-[#1a1d27]/95 backdrop-blur-xl border border-white/10 rounded-2xl shadow-2xl shadow-black/40 z-50 overflow-hidden animate-in slide-in-from-top-2 duration-200">
          {/* Header */}
          <div className="px-4 py-3 border-b border-white/10 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <h4 className="text-sm font-bold text-white">Thông Báo</h4>
              {unreadCount > 0 && (
                <span className="px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-400 text-[10px] font-bold border border-blue-500/20">
                  {unreadCount} mới
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              {unreadCount > 0 && (
                <button onClick={handleMarkAllRead} className="text-[11px] text-blue-400 font-medium hover:text-blue-300 transition cursor-pointer">
                  Đánh dấu đã đọc
                </button>
              )}
              <button onClick={() => setIsOpen(false)} className="p-1 rounded-lg text-gray-400 hover:text-white hover:bg-white/10 transition cursor-pointer" aria-label="Đóng thông báo">
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Filter Tabs */}
          {filterTabs.length > 1 && (
            <div className="flex bg-black/20 p-1.5 gap-1 border-b border-white/5">
              {filterTabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex-1 py-1.5 px-2 text-[11px] font-semibold rounded-lg transition cursor-pointer ${
                    activeTab === tab.id
                      ? 'bg-blue-600 text-white shadow'
                      : 'text-gray-300 hover:text-white hover:bg-white/5'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          )}

          {/* Items */}
          <div className="max-h-72 overflow-y-auto divide-y divide-white/5 overscroll-contain">
            {filteredNotifications.length === 0 ? (
              <div className="py-10 text-center text-gray-400 flex flex-col items-center gap-2">
                <Inbox className="w-7 h-7 stroke-[1.5] text-gray-500" />
                <p className="text-xs text-gray-300">Không có thông báo nào.</p>
              </div>
            ) : (
              filteredNotifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3.5 flex items-start gap-3 cursor-pointer hover:bg-white/5 transition ${!n.isRead ? 'bg-blue-500/5' : ''}`}
                  onClick={() => { if (onSelectCategory) onSelectCategory(n); setIsOpen(false); }}
                >
                  <div className={`w-2 h-2 rounded-full mt-2 shrink-0 ${!n.isRead ? 'bg-blue-500' : 'bg-gray-600'}`} />
                  <div className="flex-1 min-w-0">
                    <p className={`text-xs font-semibold ${!n.isRead ? 'text-white' : 'text-gray-300'}`}>{n.title}</p>
                    <p className="text-[11px] text-gray-400 mt-0.5 line-clamp-2 leading-relaxed">{n.content}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
