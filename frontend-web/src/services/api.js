/**
 * src/services/api.js — Centralized API Client & Token Interceptors
 */

const API_BASE = import.meta.env.VITE_API_URL || '';

let isRefreshing = false;
let refreshSubscribers = [];

function subscribeTokenRefresh(cb) {
  refreshSubscribers.push(cb);
}

function onRefreshed(token) {
  const subs = refreshSubscribers;
  refreshSubscribers = [];
  subs.forEach((cb) => {
    try {
      cb(token);
    } catch {
      // ignore subscriber callback sync errors
    }
  });
}

async function parseResponse(res) {
  const data = await res.json().catch(() => null);

  if (!res.ok) {
    let errMsg = `HTTP ${res.status}`;
    if (data?.detail) {
      if (typeof data.detail === 'string') {
        errMsg = data.detail;
      } else if (Array.isArray(data.detail)) {
        errMsg = data.detail
          .map((item) => (typeof item === 'object' && item !== null ? (item.msg || JSON.stringify(item)) : String(item)))
          .join(', ');
      } else if (typeof data.detail === 'object') {
        errMsg = data.detail.msg || data.detail.message || JSON.stringify(data.detail);
      }
    } else if (data?.message) {
      errMsg = typeof data.message === 'string' ? data.message : JSON.stringify(data.message);
    }
    const error = new Error(errMsg);
    error.status = res.status;
    error.data = data;
    throw error;
  }

  return data;
}

export async function request(endpoint, options = {}) {
  const token = localStorage.getItem('stem_auth_token');
  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData;
  const isRawBody =
    isFormData ||
    (typeof Blob !== 'undefined' && options.body instanceof Blob) ||
    (typeof URLSearchParams !== 'undefined' && options.body instanceof URLSearchParams) ||
    typeof options.body === 'string';

  const headers = {
    ...(!isFormData ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  if (isFormData) {
    delete headers['Content-Type'];
    delete headers['content-type'];
  }

  const config = {
    ...options,
    headers,
  };

  if (options.body && typeof options.body === 'object' && !isRawBody) {
    config.body = JSON.stringify(options.body);
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${endpoint}`, config);
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw err;
    }
    if (err?.name === 'TypeError' || err?.message?.includes('Failed to fetch')) {
      const netErr = new Error('Không thể kết nối đến máy chủ Backend (Máy chủ chưa khởi động hoặc mất mạng). Vui lòng thử lại sau.');
      netErr.status = 0;
      netErr.isNetworkError = true;
      throw netErr;
    }
    throw err;
  }

  // Xử lý tự động Refresh Token khi Access Token hết hạn (HTTP 401)
  if (
    response.status === 401 &&
    !endpoint.includes('/auth/login') &&
    !endpoint.includes('/auth/refresh') &&
    !endpoint.includes('/auth/logout')
  ) {
    const refreshToken = localStorage.getItem('stem_refresh_token');
    if (refreshToken) {
      if (!isRefreshing) {
        isRefreshing = true;
        let newAccessToken = null;
        try {
          const refreshRes = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refreshToken }),
          });
          const refreshData = await refreshRes.json().catch(() => null);
          if (refreshRes.ok && refreshData?.access_token) {
            newAccessToken = refreshData.access_token;
            localStorage.setItem('stem_auth_token', newAccessToken);
            if (refreshData.refresh_token) {
              localStorage.setItem('stem_refresh_token', refreshData.refresh_token);
            }
          } else {
            localStorage.removeItem('stem_auth_token');
            localStorage.removeItem('stem_refresh_token');
          }
        } catch {
          localStorage.removeItem('stem_auth_token');
          localStorage.removeItem('stem_refresh_token');
        } finally {
          isRefreshing = false;
          onRefreshed(newAccessToken);
        }

        if (newAccessToken) {
          // Retry request ban đầu với token mới (tách riêng khỏi try/catch của refresh)
          const retryConfig = {
            ...config,
            headers: {
              ...config.headers,
              Authorization: `Bearer ${newAccessToken}`,
            },
          };
          const retryRes = await fetch(`${API_BASE}${endpoint}`, retryConfig);
          return await parseResponse(retryRes);
        }
      } else {
        // Đang có request khác refresh, đợi token mới rồi retry
        return new Promise((resolve, reject) => {
          subscribeTokenRefresh(async (newToken) => {
            if (!newToken) {
              const expiredErr = new Error('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.');
              expiredErr.status = 401;
              reject(expiredErr);
              return;
            }
            const retryConfig = {
              ...config,
              headers: {
                ...config.headers,
                Authorization: `Bearer ${newToken}`,
              },
            };
            try {
              const retryRes = await fetch(`${API_BASE}${endpoint}`, retryConfig);
              const retryData = await parseResponse(retryRes);
              resolve(retryData);
            } catch (err) {
              reject(err);
            }
          });
        });
      }
    }
  }

  return await parseResponse(response);
}

export const api = {
  get: (endpoint, options) => request(endpoint, { ...options, method: 'GET' }),
  post: (endpoint, body, options) => request(endpoint, { ...options, method: 'POST', body }),
  put: (endpoint, body, options) => request(endpoint, { ...options, method: 'PUT', body }),
  delete: (endpoint, options) => request(endpoint, { ...options, method: 'DELETE' }),
};
