import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Bell, CheckSquare, UserCheck, Megaphone, Inbox, X, ChevronDown,
  ChevronUp, Clock, Check, ShieldAlert, AlertTriangle, RefreshCw, Loader2, AlertCircle
} from 'lucide-react';
import { notifService } from '../../services/notifService';

// Hook để đóng dropdown khi click ra ngoài
function useClickOutside(ref, handler) {
  useEffect(() => {
    const listener = (e) => { if (!ref.current || ref.current.contains(e.target)) return; handler(e); };
    document.addEventListener('mousedown', listener);
    return () => document.removeEventListener('mousedown', listener);
  }, [ref, handler]);
}

function parseNotifDate(dateStr) {
  if (!dateStr) return null;
  const raw = String(dateStr).trim();
  // Match "HH:MM DD/MM/YYYY" (e.g. "07:30 13/12/2026")
  const dmyMatch = raw.match(/^(\d{1,2}):(\d{2})\s+(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if (dmyMatch) {
    const [, hh, mm, dd, mo, yyyy] = dmyMatch;
    const parsed = new Date(Number(yyyy), Number(mo) - 1, Number(dd), Number(hh), Number(mm), 0);
    return Number.isNaN(parsed.getTime()) ? null : parsed;
  }
  // Match "YYYY-MM-DD HH:MM(:SS)" or ISO
  const normalized = /^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}/.test(raw) ? raw.replace(' ', 'T') : raw;
  const parsed = new Date(normalized);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function formatNotifTime(dateStr) {
  if (!dateStr) return '';
  try {
    const date = parseNotifDate(dateStr);
    if (!date) return String(dateStr);
    const now = new Date();
    const diffMs = now - date;
    const diffMin = Math.floor(diffMs / 60000);
    if (diffMin >= 0 && diffMin < 1) return 'Vừa xong';
    if (diffMin >= 1 && diffMin < 60) return `${diffMin} phút trước`;
    const hhmm = date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
    if (diffMs >= 0 && diffMs < 86400000 && now.getDate() === date.getDate()) {
      return `Hôm nay ${hhmm}`;
    }
    return `${hhmm} ${date.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' })}`;
  } catch {
    return String(dateStr);
  }
}

export function NotificationBell({ userRole = 'STUDENT', notifications = [], onSelectCategory }) {
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState('ALL');
  const [items, setItems] = useState(notifications);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [shake, setShake] = useState(false);
  const [expandedId, setExpandedId] = useState(null);
  const wrapperRef = useRef(null);
  const prevUnreadRef = useRef(0);

  useClickOutside(wrapperRef, () => setIsOpen(false));

  const fetchNotifications = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setLoading(true);
    setError('');
    try {
      const res = await notifService.getNotifications();
      if (Array.isArray(res?.data)) {
        setItems(res.data);
      }
    } catch (err) {
      if (!silent) {
        setError(err?.message || 'Không tải được thông báo.');
      }
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchNotifications();
    const timer = setInterval(() => {
      fetchNotifications({ silent: true });
    }, 45000);
    return () => clearInterval(timer);
  }, [userRole, fetchNotifications]);

  const unreadCount = items.filter((n) => !n.isRead).length;

  // Hiệu ứng rung nhẹ khi số thông báo chưa đọc tăng lên
  useEffect(() => {
    if (unreadCount > prevUnreadRef.current && unreadCount > 0) {
      setShake(true);
      const t = setTimeout(() => setShake(false), 700);
      prevUnreadRef.current = unreadCount;
      return () => clearTimeout(t);
    }
    prevUnreadRef.current = unreadCount;
  }, [unreadCount]);

  const handleMarkAllRead = async () => {
    try {
      await notifService.markAllAsRead();
      setItems((prev) => prev.map((item) => ({ ...item, isRead: true })));
    } catch (err) {
      setError(err?.message || 'Không thể đánh dấu đã đọc tất cả.');
    }
  };

  const handleNotificationClick = async (n) => {
    if (!n.isRead) {
      try {
        await notifService.markAsRead(n.id);
        setItems((prev) => prev.map((item) => item.id === n.id ? { ...item, isRead: true } : item));
      } catch {
        // non-blocking
      }
    }
    setExpandedId((prev) => (prev === n.id ? null : n.id));
    if (onSelectCategory) onSelectCategory(n);
  };

  const hasDiscipline = items.some((n) => n.category === 'DISCIPLINE');
  const hasAttendance = items.some((n) => n.category === 'ATTENDANCE');

  const filterTabs = [
    { id: 'ALL', label: 'Tất cả' },
    ...(['SCHOOL_ADMIN', 'HEADMASTER', 'VICE_PRINCIPAL', 'ADMIN', 'PLATFORM_ADMIN', 'INSPECTOR', 'TEACHER'].includes(userRole)
      ? [{ id: 'SECURITY', label: 'An ninh', icon: ShieldAlert }] : []),
    ...(['SCHOOL_ADMIN', 'HEADMASTER', 'VICE_PRINCIPAL', 'ADMIN', 'PLATFORM_ADMIN', 'INSPECTOR', 'TEACHER'].includes(userRole) || hasDiscipline
      ? [{ id: 'DISCIPLINE', label: 'Nề nếp', icon: AlertTriangle }] : []),
    ...(['SCHOOL_ADMIN', 'HEADMASTER', 'VICE_PRINCIPAL', 'ADMIN', 'PLATFORM_ADMIN', 'INSPECTOR'].includes(userRole)
      ? [{ id: 'APPROVALS', label: 'Duyệt đơn', icon: UserCheck }] : []),
    ...(['STUDENT', 'PARENT'].includes(userRole) || hasAttendance
      ? [{ id: 'ATTENDANCE', label: 'Điểm danh', icon: CheckSquare }] : []),
    ...(userRole === 'TEACHER'
      ? [{ id: 'CLASS_UPDATES', label: 'Báo cáo lớp', icon: Megaphone }] : []),
  ];

  useEffect(() => {
    if (!filterTabs.some((t) => t.id === activeTab)) {
      setActiveTab('ALL');
    }
  }, [userRole, items.length]);

  const filteredNotifications = activeTab === 'ALL' ? items : items.filter((n) => n.category === activeTab);

  return (
    <div className="relative" ref={wrapperRef}>
      {/* Mobile Backdrop khi mở tab thông báo */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-slate-950/50 dark:bg-black/60 backdrop-blur-sm sm:hidden z-40 animate-fadeIn"
          onClick={() => setIsOpen(false)}
        />
      )}

      {/* Bell Button */}
      <button
        type="button"
        onClick={() => {
          const next = !isOpen;
          setIsOpen(next);
          if (next) fetchNotifications({ silent: items.length > 0 });
        }}
        className={`relative w-10 h-10 rounded-xl flex items-center justify-center bg-slate-100/80 dark:bg-white/[0.05] hover:bg-slate-200/80 dark:hover:bg-white/[0.1] border border-slate-200/80 dark:border-white/[0.08] text-slate-600 dark:text-slate-300 hover:text-slate-950 dark:hover:text-white transition-all duration-200 min-h-0 ${shake ? 'animate-[wiggle_0.5s_ease-in-out]' : ''}`}
        aria-label="Thông báo"
        title="Thông báo hệ thống"
      >
        <Bell className={`w-4 h-4 transition-transform ${shake ? 'rotate-12' : ''}`} />
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 bg-rose-600 text-white text-[9px] font-extrabold min-w-[18px] h-[18px] px-1 rounded-full flex items-center justify-center border-2 border-white dark:border-[#0B0F19] shadow-sm">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {/* Dropdown Panel */}
      {isOpen && (
        <div className="fixed inset-x-3 top-16 sm:absolute sm:inset-x-auto sm:top-full sm:right-0 sm:mt-2.5 sm:w-96 sm:max-w-sm bg-white/95 dark:bg-[#111827]/95 backdrop-blur-2xl border border-slate-200 dark:border-white/10 rounded-2xl shadow-2xl shadow-slate-900/20 dark:shadow-black/60 z-50 overflow-hidden flex flex-col max-h-[82vh] sm:max-h-[560px] animate-fadeIn">
          {/* Header */}
          <div className="px-4 py-3 border-b border-slate-200/80 dark:border-white/10 flex items-center justify-between bg-slate-50/90 dark:bg-black/25 shrink-0">
            <div className="flex items-center gap-2">
              <h4 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                <span>Thông Báo</span>
              </h4>
              {unreadCount > 0 && (
                <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 dark:bg-blue-500/20 dark:text-blue-400 dark:border-blue-500/30 text-[10px] font-bold">
                  {unreadCount} mới
                </span>
              )}
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => fetchNotifications()}
                disabled={loading}
                className="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition cursor-pointer min-h-0"
                aria-label="Làm mới thông báo"
                title="Làm mới"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              </button>
              {unreadCount > 0 && (
                <button
                  type="button"
                  onClick={handleMarkAllRead}
                  className="text-[11px] text-blue-700 dark:text-sky-400 font-semibold hover:bg-blue-100 dark:hover:bg-blue-500/20 transition flex items-center gap-1 cursor-pointer bg-blue-50 dark:bg-blue-500/10 px-2 py-1 rounded-lg min-h-0"
                  title="Đánh dấu tất cả đã đọc"
                >
                  <Check className="w-3 h-3" />
                  <span>Đã đọc hết</span>
                </button>
              )}
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-white/10 transition cursor-pointer min-h-0"
                aria-label="Đóng thông báo"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Filter Tabs */}
          {filterTabs.length > 1 && (
            <div className="flex bg-slate-100/70 dark:bg-black/40 px-2 py-1.5 gap-1.5 border-b border-slate-200/80 dark:border-white/5 overflow-x-auto scrollbar-none scroll-smooth shrink-0">
              {filterTabs.map((tab) => {
                const TabIcon = tab.icon;
                const active = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id)}
                    className={`flex items-center gap-1.5 py-1.5 px-3 text-[11px] font-semibold rounded-lg transition shrink-0 whitespace-nowrap cursor-pointer min-h-0 ${
                      active
                        ? 'bg-blue-600 text-white shadow-sm shadow-blue-500/20'
                        : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-white dark:hover:bg-white/5'
                    }`}
                  >
                    {TabIcon && <TabIcon className="w-3 h-3 shrink-0" />}
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>
          )}

          {/* Error Banner */}
          {error && (
            <div className="mx-3 mt-3 p-2.5 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 min-w-0">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate">{error}</span>
              </div>
              <button
                type="button"
                onClick={() => fetchNotifications()}
                className="px-2 py-0.5 rounded-md bg-rose-600 hover:bg-rose-700 text-white text-[11px] font-semibold shrink-0 min-h-0"
              >
                Thử lại
              </button>
            </div>
          )}

          {/* Items List */}
          <div className="flex-1 overflow-y-auto divide-y divide-slate-200/70 dark:divide-white/5 overscroll-contain">
            {loading && items.length === 0 ? (
              <div className="py-12 text-center text-slate-500 dark:text-slate-400 flex flex-col items-center gap-2">
                <Loader2 className="w-6 h-6 animate-spin text-blue-600 dark:text-sky-400" />
                <p className="text-xs">Đang tải thông báo...</p>
              </div>
            ) : filteredNotifications.length === 0 ? (
              <div className="py-12 text-center text-slate-500 dark:text-slate-400 flex flex-col items-center gap-2.5">
                <div className="w-12 h-12 rounded-2xl bg-slate-100 dark:bg-white/[0.03] border border-slate-200 dark:border-white/5 flex items-center justify-center">
                  <Inbox className="w-6 h-6 text-slate-400 dark:text-slate-500" />
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300">Không có thông báo nào trong mục này.</p>
              </div>
            ) : (
              filteredNotifications.map((n) => {
                const isExpanded = expandedId === n.id;
                const timeText = formatNotifTime(n.createdAt || n.created_at);
                const isLong = (n.content && n.content.length > 70);

                return (
                  <div
                    key={n.id}
                    className={`p-3.5 flex items-start gap-3 cursor-pointer hover:bg-slate-50 dark:hover:bg-white/[0.04] transition-colors ${!n.isRead ? 'bg-blue-50/70 dark:bg-blue-500/[0.07]' : ''}`}
                    onClick={() => handleNotificationClick(n)}
                  >
                    {/* Unread indicator dot */}
                    <div className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${!n.isRead ? 'bg-blue-600 dark:bg-blue-500 shadow-sm shadow-blue-500' : 'bg-slate-300 dark:bg-slate-600/60'}`} />

                    {/* Content area */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <p className={`text-xs font-semibold leading-snug break-words ${!n.isRead ? 'text-slate-900 dark:text-white' : 'text-slate-600 dark:text-slate-300'}`}>
                          {n.title}
                        </p>
                        {timeText && (
                          <span className="text-[10px] text-slate-500 dark:text-slate-400 font-mono shrink-0 flex items-center gap-0.5">
                            <Clock className="w-2.5 h-2.5" />
                            {timeText}
                          </span>
                        )}
                      </div>

                      <p className={`text-[11.5px] mt-1 leading-relaxed break-words whitespace-pre-line ${
                        isExpanded ? 'text-slate-800 dark:text-slate-200' : 'text-slate-600 dark:text-slate-400 line-clamp-2'
                      }`}>
                        {n.content}
                      </p>

                      {n.proof_image_url && (
                        <div className="mt-2">
                          <a
                            href={n.proof_image_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            onClick={(e) => e.stopPropagation()}
                            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-rose-50 dark:bg-red-500/15 border border-rose-200 dark:border-red-500/30 text-rose-700 dark:text-red-400 hover:bg-rose-100 dark:hover:bg-red-500/25 text-[11px] font-semibold transition cursor-pointer"
                          >
                            <span>📷 Xem ảnh chụp đối tượng</span>
                          </a>
                        </div>
                      )}

                      {isLong && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setExpandedId(isExpanded ? null : n.id);
                          }}
                          className="mt-1.5 text-[10.5px] font-semibold text-blue-600 dark:text-sky-400 hover:underline inline-flex items-center gap-1 cursor-pointer min-h-0"
                        >
                          <span>{isExpanded ? 'Thu gọn nội dung' : 'Xem toàn bộ nội dung'}</span>
                          {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                        </button>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
