/**
 * frontend-web/config.js — Frontend Configuration
 * Import file này trước mọi script khác trong HTML.
 *
 * Development: Backend chạy port 8000, Frontend chạy port 5173
 * Production:  Cùng domain (Nginx proxy /api/* → backend)
 */

const isLocalDev = [
  'localhost',
  '127.0.0.1',
  '0.0.0.0'
].includes(window.location.hostname) || window.location.port === '5173' || window.location.port === '3000';

const STEM_CONFIG = {
  // Development: Gọi sang Backend FastAPI port 8000
  // Production: Gọi same origin ('') do Nginx proxy /api/
  API_BASE: isLocalDev
    ? `http://${window.location.hostname}:8000`
    : '',

  WS_BASE: isLocalDev
    ? `ws://${window.location.hostname}:8000`
    : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}`,

  APP_NAME: 'Điểm Danh STEM',
  APP_VERSION: '1.0.0',
};

// Helper: gọi API với đúng base URL
async function stemAPI(method, path, body = null, token = null) {
  const url  = STEM_CONFIG.API_BASE + path;
  const opts = {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    },
  };
  if (body) opts.body = JSON.stringify(body);
  const res  = await fetch(url, opts);
  const data = await res.json();
  if (!res.ok) throw data;
  return data;
}
