import React, { useState } from 'react';
import { Modal } from '../../components/common/Modal';
import { Button } from '../../components/common/Button';
import { authService } from '../../services/authService';
import { User, Lock, Phone, GraduationCap, Users, ShieldAlert } from 'lucide-react';

export function RegisterModal({ isOpen, onClose, onRegisterSuccess, onSwitchToLogin }) {
  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [phone, setPhone] = useState('');
  const [role, setRole] = useState('STUDENT');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const roles = [
    { id: 'STUDENT', label: 'Học Sinh', icon: GraduationCap, desc: 'Điểm danh AI, xem thời khóa biểu, nộp đơn xin phép' },
    { id: 'TEACHER', label: 'Giáo Viên', icon: Users, desc: 'Quản lý điểm danh lớp, phê duyệt đơn, đăng bài' },
    { id: 'PARENT', label: 'Phụ Huynh', icon: User, desc: 'Theo dõi con em, nhận thông báo điểm danh tức thì' },
    { id: 'INSPECTOR', label: 'Giám Thị', icon: ShieldAlert, desc: 'Giám sát trật tự, đối chiếu camera toàn trường' },
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!fullName.trim() || !username.trim() || !password) {
      setError('Vui lòng điền đầy đủ họ tên, tên đăng nhập và mật khẩu.');
      return;
    }
    if (password.length < 6) {
      setError('Mật khẩu phải có ít nhất 6 ký tự.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Mật khẩu xác nhận không khớp.');
      return;
    }

    setLoading(true);
    setError('');
    try {
      const payload = {
        full_name: fullName.trim(),
        username: username.trim().toLowerCase(),
        phone: phone.trim() || null,
        role: role,
        password: password,
      };

      const res = await authService.register(payload);
      if (res.status === 'success') {
        if (res.access_token) {
          localStorage.setItem('stem_auth_token', res.access_token);
        }
        onClose();
        if (onRegisterSuccess) {
          onRegisterSuccess(res.user);
        }
      } else {
        setError(res.detail || res.message || 'Đăng ký không thành công.');
      }
    } catch (err) {
      setError(err.message || 'Lỗi máy chủ khi đăng ký tài khoản.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="📝 Đăng Ký Tài Khoản"
      subtitle="Tạo tài khoản người dùng cá nhân trước khi tham gia trường học"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
            {error}
          </div>
        )}

        {/* Full Name */}
        <div className="space-y-1">
          <label className="text-xs font-semibold text-gray-300">Họ và Tên</label>
          <input
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Ví dụ: Nguyễn Văn An"
            className="w-full bg-[#0f1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
            required
          />
        </div>

        {/* Username & Phone */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="space-y-1">
            <label className="text-xs font-semibold text-gray-300">Tên đăng nhập</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="nguyenvanan"
              className="w-full bg-[#0f1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
              required
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-semibold text-gray-300">Số điện thoại</label>
            <input
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="0912345678"
              className="w-full bg-[#0f1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>

        {/* Role Selection */}
        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-gray-300">Vai trò của bạn</label>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {roles.map((r) => {
              const Icon = r.icon;
              const isSelected = role === r.id;
              return (
                <button
                  type="button"
                  key={r.id}
                  onClick={() => setRole(r.id)}
                  className={`flex flex-col items-center justify-center p-2.5 rounded-xl border text-xs font-medium transition ${
                    isSelected
                      ? 'bg-blue-600/20 border-blue-500 text-blue-300 shadow-sm'
                      : 'bg-white/5 border-white/10 text-gray-400 hover:bg-white/10 hover:text-white'
                  }`}
                >
                  <Icon className="w-4 h-4 mb-1" />
                  <span>{r.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Password & Confirm */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="space-y-1">
            <label className="text-xs font-semibold text-gray-300">Mật khẩu</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Tối thiểu 6 ký tự"
              className="w-full bg-[#0f1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
              required
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-semibold text-gray-300">Xác nhận mật khẩu</label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Nhập lại mật khẩu"
              className="w-full bg-[#0f1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
              required
            />
          </div>
        </div>

        {/* Actions */}
        <div className="pt-2 flex justify-end gap-3">
          <Button type="button" variant="ghost" onClick={onClose}>Hủy</Button>
          <Button type="submit" loading={loading}>Đăng Ký & Tiếp Tục →</Button>
        </div>

        <p className="text-center text-xs text-gray-400 pt-1">
          Đã có tài khoản?{' '}
          <button
            type="button"
            onClick={onSwitchToLogin}
            className="text-blue-400 font-semibold hover:underline"
          >
            Đăng nhập ngay →
          </button>
        </p>
      </form>
    </Modal>
  );
}
