import React, { useState, useEffect } from 'react';
import { Search, MapPin, Users, X, Send, CheckCircle2, Building2 } from 'lucide-react';
import { schoolService } from '../../services/schoolService';
import { Button } from '../common/Button';

export function SchoolSearchModal({ isOpen, onClose, currentUser = {}, onJoinedSuccess, onOpenLogin, onOpenRegister }) {
  const [query, setQuery] = useState('');
  const [schools, setSchools] = useState([]);
  const [selectedSchool, setSelectedSchool] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [requestSent, setRequestSent] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');

  const isLoggedIn = !!localStorage.getItem('stem_auth_token');

  useEffect(() => {
    if (!isOpen) {
      setSelectedSchool(null);
      setRequestSent(false);
      setSuccessMsg('');
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const data = await schoolService.getSchools(query);
        setSchools(data || []);
      } catch {
        setSchools([]);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [query, isOpen]);

  const handleSendJoinRequest = async () => {
    if (!selectedSchool) return;
    if (!isLoggedIn) {
      if (onOpenRegister) {
        onClose();
        onOpenRegister();
      } else if (onOpenLogin) {
        onClose();
        onOpenLogin();
      } else {
        alert('Vui lòng đăng ký hoặc đăng nhập tài khoản trước khi tham gia trường.');
      }
      return;
    }

    setSubmitting(true);
    try {
      const res = await schoolService.sendJoinRequest(selectedSchool.id);
      setRequestSent(true);
      setSuccessMsg(`Đã gửi yêu cầu gia nhập ${selectedSchool.name} thành công! Đang chuyển vào không gian trường...`);

      if (res?.access_token) {
        localStorage.setItem('stem_auth_token', res.access_token);
      }
      localStorage.setItem('stem_school_id', selectedSchool.id);

      if (onJoinedSuccess) onJoinedSuccess(selectedSchool, res?.user);

      setTimeout(() => {
        if (['HEADMASTER', 'ADMIN', 'PLATFORM_ADMIN', 'TEACHER', 'INSPECTOR'].includes(currentUser?.role)) {
          window.location.href = `/app/index.html?school_id=${selectedSchool.id}`;
        } else {
          window.location.reload();
        }
      }, 1200);
    } catch (error) {
      alert(error.message || 'Lỗi gửi yêu cầu gia nhập.');
    } finally {
      setSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="bg-[#1a1d27] border border-white/10 w-full max-w-2xl rounded-2xl overflow-hidden shadow-2xl flex flex-col max-h-[90vh]">
        {/* Search Header */}
        <div className="p-4 border-b border-white/10 flex items-center justify-between gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 w-4 h-4" />
            <input
              type="text"
              className="w-full bg-[#0f1117] border border-white/10 rounded-xl pl-9 pr-4 py-2 text-sm text-gray-100 placeholder-gray-500 focus:outline-none focus:border-blue-500"
              placeholder="Tìm theo tên trường hoặc slug (ví dụ: thpt-chuyen-stem)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <button onClick={onClose} className="p-2 hover:bg-white/5 rounded-lg text-gray-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {successMsg && (
            <div className="p-3.5 rounded-xl bg-green-500/10 border border-green-500/30 text-green-300 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-green-400" />
              <span>{successMsg}</span>
            </div>
          )}

          {!isLoggedIn ? (
            <div className="p-3.5 rounded-xl bg-blue-500/10 border border-blue-500/20 text-xs text-blue-200 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2">
              <span>💡 Bạn cần có tài khoản trước khi gửi yêu cầu tham gia trường học.</span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => { onClose(); if (onOpenLogin) onOpenLogin(); }}
                  className="px-2.5 py-1 bg-white/10 hover:bg-white/20 rounded-lg text-white font-medium"
                >
                  Đăng Nhập
                </button>
                <button
                  type="button"
                  onClick={() => { onClose(); if (onOpenRegister) onOpenRegister(); }}
                  className="px-2.5 py-1 bg-blue-600 hover:bg-blue-500 rounded-lg text-white font-medium shadow-sm"
                >
                  Đăng Ký Tài Khoản
                </button>
              </div>
            </div>
          ) : !currentUser?.schoolId && !currentUser?.school_id ? (
            <div className="p-3 rounded-xl bg-purple-500/10 border border-purple-500/20 text-xs text-purple-300">
              👋 Xin chào <strong className="text-white">{currentUser.fullName || currentUser.username}</strong>! Hãy chọn trường học của bạn bên dưới và bấm <strong>Gửi yêu cầu tham gia</strong>.
            </div>
          ) : null}

          {!selectedSchool ? (
            <div className="space-y-3">
              <p className="text-xs uppercase font-semibold text-gray-400 tracking-wider">Danh sách trường học</p>
              {schools.length === 0 ? (
                <div className="py-12 text-center text-gray-500 text-sm">
                  Không tìm thấy trường học phù hợp.
                </div>
              ) : (
                schools.map((school) => (
                  <div
                    key={school.id}
                    onClick={() => setSelectedSchool(school)}
                    className="flex items-center gap-3 p-3 bg-white/5 hover:bg-white/10 border border-white/5 rounded-xl cursor-pointer transition"
                  >
                    <div className="w-12 h-12 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center font-bold text-blue-400">
                      {school.name.slice(0, 2).toUpperCase()}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="text-sm font-semibold text-white truncate">{school.name}</h4>
                      <p className="text-xs text-gray-400 flex items-center gap-1 mt-0.5">
                        <MapPin className="w-3.5 h-3.5 text-blue-400" /> {school.address || school.province_city || '—'}
                      </p>
                    </div>
                    <span className="text-xs font-medium text-blue-400 bg-blue-500/10 px-2.5 py-1 rounded-full border border-blue-500/20">
                      Xem hồ sơ →
                    </span>
                  </div>
                ))
              )}
            </div>
          ) : (
            /* School Profile Preview */
            <div className="space-y-4">
              <div className="relative h-36 rounded-xl overflow-hidden bg-gradient-to-r from-blue-900 to-purple-900">
                <button
                  onClick={() => setSelectedSchool(null)}
                  className="absolute top-3 left-3 bg-black/60 hover:bg-black/80 text-white text-xs px-2.5 py-1 rounded-md backdrop-blur-sm"
                >
                  ← Chọn trường khác
                </button>
              </div>

              <div className="flex items-start gap-4 -mt-10 px-4 relative z-10">
                <div className="w-20 h-20 rounded-2xl border-4 border-[#1a1d27] bg-gray-800 flex items-center justify-center font-bold text-xl text-blue-400 shadow-xl">
                  {selectedSchool.name.slice(0, 2).toUpperCase()}
                </div>
                <div className="pt-8">
                  <h3 className="text-lg font-bold text-white">{selectedSchool.name}</h3>
                  <p className="text-xs text-blue-400 font-medium flex items-center gap-1">
                    <Building2 className="w-3.5 h-3.5" /> Mã trường: @{selectedSchool.school_code || selectedSchool.slug}
                  </p>
                </div>
              </div>

              <div className="px-4 space-y-3">
                <div className="flex items-center gap-6 py-2 border-y border-white/5 text-xs text-gray-300">
                  <span className="flex items-center gap-1.5">
                    <Users className="w-4 h-4 text-green-400" /> {selectedSchool.student_count || 0} Thành viên
                  </span>
                  <span className="flex items-center gap-1.5">
                    <MapPin className="w-4 h-4 text-orange-400" /> {selectedSchool.province_city || '—'}
                  </span>
                </div>

                <p className="text-sm text-gray-300 leading-relaxed">
                  {selectedSchool.description || 'Hệ thống trường học trực thuộc nền tảng Điểm Danh STEM.'}
                </p>

                {currentUser.role && (
                  <div className="bg-blue-500/10 border border-blue-500/20 rounded-xl p-3 flex items-center justify-between text-xs">
                    <div>
                      <span className="text-gray-400">Vai trò:</span>{' '}
                      <span className="font-semibold text-blue-400 uppercase">{currentUser.role}</span>
                    </div>
                    <div>
                      <span className="text-gray-400">Mã định danh:</span>{' '}
                      <code className="bg-blue-500/20 text-blue-300 px-2 py-0.5 rounded font-mono font-bold">
                        {currentUser.memberCode || 'Tự động cấp'}
                      </code>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="p-4 border-t border-white/10 bg-[#14161f] flex items-center justify-end gap-3">
          <Button variant="ghost" onClick={onClose}>
            Đóng
          </Button>

          {selectedSchool && (
            <Button
              variant={requestSent ? 'success' : 'primary'}
              onClick={handleSendJoinRequest}
              disabled={submitting || requestSent}
            >
              {requestSent ? (
                <>
                  <CheckCircle2 className="w-4 h-4" /> Đã gửi yêu cầu
                </>
              ) : submitting ? (
                'Đang gửi...'
              ) : (
                <>
                  <Send className="w-4 h-4" /> Gửi yêu cầu tham gia
                </>
              )}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
