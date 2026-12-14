import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  // Chỉ scan React app entry, bỏ qua các file HTML vanilla
  optimizeDeps: {
    entries: ['index.html'],
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          const normalized = id.replace(/\\/g, '/');
          if (!normalized.includes('/node_modules/')) return;
          if (/\/node_modules\/(react|react-dom|scheduler)\//.test(normalized)) {
            return 'vendor-react';
          }
          if (/\/node_modules\/lucide-react\//.test(normalized)) {
            return 'vendor-icons';
          }
          if (/\/node_modules\/qrcode\.react\//.test(normalized)) {
            return 'vendor-qr';
          }
          if (/\/node_modules\/react-router(-dom)?\//.test(normalized)) {
            return 'vendor-router';
          }
        },
      },
    },
  },
  server: {
    port: 5173,
    host: '0.0.0.0',
    allowedHosts: ['edusams.pro.vn'],
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        secure: false,
      },
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true,
        changeOrigin: true,
      },
      '/uploads': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        secure: false,
      },
    },
  },
});
