import React, { useState, useEffect, useRef } from 'react';
import { Modal } from '../../components/common/Modal';
import { Button } from '../../components/common/Button';
import { authService } from '../../services/authService';
import { Eye, EyeOff, AlertCircle, CheckCircle2, Lock, User } from 'lucide-react';

export function LoginModal({ isOpen, onClose, onLoginSuccess, onSwitchToRegister, onNeedJoinSchool, onForgotPassword }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});
  const [generalError, setGeneralError] = useState('');
  const [successToast, setSuccessToast] = useState('');
  const [pendingApproval, setPendingApproval] = useState('');
  // Đồng ý chia sẻ thông tin: null = chưa chọn, 'yes' = đồng ý, 'no' = không đồng ý
  const [consent, setConsent] = useState(null);

  const usernameInputRef = useRef(null);

  // 1. Tự động focus vào ô đầu tiên khi mở modal
  useEffect(() => {
    if (isOpen) {
      setUsername('');
      setPassword('');
      setShowPassword(false);
      setErrors({});
      setGeneralError('');
      setSuccessToast('');
      setPendingApproval('');
      setConsent(null);
      const timer = setTimeout(() => {
        usernameInputRef.current?.focus();
      }, 80);
      return () => clearTimeout(timer);
    }
  }, [isOpen]);

  const validate = () => {
    const newErrors = {};
    if (!username.trim()) {
      newErrors.username = 'Vui lòng nhập tên đăng nhập hoặc số điện thoại.';
    }
    if (!password) {
      newErrors.password = 'Vui lòng nhập mật khẩu tài khoản.';
    }
    if (consent !== 'yes') {
      newErrors.consent = consent === 'no'
        ? 'Bạn đã chọn không đồng ý chia sẻ thông tin nên không thể gia nhập hệ thống.'
        : 'Vui lòng chọn "Đồng ý" chia sẻ thông tin để tiếp tục.';
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setGeneralError('');
    setPendingApproval('');
    if (!validate()) return;

    setLoading(true);
    try {
      const res = await authService.login(null, username.trim(), password);
      if (res.status === 'success') {
        localStorage.setItem('stem_auth_token', res.access_token);
        if (res.refresh_token) {
          localStorage.setItem('stem_refresh_token', res.refresh_token);
        }

        // 3. Thông báo Toast thành công xanh lá trước khi đóng modal
        setSuccessToast('Đăng nhập thành công! Đang chuyển hướng...');

        setTimeout(() => {
          const userSchoolId = res.user?.school_id;
          onClose();
          if (onLoginSuccess) onLoginSuccess(res.user);

          if (userSchoolId) {
            localStorage.setItem('stem_school_id', userSchoolId);
            if (['HEADMASTER', 'VICE_PRINCIPAL', 'ADMIN', 'PLATFORM_ADMIN', 'TEACHER', 'INSPECTOR'].includes(res.user?.role)) {
              window.location.href = `/app/index.html?school_id=${userSchoolId}`;
            } else {
              window.location.reload();
            }
          } else {
            localStorage.removeItem('stem_school_id');
            if (onNeedJoinSchool) {
              onNeedJoinSchool(res.user);
            } else {
              window.location.reload();
            }
          }
        }, 800);
      } else {
        setGeneralError(res.detail || res.message || 'Tên đăng nhập hoặc mật khẩu không chính xác.');
      }
    } catch (err) {
      if (err.status === 403 && err.data?.detail?.code === 'PENDING_LOGIN_APPROVAL') {
        setPendingApproval(err.data.detail.message || 'Tài khoản đang chờ Giáo viên chủ nhiệm hoặc Ban Giám Hiệu duyệt.');
        return;
      }
      setGeneralError(err.message || 'Lỗi kết nối đến máy chủ. Vui lòng thử lại sau.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Đăng Nhập" subtitle="Đăng nhập tài khoản cá nhân của bạn">
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        {/* Toast thành công */}
        {successToast && (
          <div className="p-3.5 rounded-xl bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-200 dark:border-emerald-500/30 text-emerald-700 dark:text-emerald-300 text-xs flex items-center gap-2.5 animate-fadeIn">
            <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
            <span className="font-semibold">{successToast}</span>
          </div>
        )}

        {/* Chờ GVCN / BGH duyệt lần đăng nhập đầu tiên */}
        {pendingApproval && (
          <div role="status" className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-500/10 border border-amber-200 dark:border-amber-500/30 text-amber-800 dark:text-amber-200 text-xs flex items-start gap-2.5">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" />
            <div>
              <p className="font-bold mb-0.5">Đang chờ duyệt</p>
              <p>{pendingApproval}</p>
            </div>
          </div>
        )}

        {/* Lỗi tổng quát từ máy chủ */}
        {generalError && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-600 dark:text-rose-400" />
            <span>{generalError}</span>
          </div>
        )}

        {/* 1. Trường Tên đăng nhập */}
        <div className="space-y-1.5">
          <label htmlFor="login-username" className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
            Tên đăng nhập / Số điện thoại <span className="text-rose-500">*</span>
          </label>
          <div className="relative">
            <input
              id="login-username"
              ref={usernameInputRef}
              type="text"
              value={username}
              onChange={(e) => {
                setUsername(e.target.value);
                if (errors.username) setErrors(prev => ({ ...prev, username: '' }));
              }}
              placeholder="Ví dụ: nguyenvana hoặc 0901xxxxxx"
              className={`w-full rounded-xl px-3.5 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 transition focus:outline-none ${
                errors.username
                  ? 'bg-rose-50/70 dark:bg-rose-500/5 border border-rose-400 dark:border-rose-500/60 focus:border-rose-500'
                  : 'bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 focus:border-blue-600 dark:focus:border-sky-400 focus:ring-2 focus:ring-blue-600/15 dark:focus:ring-sky-400/20'
              }`}
              disabled={loading || !!successToast}
              aria-invalid={!!errors.username}
              aria-describedby={errors.username ? 'username-error' : undefined}
            />
          </div>
          {errors.username && (
            <p id="username-error" className="text-rose-600 dark:text-rose-400 text-xs mt-1 flex items-center gap-1.5 animate-fadeIn">
              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
              <span>{errors.username}</span>
            </p>
          )}
        </div>

        {/* 2. Trường Mật khẩu có nút mắt ẩn/hiện */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="login-password" className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
              Mật khẩu <span className="text-rose-500">*</span>
            </label>
            <button
              type="button"
              onClick={onForgotPassword}
              className="text-xs text-blue-600 dark:text-sky-400 hover:underline font-medium transition min-h-0"
              disabled={loading || !!successToast}
            >
              Quên mật khẩu?
            </button>
          </div>
          <div className="relative">
            <input
              id="login-password"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                if (errors.password) setErrors(prev => ({ ...prev, password: '' }));
              }}
              placeholder="Nhập mật khẩu tài khoản"
              className={`w-full rounded-xl pl-3.5 pr-11 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 transition focus:outline-none ${
                errors.password
                  ? 'bg-rose-50/70 dark:bg-rose-500/5 border border-rose-400 dark:border-rose-500/60 focus:border-rose-500'
                  : 'bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 focus:border-blue-600 dark:focus:border-sky-400 focus:ring-2 focus:ring-blue-600/15 dark:focus:ring-sky-400/20'
              }`}
              disabled={loading || !!successToast}
              aria-invalid={!!errors.password}
              aria-describedby={errors.password ? 'password-error' : undefined}
            />
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:hover:text-white p-1.5 rounded-lg transition focus:outline-none min-h-0"
              aria-label={showPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}
              tabIndex={0}
            >
              {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
          {errors.password && (
            <p id="password-error" className="text-rose-600 dark:text-rose-400 text-xs mt-1 flex items-center gap-1.5 animate-fadeIn">
              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
              <span>{errors.password}</span>
            </p>
          )}
        </div>

        {/* 3. Đồng ý chia sẻ thông tin — bắt buộc chọn "Đồng ý" mới được đăng nhập */}
        <div
          role="radiogroup"
          aria-labelledby="consent-label"
          className={`rounded-xl p-3.5 space-y-2.5 border ${
            consent === 'no' || errors.consent
              ? 'bg-rose-50/70 dark:bg-rose-500/5 border-rose-300 dark:border-rose-500/40'
              : consent === 'yes'
                ? 'bg-emerald-50/70 dark:bg-emerald-500/5 border-emerald-300 dark:border-emerald-500/40'
                : 'bg-slate-100/80 dark:bg-[#0B0F19] border-slate-200 dark:border-white/10'
          }`}
        >
          <p id="consent-label" className="text-sm font-semibold text-slate-800 dark:text-slate-100">
            Tôi sẵn sàng chia sẻ thông tin của mình <span className="text-rose-500">*</span>
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              role="radio"
              aria-checked={consent === 'yes'}
              onClick={() => { setConsent('yes'); setErrors(prev => ({ ...prev, consent: '' })); }}
              disabled={loading || !!successToast}
              className={`flex-1 rounded-lg px-3 py-2 text-sm font-semibold border transition min-h-0 ${
                consent === 'yes'
                  ? 'bg-emerald-600 border-emerald-600 text-white'
                  : 'bg-white dark:bg-white/5 border-slate-300 dark:border-white/15 text-slate-700 dark:text-slate-200 hover:border-emerald-500'
              }`}
            >
              ✓ Đồng ý
            </button>
            <button
              type="button"
              role="radio"
              aria-checked={consent === 'no'}
              onClick={() => {
                setConsent('no');
                setErrors(prev => ({ ...prev, consent: 'Bạn đã chọn không đồng ý chia sẻ thông tin nên không thể gia nhập hệ thống.' }));
              }}
              disabled={loading || !!successToast}
              className={`flex-1 rounded-lg px-3 py-2 text-sm font-semibold border transition min-h-0 ${
                consent === 'no'
                  ? 'bg-rose-600 border-rose-600 text-white'
                  : 'bg-white dark:bg-white/5 border-slate-300 dark:border-white/15 text-slate-700 dark:text-slate-200 hover:border-rose-500'
              }`}
            >
              ✕ Không đồng ý
            </button>
          </div>
          {errors.consent && (
            <p className="text-rose-600 dark:text-rose-400 text-xs flex items-center gap-1.5 animate-fadeIn">
              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
              <span>{errors.consent}</span>
            </p>
          )}
        </div>

        {/* Nút thao tác */}
        <div className="pt-2 flex justify-end gap-3">
          <Button type="button" variant="ghost" onClick={onClose} disabled={loading || !!successToast}>
            Hủy
          </Button>
          <Button type="submit" variant="primary" loading={loading} disabled={loading || !!successToast || consent !== 'yes'}>
            {loading ? 'Đang đăng nhập...' : 'Đăng Nhập →'}
          </Button>
        </div>

        <p className="text-center text-xs text-slate-500 dark:text-slate-400 pt-3 border-t border-slate-200/80 dark:border-white/[0.06]">
          Chưa có tài khoản?{' '}
          <button
            type="button"
            onClick={onSwitchToRegister}
            className="text-blue-600 dark:text-sky-400 font-semibold hover:underline min-h-0"
            disabled={loading || !!successToast}
          >
            Đăng ký ngay →
          </button>
        </p>
      </form>
    </Modal>
  );
}
