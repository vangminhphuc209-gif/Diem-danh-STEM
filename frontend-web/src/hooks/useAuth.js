/**
 * src/hooks/useAuth.js — Authentication State & User Session
 */
import { useState, useEffect, useCallback } from 'react';
import { authService } from '../services/authService';

function isExplicitAuthError(err) {
  if (!err) return false;
  if (err.status === 401 || err.status === 403) return true;
  const msg = String(err.message || '').toLowerCase();
  return (
    msg.includes('unauthorized') ||
    msg.includes('session expired') ||
    msg.includes('hết hạn') ||
    msg.includes('không hợp lệ') ||
    msg.includes('đăng nhập lại') ||
    msg.includes('revoked')
  );
}

function normalizeUser(u) {
  if (!u) return null;
  return {
    ...u,
    fullName: u.full_name || u.fullName || u.username,
    memberCode: u.user_code || u.student_code || u.memberCode || `ID-${u.id}`,
    schoolId: u.school_id || u.schoolId,
  };
}

export function useAuth() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => !!localStorage.getItem('stem_auth_token'));
  const [authError, setAuthError] = useState('');

  const setSessionUser = useCallback((u) => {
    setUser(normalizeUser(u));
    setAuthError('');
    setLoading(false);
  }, []);

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem('stem_auth_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const data = await authService.getProfile();
      if (data?.user) {
        const normalized = normalizeUser(data.user);
        setUser(normalized);
        setAuthError('');
        return normalized;
      }
      return null;
    } catch (err) {
      if (isExplicitAuthError(err)) {
        authService.clearSession();
        setUser(null);
      } else {
        setAuthError(err?.message || 'Không thể tải hồ sơ người dùng.');
      }
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const token = localStorage.getItem('stem_auth_token');
    if (!token) {
      setLoading(false);
      return;
    }

    let alive = true;
    authService.getProfile()
      .then((data) => {
        if (!alive) return;
        if (data?.user) {
          setUser(normalizeUser(data.user));
          setAuthError('');
        }
      })
      .catch((err) => {
        if (!alive) return;
        if (isExplicitAuthError(err)) {
          authService.clearSession();
          setUser(null);
        } else {
          // Transient network/5xx error: preserve tokens, do not destroy session
          setAuthError(err?.message || 'Không thể tải hồ sơ người dùng.');
        }
      })
      .finally(() => {
        if (alive) setLoading(false);
      });

    return () => {
      alive = false;
    };
  }, []);

  const logout = useCallback(async () => {
    setUser(null);
    await authService.logout({ redirect: true });
  }, []);

  return {
    user,
    isAuthenticated: !!user,
    role: user?.role || 'STUDENT',
    memberCode: user?.memberCode || '',
    loading,
    authError,
    refreshUser,
    setSessionUser,
    logout,
  };
}
