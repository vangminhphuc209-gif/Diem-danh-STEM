/**
 * frontend-web/config.js — Frontend Configuration
 * Import file này trước mọi script khác trong HTML.
 *
 * Tự động nhận diện mạng Localhost và mạng LAN/Wi-Fi để các máy tính,
 * điện thoại khác có thể truy cập mượt mà.
 */

const isDevFrontendPort = ['5173', '3000'].includes(window.location.port);
const isCapacitor = typeof window.Capacitor !== 'undefined' || window.location.protocol === 'capacitor:';
const customApiBase = localStorage.getItem('stem_api_base');

function getApiBase() {
  if (customApiBase) return customApiBase;
  if (isCapacitor) return 'http://172.20.10.3:8000';
  if (isDevFrontendPort) return `http://${window.location.hostname}:8000`;
  return '';
}

function getWsBase() {
  const api = getApiBase();
  if (api.startsWith('http')) {
    return api.replace(/^http/, 'ws');
  }
  return `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}`;
}

const STEM_CONFIG = {
  // Tự động nhận diện Android App, Vite Dev, hoặc Backend All-in-One
  API_BASE: getApiBase(),
  WS_BASE: getWsBase(),
  APP_NAME: 'Điểm Danh STEM',
  APP_VERSION: '2.0.0',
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
