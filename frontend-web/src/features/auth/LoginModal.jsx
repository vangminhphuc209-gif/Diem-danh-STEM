import React, { useState } from 'react';
import { Modal } from '../../components/common/Modal';
import { Button } from '../../components/common/Button';
import { authService } from '../../services/authService';

export function LoginModal({ isOpen, onClose, onLoginSuccess, onSwitchToRegister, onNeedJoinSchool }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!username.trim() || !password) {
      setError('Vui lòng nhập tài khoản và mật khẩu.');
      return;
    }

    setLoading(true);
    setError('');
    try {
      // Đăng nhập tài khoản bình thường (không cần chọn trường)
      const res = await authService.login(null, username.trim(), password);
      if (res.status === 'success') {
        localStorage.setItem('stem_auth_token', res.access_token);
        if (res.refresh_token) {
          localStorage.setItem('stem_refresh_token', res.refresh_token);
        }

        const userSchoolId = res.user?.school_id;

        onClose();
        if (onLoginSuccess) onLoginSuccess(res.user);

        if (userSchoolId) {
          // Người dùng đã thuộc về một trường -> tự động vào trường đó
          localStorage.setItem('stem_school_id', userSchoolId);

          if (['HEADMASTER', 'ADMIN', 'PLATFORM_ADMIN', 'TEACHER', 'INSPECTOR'].includes(res.user?.role)) {
            window.location.href = `/app/index.html?school_id=${userSchoolId}`;
          } else {
            window.location.reload();
          }
        } else {
          // Người dùng chưa tham gia trường nào -> mở modal tham gia trường
          localStorage.removeItem('stem_school_id');
          if (onNeedJoinSchool) {
            onNeedJoinSchool(res.user);
          } else {
            window.location.reload();
          }
        }
      } else {
        setError(res.detail || res.message || 'Sai thông tin đăng nhập.');
      }
    } catch (err) {
      setError(err.message || 'Lỗi kết nối đến máy chủ.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="🔑 Đăng Nhập" subtitle="Đăng nhập tài khoản cá nhân của bạn">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
            {error}
          </div>
        )}

        <div className="space-y-1">
          <label className="text-xs font-semibold text-gray-300">Tên đăng nhập / Số điện thoại</label>
          <input
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="nguyenvana hoặc 0901xxxxxx"
            className="w-full bg-[#0f1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
            required
          />
        </div>

        <div className="space-y-1">
          <label className="text-xs font-semibold text-gray-300">Mật khẩu</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="••••••••"
            className="w-full bg-[#0f1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
            required
          />
        </div>

        <div className="pt-2 flex justify-end gap-3">
          <Button type="button" variant="ghost" onClick={onClose}>Hủy</Button>
          <Button type="submit" loading={loading}>Đăng Nhập →</Button>
        </div>

        <p className="text-center text-xs text-gray-400 pt-2">
          Chưa có tài khoản?{' '}
          <button
            type="button"
            onClick={onSwitchToRegister}
            className="text-blue-400 font-semibold hover:underline"
          >
            Đăng ký ngay →
          </button>
        </p>
      </form>
    </Modal>
  );
}
