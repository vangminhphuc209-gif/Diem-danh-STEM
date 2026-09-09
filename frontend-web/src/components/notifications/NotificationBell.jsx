import React, { useState, useMemo, useEffect } from 'react';
import { Bell, CheckSquare, UserCheck, Megaphone, Inbox } from 'lucide-react';
import { notifService } from '../../services/notifService';

export function NotificationBell({ userRole = 'STUDENT', notifications = [], onSelectCategory }) {
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState('ALL');
  const [items, setItems] = useState(notifications);

  useEffect(() => {
    if (notifications && notifications.length > 0) {
      setItems(notifications);
    } else {
      notifService.getNotifications()
        .then((res) => {
          if (res?.data) setItems(res.data);
        })
        .catch(() => {});
    }
  }, [notifications]);

  const handleMarkAllRead = async () => {
    try {
      await notifService.markAllAsRead();
      setItems((prev) => prev.map((item) => ({ ...item, isRead: true })));
    } catch {}
  };

  const unreadCount = useMemo(() => {
    return items.filter((n) => !n.isRead).length;
  }, [items]);

  const filterTabs = useMemo(() => {
    const baseTabs = [{ id: 'ALL', label: 'Tất cả' }];
    if (['SCHOOL_ADMIN', 'HEADMASTER', 'ADMIN', 'PLATFORM_ADMIN', 'INSPECTOR'].includes(userRole)) {
      baseTabs.push({ id: 'APPROVALS', label: 'Duyệt đơn', icon: UserCheck });
    }
    if (['STUDENT', 'PARENT'].includes(userRole)) {
      baseTabs.push({ id: 'ATTENDANCE', label: 'Điểm danh AI', icon: CheckSquare });
    }
    if (userRole === 'TEACHER') {
      baseTabs.push({ id: 'CLASS_UPDATES', label: 'Báo cáo lớp', icon: Megaphone });
    }
    return baseTabs;
  }, [userRole]);

  const filteredNotifications = useMemo(() => {
    if (activeTab === 'ALL') return items;
    return items.filter((n) => n.category === activeTab);
  }, [items, activeTab]);

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="relative p-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-gray-300 hover:text-white transition"
      >
        <Bell className="w-5 h-5" />
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 bg-red-500 text-white text-[10px] font-extrabold w-5 h-5 rounded-full flex items-center justify-center border-2 border-[#0f1117] animate-pulse">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-[#1a1d27] border border-white/10 rounded-2xl shadow-2xl z-50 overflow-hidden">
          <div className="p-3.5 border-b border-white/10 flex items-center justify-between">
            <h4 className="text-sm font-bold text-white">Thông Báo</h4>
            <span 
              onClick={handleMarkAllRead}
              className="text-[11px] text-blue-400 font-medium cursor-pointer hover:underline"
            >
              Đánh dấu đã đọc
            </span>
          </div>

          <div className="flex border-b border-white/5 bg-[#14161f] p-1.5 gap-1">
            {filterTabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex-1 py-1.5 px-2 text-xs font-semibold rounded-lg transition text-center ${
                  activeTab === tab.id
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-gray-400 hover:text-white hover:bg-white/5'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="max-h-80 overflow-y-auto divide-y divide-white/5">
            {filteredNotifications.length === 0 ? (
              <div className="py-10 text-center text-gray-500 text-xs flex flex-col items-center gap-2">
                <Inbox className="w-6 h-6 stroke-[1.5]" />
                Không có thông báo nào trong mục này.
              </div>
            ) : (
              filteredNotifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3 text-left hover:bg-white/5 transition flex items-start gap-3 cursor-pointer ${
                    !n.isRead ? 'bg-blue-500/5' : ''
                  }`}
                  onClick={() => {
                    if (onSelectCategory) onSelectCategory(n);
                    setIsOpen(false);
                  }}
                >
                  <div className="w-2 h-2 rounded-full bg-blue-500 mt-1.5 shrink-0" />
                  <div className="flex-1">
                    <p className="text-xs font-semibold text-white">{n.title}</p>
                    <p className="text-[11px] text-gray-400 mt-0.5 line-clamp-2">{n.content}</p>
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
