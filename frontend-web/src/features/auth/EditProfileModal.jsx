import React, { useState, useEffect } from 'react';
import { Modal } from '../../components/common/Modal';
import { Button } from '../../components/common/Button';
import { authService } from '../../services/authService';
import { CheckCircle2, Phone, Mail, User } from 'lucide-react';

export function EditProfileModal({ isOpen, onClose, user, onUpdated }) {
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setError('');
    setSuccess(false);
    setFullName(user?.fullName || user?.full_name || '');
    setPhone(user?.phone || '');
    setEmail(user?.email || '');

    let active = true;
    authService
      .getProfile()
      .then((res) => {
        if (!active || !res?.user) return;
        setFullName(res.user.full_name || '');
        setPhone(res.user.phone || '');
        setEmail(res.user.email || '');
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [isOpen, user]);

  const handleClose = () => {
    setError('');
    setSuccess(false);
    onClose();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess(false);

    const trimmedPhone = phone.trim();
    const trimmedEmail = email.trim();
    const trimmedName = fullName.trim();

    if (trimmedPhone && !/^(0|\+84)\d{8,10}$/.test(trimmedPhone.replace(/[\s\-.()]+/g, ''))) {
      setError('Số điện thoại không hợp lệ (ví dụ: 0912345678).');
      return;
    }
    if (trimmedEmail && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(trimmedEmail)) {
      setError('Địa chỉ Gmail/Email không hợp lệ.');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.updateProfile({
        full_name: trimmedName || undefined,
        phone: trimmedPhone,
        email: trimmedEmail,
      });
      if (res?.status === 'success') {
        setSuccess(true);
        if (onUpdated) onUpdated(res.user);
        setTimeout(() => {
          handleClose();
        }, 1400);
      } else {
        setError(res?.detail || res?.message || 'Cập nhật thông tin thất bại.');
      }
    } catch (err) {
      setError(err.message || 'Lỗi khi cập nhật thông tin cá nhân.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title="Thông Tin Cá Nhân"
      subtitle={`Cập nhật SĐT và Gmail/Email cho tài khoản ${user?.username || ''}`}
    >
      {success ? (
        <div className="py-6 text-center space-y-3">
          <div className="w-12 h-12 rounded-full bg-emerald-100 dark:bg-green-500/20 text-emerald-600 dark:text-green-400 flex items-center justify-center mx-auto">
            <CheckCircle2 className="w-7 h-7" />
          </div>
          <h4 className="text-base font-bold text-slate-900 dark:text-white">Cập Nhật Thành Công!</h4>
          <p className="text-xs text-slate-600 dark:text-slate-300">
            Thông tin cá nhân của bạn đã được lưu vào hệ thống.
          </p>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-red-500/10 border border-rose-200 dark:border-red-500/20 text-rose-700 dark:text-red-400 text-xs">
              {error}
            </div>
          )}

          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
              <User className="w-3.5 h-3.5 text-slate-400" />
              Họ và tên
            </label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Nhập họ và tên..."
              className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl px-3 py-2 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-blue-600 dark:focus:border-sky-400"
            />
          </div>

          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
              <Phone className="w-3.5 h-3.5 text-slate-400" />
              Số điện thoại (SĐT)
            </label>
            <input
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="Ví dụ: 0912345678"
              className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl px-3 py-2 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-blue-600 dark:focus:border-sky-400"
            />
          </div>

          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
              <Mail className="w-3.5 h-3.5 text-slate-400" />
              Gmail / Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Ví dụ: tenban@gmail.com"
              className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl px-3 py-2 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-blue-600 dark:focus:border-sky-400"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" size="sm" onClick={handleClose} disabled={loading}>
              Hủy
            </Button>
            <Button type="submit" variant="cta" size="sm" disabled={loading}>
              {loading ? 'Đang lưu...' : 'Lưu Thông Tin'}
            </Button>
          </div>
        </form>
      )}
    </Modal>
  );
}
