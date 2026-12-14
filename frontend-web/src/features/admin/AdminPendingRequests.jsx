import React, { useState, useEffect, useCallback } from 'react';
import { Check, X, UserCheck, Phone, Mail, Clock, AlertCircle, RefreshCw, Loader2 } from 'lucide-react';
import { schoolService } from '../../services/schoolService';
import { Button } from '../../components/common/Button';

export function AdminPendingRequests({ schoolId }) {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchRequests = useCallback(async () => {
    if (!schoolId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await schoolService.getPendingRequests(schoolId);
      setRequests(res?.data || []);
    } catch (err) {
      setError(err?.message || 'Không tải được danh sách chờ duyệt.');
      setRequests([]);
    } finally {
      setLoading(false);
    }
  }, [schoolId]);

  useEffect(() => {
    fetchRequests();
  }, [fetchRequests]);

  const handleAction = async (requestId, action) => {
    const confirmMsg = action === 'approve'
      ? 'Bạn có chắc chắn muốn phê duyệt thành viên này?'
      : 'Bạn có chắc chắn muốn từ chối yêu cầu này?';
    if (!window.confirm(confirmMsg)) return;

    try {
      await schoolService.handleRequestAction(requestId, action);
      setRequests((prev) => prev.filter((r) => r.id !== requestId));
    } catch (err) {
      alert(err.message || 'Lỗi xử lý yêu cầu.');
    }
  };

  return (
    <div className="bento-card rounded-2xl p-6 shadow-xl space-y-4">
      <div className="flex items-center justify-between gap-3 border-b border-slate-200/80 dark:border-white/10 pb-4 flex-wrap">
        <div className="flex items-center gap-2">
          <UserCheck className="w-5 h-5 text-purple-600 dark:text-purple-400" />
          <h3 className="font-bold text-slate-900 dark:text-white text-base">Danh Sách Chờ Duyệt Thành Viên</h3>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={fetchRequests}
            disabled={loading}
            className="p-2 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-slate-600 dark:text-gray-300 transition min-h-0"
            title="Làm mới"
            aria-label="Làm mới"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
          <span className="text-xs bg-purple-50 dark:bg-purple-500/20 text-purple-700 dark:text-purple-300 font-bold px-2.5 py-1 rounded-full border border-purple-200 dark:border-purple-500/30">
            {requests.length} yêu cầu
          </span>
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center justify-between gap-2">
          <span className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </span>
          <button
            type="button"
            onClick={fetchRequests}
            className="px-3 py-1 rounded-lg bg-rose-600 hover:bg-rose-700 text-white font-semibold shrink-0 min-h-0"
          >
            Thử lại
          </button>
        </div>
      )}

      <div className="space-y-3">
        {loading ? (
          <div className="py-8 text-center text-slate-500 dark:text-gray-300 text-sm flex flex-col items-center gap-2">
            <Loader2 className="w-6 h-6 animate-spin text-purple-600 dark:text-purple-400" />
            <span>Đang tải danh sách...</span>
          </div>
        ) : requests.length === 0 ? (
          <div className="py-8 text-center text-slate-500 dark:text-gray-300 text-sm">
            Hiện không có đơn xin gia nhập nào đang chờ xét duyệt.
          </div>
        ) : (
          requests.map((item) => (
            <div
              key={item.id}
              className="bg-slate-50/90 dark:bg-white/5 border border-slate-200/80 dark:border-white/10 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 transition hover:bg-slate-100/80 dark:hover:bg-white/[0.07]"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <h4 className="font-semibold text-slate-900 dark:text-white text-sm">{item.user?.fullName}</h4>
                  <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-purple-100 dark:bg-purple-500/20 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-500/30">
                    {item.user?.role}
                  </span>
                  <span className="text-xs text-slate-500 dark:text-gray-400 font-mono">(@{item.user?.username})</span>
                </div>
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600 dark:text-gray-300">
                  <span>Mã định danh: <code className="text-blue-700 dark:text-blue-400 font-mono font-semibold">{item.user?.memberCode}</code></span>
                  {item.user?.phone && (
                    <span className="flex items-center gap-1">
                      <Phone className="w-3 h-3 text-slate-400 dark:text-gray-400" />
                      {item.user.phone}
                    </span>
                  )}
                  {item.user?.email && (
                    <span className="flex items-center gap-1">
                      <Mail className="w-3 h-3 text-slate-400 dark:text-gray-400" />
                      {item.user.email}
                    </span>
                  )}
                  {item.createdAt && (
                    <span className="flex items-center gap-1 text-slate-500 dark:text-gray-400">
                      <Clock className="w-3 h-3" />
                      {new Date(item.createdAt).toLocaleString('vi-VN')}
                    </span>
                  )}
                </div>
              </div>

              {/* 1-Click Approve & 1-Click Reject */}
              <div className="flex items-center gap-2">
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => handleAction(item.id, 'reject')}
                  className="cursor-pointer transition"
                >
                  <X className="w-3.5 h-3.5" /> Từ chối
                </Button>
                <Button
                  variant="success"
                  size="sm"
                  onClick={() => handleAction(item.id, 'approve')}
                  className="cursor-pointer transition"
                >
                  <Check className="w-3.5 h-3.5" /> Chấp thuận
                </Button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
