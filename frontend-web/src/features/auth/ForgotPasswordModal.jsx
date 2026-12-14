import React, { useState, useEffect, useRef } from 'react';
import { Modal } from '../../components/common/Modal';
import { Button } from '../../components/common/Button';
import { authService } from '../../services/authService';
import {
  KeyRound,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  Eye,
  EyeOff,
  ArrowLeft,
  RefreshCw,
  Sparkles,
  Lock
} from 'lucide-react';

export function ForgotPasswordModal({ isOpen, onClose, onSwitchToLogin }) {
  // Step 1: Request OTP | Step 2: Submit OTP & New Password | Step 3: Success
  const [step, setStep] = useState(1);
  const [identity, setIdentity] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [generalError, setGeneralError] = useState('');
  const [maskedTarget, setMaskedTarget] = useState('');
  const [devOtp, setDevOtp] = useState('');
  const [resendCooldown, setResendCooldown] = useState(0);

  const identityRef = useRef(null);
  const otpRef = useRef(null);

  // Reset state when modal opens
  useEffect(() => {
    if (isOpen) {
      setStep(1);
      setIdentity('');
      setOtpCode('');
      setNewPassword('');
      setConfirmPassword('');
      setShowNewPassword(false);
      setShowConfirmPassword(false);
      setGeneralError('');
      setMaskedTarget('');
      setDevOtp('');
      setResendCooldown(0);
      const timer = setTimeout(() => identityRef.current?.focus(), 80);
      return () => clearTimeout(timer);
    }
  }, [isOpen]);

  // Countdown timer for resend OTP
  useEffect(() => {
    if (resendCooldown <= 0) return;
    const interval = setInterval(() => {
      setResendCooldown((prev) => (prev > 1 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(interval);
  }, [resendCooldown]);

  // STEP 1: Gửi yêu cầu OTP
  const handleRequestOtp = async (e) => {
    if (e) e.preventDefault();
    setGeneralError('');

    const cleanIdentity = identity.trim();
    if (!cleanIdentity) {
      setGeneralError('Vui lòng nhập Số điện thoại đã đăng ký.');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.requestForgotPasswordOtp(cleanIdentity);
      if (res.status === 'success') {
        setMaskedTarget(res.target_masked || cleanIdentity);
        if (res.dev_otp) {
          setDevOtp(res.dev_otp);
        }
        setStep(2);
        setResendCooldown(60);
        setTimeout(() => otpRef.current?.focus(), 80);
      } else {
        setGeneralError(res.detail || res.message || 'Không tìm thấy tài khoản hợp lệ.');
      }
    } catch (err) {
      setGeneralError(err.message || 'Không thể kết nối đến máy chủ. Vui lòng thử lại sau.');
    } finally {
      setLoading(false);
    }
  };

  // Resend OTP
  const handleResendOtp = async () => {
    if (resendCooldown > 0 || loading) return;
    await handleRequestOtp();
  };

  // STEP 2: Xác nhận OTP & Đổi mật khẩu
  const handleResetPassword = async (e) => {
    e.preventDefault();
    setGeneralError('');

    const cleanOtp = otpCode.trim();
    if (!cleanOtp || cleanOtp.length < 4) {
      setGeneralError('Vui lòng nhập mã OTP xác thực.');
      return;
    }
    if (!newPassword || newPassword.length < 6) {
      setGeneralError('Mật khẩu mới phải có ít nhất 6 ký tự.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setGeneralError('Xác nhận mật khẩu mới không trùng khớp.');
      return;
    }

    setLoading(true);
    try {
      const res = await authService.resetPasswordWithOtp(identity.trim(), cleanOtp, newPassword);
      if (res.status === 'success') {
        setStep(3);
        setTimeout(() => {
          onClose();
          if (onSwitchToLogin) onSwitchToLogin();
        }, 2000);
      } else {
        setGeneralError(res.detail || res.message || 'Đặt lại mật khẩu thất bại.');
      }
    } catch (err) {
      setGeneralError(err.message || 'Mã OTP không đúng hoặc đã hết hạn.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={step === 3 ? 'Khôi Phục Thành Công' : 'Khôi Phục Mật Khẩu'}
      subtitle={
        step === 1
          ? 'Chỉ cần nhập số điện thoại đăng nhập để nhận mã OTP'
          : step === 2
          ? 'Nhập mã OTP đã nhận về điện thoại và mật khẩu mới'
          : 'Mật khẩu đã được cập nhật an toàn'
      }
    >
      {/* Thông báo lỗi */}
      {generalError && (
        <div className="mb-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2 animate-fadeIn">
          <AlertCircle className="w-4 h-4 shrink-0 text-rose-600 dark:text-rose-400" />
          <span>{generalError}</span>
        </div>
      )}

      {/* ── BƯỚC 1: NHẬP SỐ ĐIỆN THOẠI ── */}
      {step === 1 && (
        <form onSubmit={handleRequestOtp} className="space-y-4">
          <div className="space-y-1">
            <label htmlFor="forgot-identity" className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
              Số điện thoại đăng ký tài khoản <span className="text-rose-500">*</span>
            </label>
            <input
              id="forgot-identity"
              ref={identityRef}
              type="tel"
              value={identity}
              onChange={(e) => setIdentity(e.target.value)}
              placeholder="Ví dụ: 0988614035 hoặc 0912xxxxxx..."
              className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl px-3.5 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-blue-600 dark:focus:border-sky-400 focus:ring-2 focus:ring-blue-600/15 dark:focus:ring-sky-400/20 transition"
              disabled={loading}
              required
            />
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1">
              💡 Hệ thống sẽ tự động tra cứu tài khoản và gửi mã OTP 6 số về số điện thoại này.
            </p>
          </div>

          <div className="pt-2 flex items-center justify-between">
            <button
              type="button"
              onClick={onSwitchToLogin}
              className="text-xs text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white flex items-center gap-1.5 transition min-h-0"
              disabled={loading}
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Quay lại đăng nhập</span>
            </button>
            <Button type="submit" loading={loading} disabled={loading}>
              {loading ? 'Đang gửi mã...' : '📲 Gửi mã OTP về điện thoại →'}
            </Button>
          </div>
        </form>
      )}

      {/* ── BƯỚC 2: NHẬP OTP & ĐẶT MẬT KHẨU MỚI ── */}
      {step === 2 && (
        <form onSubmit={handleResetPassword} className="space-y-3.5">
          <div className="p-3 rounded-xl bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/20 text-xs text-blue-800 dark:text-blue-200 flex items-start gap-2.5">
            <ShieldCheck className="w-4 h-4 shrink-0 text-blue-600 dark:text-blue-400 mt-0.5" />
            <div>
              <span>Mã OTP đã được gửi về số điện thoại </span>
              <strong className="text-slate-900 dark:text-white font-semibold">{maskedTarget}</strong>
              <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">Mã có hiệu lực trong 5 phút.</div>
            </div>
          </div>

          {/* Dev Mode Badge (nếu có dev_otp) */}
          {devOtp && (
            <div
              onClick={() => setOtpCode(devOtp)}
              className="cursor-pointer p-2.5 rounded-xl bg-amber-50 dark:bg-amber-500/10 border border-amber-200 dark:border-amber-500/20 text-amber-800 dark:text-amber-300 text-xs flex items-center justify-between hover:bg-amber-100/70 dark:hover:bg-amber-500/15 transition"
              title="Nhấn để tự động điền mã OTP thử nghiệm"
            >
              <div className="flex items-center gap-2">
                <Sparkles className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
                <span>Mã thử nghiệm (Dev Mode):</span>
                <span className="font-mono font-bold text-amber-900 dark:text-amber-200 tracking-wider">{devOtp}</span>
              </div>
              <span className="text-[10px] bg-amber-200/70 dark:bg-amber-500/20 px-2 py-0.5 rounded-md text-amber-900 dark:text-amber-300 font-medium">
                Tự điền
              </span>
            </div>
          )}

          {/* Ô nhập OTP */}
          <div className="space-y-1">
            <div className="flex items-center justify-between">
              <label htmlFor="otp-input" className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
                Mã xác thực OTP (6 chữ số) <span className="text-rose-500">*</span>
              </label>
              <button
                type="button"
                onClick={handleResendOtp}
                disabled={resendCooldown > 0 || loading}
                className={`text-[11px] flex items-center gap-1 transition min-h-0 ${
                  resendCooldown > 0 ? 'text-slate-400 dark:text-slate-500 cursor-not-allowed' : 'text-blue-600 dark:text-sky-400 hover:underline'
                }`}
              >
                <RefreshCw className={`w-3 h-3 ${resendCooldown > 0 ? '' : 'hover:rotate-180 transition-transform'}`} />
                <span>{resendCooldown > 0 ? `Gửi lại sau (${resendCooldown}s)` : 'Gửi lại mã'}</span>
              </button>
            </div>
            <input
              id="otp-input"
              ref={otpRef}
              type="text"
              maxLength={6}
              value={otpCode}
              onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ''))}
              placeholder="123456"
              className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl px-3.5 py-2.5 text-center font-mono text-lg tracking-[0.3em] text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-600 focus:outline-none focus:border-blue-600 dark:focus:border-sky-400 transition"
              disabled={loading}
              required
            />
          </div>

          {/* Ô nhập Mật khẩu mới */}
          <div className="space-y-1">
            <label htmlFor="new-password" className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
              Mật khẩu mới <span className="text-rose-500">*</span>
            </label>
            <div className="relative">
              <input
                id="new-password"
                type={showNewPassword ? 'text' : 'password'}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Tối thiểu 6 ký tự..."
                className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl pl-3.5 pr-11 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-blue-600 dark:focus:border-sky-400 transition"
                disabled={loading}
                required
              />
              <button
                type="button"
                onClick={() => setShowNewPassword(!showNewPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:hover:text-white p-1 rounded-md transition min-h-0"
                tabIndex={-1}
              >
                {showNewPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Ô xác nhận Mật khẩu mới */}
          <div className="space-y-1">
            <label htmlFor="confirm-password" className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
              Xác nhận mật khẩu mới <span className="text-rose-500">*</span>
            </label>
            <div className="relative">
              <input
                id="confirm-password"
                type={showConfirmPassword ? 'text' : 'password'}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Nhập lại mật khẩu mới..."
                className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl pl-3.5 pr-11 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-blue-600 dark:focus:border-sky-400 transition"
                disabled={loading}
                required
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:hover:text-white p-1 rounded-md transition min-h-0"
                tabIndex={-1}
              >
                {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <div className="pt-2 flex items-center justify-between">
            <button
              type="button"
              onClick={() => {
                setStep(1);
                setOtpCode('');
                setGeneralError('');
              }}
              className="text-xs text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white flex items-center gap-1.5 transition min-h-0"
              disabled={loading}
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Đổi tài khoản khác</span>
            </button>
            <Button type="submit" loading={loading} disabled={loading}>
              {loading ? 'Đang xử lý...' : 'Xác nhận đổi mật khẩu'}
            </Button>
          </div>
        </form>
      )}

      {/* ── BƯỚC 3: THÀNH CÔNG ── */}
      {step === 3 && (
        <div className="py-6 text-center space-y-3.5 animate-fadeIn">
          <div className="w-14 h-14 rounded-full bg-emerald-100 dark:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 flex items-center justify-center mx-auto ring-8 ring-emerald-50 dark:ring-emerald-500/10">
            <CheckCircle2 className="w-8 h-8" />
          </div>
          <h4 className="text-base font-bold text-slate-900 dark:text-white">Đặt Lại Mật Khẩu Thành Công!</h4>
          <p className="text-xs text-slate-600 dark:text-slate-300 max-w-sm mx-auto">
            Mật khẩu mới đã được cập nhật thành công. Bạn có thể sử dụng mật khẩu mới để đăng nhập ngay bây giờ.
          </p>
          <div className="pt-3">
            <Button
              type="button"
              onClick={() => {
                onClose();
                if (onSwitchToLogin) onSwitchToLogin();
              }}
              className="mx-auto"
            >
              Đăng nhập ngay →
            </Button>
          </div>
        </div>
      )}
    </Modal>
  );
}
