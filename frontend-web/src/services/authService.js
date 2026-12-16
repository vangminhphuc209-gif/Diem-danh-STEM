/**
 * src/services/authService.js — Auth & Member Code Services
 */
import { api } from './api';

const API_BASE = import.meta.env.VITE_API_URL || '';

function clearSessionTokens() {
  localStorage.removeItem('stem_auth_token');
  localStorage.removeItem('stem_refresh_token');
  localStorage.removeItem('stem_school_id');
}

export const authService = {
  login: (school_id, username_or_phone, password) =>
    api.post('/api/v1/auth/login', { school_id, username_or_phone, password }),

  register: (payload) =>
    api.post('/api/v1/auth/register', payload),

  getProfile: () => api.get('/api/v1/auth/me'),

  updateProfile: (payload) => api.put('/api/v1/auth/me', payload),

  changePassword: (oldPassword, newPassword) =>
    api.post('/api/v1/auth/change-password', {
      old_password: oldPassword,
      new_password: newPassword,
    }),

  adminResetPassword: (userId, newPassword = '123456') =>
    api.post('/api/v1/auth/admin-reset-password', {
      user_id: userId,
      new_password: newPassword,
    }),

  requestForgotPasswordOtp: (identity, school_id = null) =>
    api.post('/api/v1/auth/forgot-password/request-otp', { identity, school_id }),

  resetPasswordWithOtp: (identity, otp_code, new_password, school_id = null) =>
    api.post('/api/v1/auth/forgot-password/reset', {
      identity,
      otp_code,
      new_password,
      school_id,
    }),

  clearSession: clearSessionTokens,

  logout: async ({ redirect = true } = {}) => {
    const token = localStorage.getItem('stem_auth_token');
    try {
      await fetch(`${API_BASE}/api/v1/auth/logout`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        keepalive: true,
      });
    } catch {
      // Best-effort revoke; always clear local session
    } finally {
      clearSessionTokens();
      if (redirect && window.location.pathname !== '/') {
        window.location.href = '/';
      }
    }
  },
};

