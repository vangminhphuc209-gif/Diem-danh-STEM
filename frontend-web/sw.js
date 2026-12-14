/**
 * sw.js — bản "tự gỡ" (kill-switch).
 *
 * Trang web hiện tại KHÔNG dùng service worker nữa. File này chỉ để dọn
 * service worker cũ (edusams-pwa-v2.x) còn nằm trên điện thoại người dùng:
 * nó cũ hiển thị trang đã lưu thay vì bản mới nhất.
 *
 * Khi trình duyệt kiểm tra cập nhật và tải file này:
 *   1. Cài ngay, không chờ (skipWaiting)
 *   2. Xoá toàn bộ cache cũ
 *   3. Tự huỷ đăng ký
 *   4. Tải lại các tab đang mở để chúng lấy trang mới từ máy chủ
 * Không có sự kiện 'fetch' → mọi yêu cầu đi thẳng ra mạng.
 *
 * KHÔNG xoá file này khỏi máy chủ: nếu /sw.js trả về 404, trình duyệt
 * sẽ giữ nguyên service worker cũ.
 */

self.addEventListener('install', (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    try {
      const keys = await caches.keys();
      await Promise.all(keys.map((key) => caches.delete(key)));
    } catch (_) { /* bỏ qua */ }

    let clients = [];
    try {
      clients = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    } catch (_) { /* bỏ qua */ }

    try {
      await self.registration.unregister();
    } catch (_) { /* bỏ qua */ }

    for (const client of clients) {
      try {
        const url = new URL(client.url);
        if (
          url.origin === self.location.origin &&
          !url.pathname.startsWith('/api/') &&
          !url.pathname.startsWith('/ws/') &&
          !url.pathname.startsWith('/uploads/')
        ) {
          await client.navigate(client.url);
        }
      } catch (_) { /* bỏ qua */ }
    }
  })());
});
