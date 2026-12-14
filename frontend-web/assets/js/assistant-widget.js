/**
 * assets/js/assistant-widget.js — Khung chat "Trợ lý EduSAMS" bản độc lập (không cần React).
 * Dùng cho trang Dashboard (/app/index.html). Trang chủ React dùng AssistantWidget.jsx.
 * Chỉ hiện khi đã đăng nhập & thuộc trường. Quyền xem dữ liệu do server quyết định.
 * Gắn vào trang: <script src="/assets/js/assistant-widget.js" defer></script>
 */
(function () {
  if (window.__stemAssistantLoaded) return;
  window.__stemAssistantLoaded = true;

  var TOKEN_KEY = 'stem_auth_token';
  var REFRESH_KEY = 'stem_refresh_token';
  var EDIT_ROLES = ['HEADMASTER', 'VICE_PRINCIPAL', 'ADMIN', 'PLATFORM_ADMIN'];
  var localRefreshPromise = null;
  var SUGGESTIONS = {
    PARENT: ['Hướng dẫn tôi sử dụng trang web', 'Con tôi hay đi muộn, tôi nên làm gì?', 'Hôm nay con tôi đi học lúc mấy giờ?', 'Tháng này con có vi phạm gì không?', 'Làm sao để xin nghỉ phép cho con?'],
    STUDENT: ['Hướng dẫn mình sử dụng trang web', 'Mình hay đi học muộn, có giải pháp nào không?', 'Hướng dẫn mình cách quét mặt', 'Hôm nay mình có bị ghi trễ không?', 'Mấy giờ thì bị tính là đi trễ?', 'Giới thiệu về trường mình'],
    PLATFORM: ['Làm sao để tham gia trường?', 'Tôi quên mật khẩu thì làm thế nào?', 'Hướng dẫn tôi sử dụng trang web'],
    TEACHER: ['Hướng dẫn tôi sử dụng trang web', 'Lớp tôi có em nào hay đi muộn không, giải pháp thế nào?', 'Hướng dẫn quét FaceID cho học sinh', 'Giờ vào lớp buổi sáng là mấy giờ?'],
    DEFAULT: ['Hướng dẫn tôi sử dụng trang web', 'Giới thiệu về trường', 'Giờ vào lớp buổi sáng là mấy giờ?', 'Đi trễ bị trừ mấy điểm?'],
  };

  function apiBase() {
    return (typeof STEM_CONFIG !== 'undefined' && STEM_CONFIG.API_BASE) ? STEM_CONFIG.API_BASE : '';
  }

  function getToken() {
    return localStorage.getItem(TOKEN_KEY) || localStorage.getItem('stem_admin_token') || '';
  }

  async function refreshToken() {
    if (typeof window.__stemRefreshAuth === 'function') {
      return window.__stemRefreshAuth();
    }
    if (localRefreshPromise) return localRefreshPromise;
    var rt = localStorage.getItem(REFRESH_KEY);
    if (!rt) return null;
    localRefreshPromise = (async function () {
      try {
        var r = await fetch(apiBase() + '/api/v1/auth/refresh', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: rt }),
        });
        if (!r.ok) return null;
        var d = await r.json().catch(function () { return null; });
        if (d && d.access_token) {
          localStorage.setItem(TOKEN_KEY, d.access_token);
          if (d.refresh_token) localStorage.setItem(REFRESH_KEY, d.refresh_token);
          return d.access_token;
        }
        return null;
      } catch (e) {
        return null;
      } finally {
        localRefreshPromise = null;
      }
    })();
    return localRefreshPromise;
  }

  async function call(method, path, body, isRetry) {
    var token = getToken();
    var res = await fetch(apiBase() + path, {
      method: method,
      headers: Object.assign({ 'Content-Type': 'application/json' }, token ? { Authorization: 'Bearer ' + token } : {}),
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 401 && !isRetry) {
      var newToken = await refreshToken();
      if (newToken) {
        return call(method, path, body, true);
      }
    }
    var data = null;
    try { data = await res.json(); } catch (e) { /* bỏ qua */ }
    if (!res.ok) {
      var msg = (data && typeof data.detail === 'string') ? data.detail : ('Lỗi ' + res.status);
      if (res.status === 401) msg = 'Phiên đăng nhập đã hết hạn, vui lòng tải lại trang và đăng nhập lại.';
      throw new Error(msg);
    }
    return data;
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  /** Hiển thị **đậm** + xuống dòng, chỉ dùng textContent (an toàn XSS). */
  function richText(container, text) {
    String(text).split('\n').forEach(function (line) {
      var p = el('p', line.trim() === '' ? 'sa-gap' : '');
      line.split(/(\*\*[^*]+\*\*)/g).forEach(function (seg) {
        if (seg.indexOf('**') === 0 && seg.lastIndexOf('**') === seg.length - 2 && seg.length > 4) {
          p.appendChild(el('strong', '', seg.slice(2, -2)));
        } else if (seg) {
          p.appendChild(document.createTextNode(seg.replace(/^\s*[*-]\s+/, '• ')));
        }
      });
      container.appendChild(p);
    });
  }

  var CSS = [
    '.sa-fab{position:fixed;right:20px;bottom:20px;z-index:9998;display:flex;align-items:center;gap:8px;padding:12px 16px;border:0;border-radius:999px;cursor:pointer;color:#fff;font:600 14px/1 system-ui,sans-serif;background:linear-gradient(90deg,#4f46e5,#2563eb);box-shadow:0 10px 30px rgba(79,70,229,.35)}',
    '.sa-fab:hover{transform:scale(1.04)}',
    '.sa-panel{position:fixed;right:20px;bottom:20px;z-index:9999;width:380px;height:580px;max-width:calc(100vw - 16px);max-height:calc(100vh - 80px);display:flex;flex-direction:column;border-radius:16px;overflow:hidden;background:#0f1524;color:#e2e8f0;border:1px solid rgba(255,255,255,.1);box-shadow:0 20px 60px rgba(0,0,0,.5);font:13px/1.55 system-ui,sans-serif}',
    '@media (max-width:640px){.sa-panel{right:8px;left:8px;bottom:8px;width:auto;height:auto;top:64px;max-height:none}}',
    '.sa-head{display:flex;align-items:center;gap:10px;padding:12px 14px;background:linear-gradient(90deg,#4f46e5,#2563eb);color:#fff}',
    '.sa-head .sa-t{flex:1;min-width:0}.sa-head b{display:block;font-size:14px}.sa-head small{opacity:.8;font-size:10px}',
    '.sa-ib{background:transparent;border:0;color:#fff;cursor:pointer;padding:6px;border-radius:8px;font-size:15px;line-height:1}.sa-ib:hover{background:rgba(255,255,255,.15)}',
    '.sa-body{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:10px}',
    '.sa-row{display:flex;gap:8px}.sa-row.me{justify-content:flex-end}',
    '.sa-av{width:28px;height:28px;border-radius:50%;background:rgba(99,102,241,.18);display:flex;align-items:center;justify-content:center;flex-shrink:0;font-size:14px}',
    '.sa-bub{max-width:85%;padding:8px 12px;border-radius:16px;border-top-left-radius:4px;background:rgba(255,255,255,.06);word-break:break-word}',
    '.sa-row.me .sa-bub{background:#0ea5e9;color:#020617;border-radius:16px;border-top-right-radius:4px;white-space:pre-line}',
    '.sa-bub.err{background:rgba(244,63,94,.12);color:#fda4af}.sa-bub.flag{background:rgba(245,158,11,.12);border:1px solid rgba(245,158,11,.35)}',
    '.sa-bub p{margin:0}.sa-gap{height:6px}',
    '.sa-sugs{display:flex;flex-wrap:wrap;gap:6px;padding-left:36px}',
    '.sa-sug{border:1px solid rgba(129,140,248,.35);background:transparent;color:#a5b4fc;border-radius:999px;padding:6px 10px;font-size:11px;font-weight:600;cursor:pointer;text-align:left}.sa-sug:hover{background:rgba(99,102,241,.12)}',
    '.sa-typing{padding-left:36px;font-size:12px;color:#cbd5e1}',
    '.sa-foot{border-top:1px solid rgba(255,255,255,.1);padding:10px}',
    '.sa-in{display:flex;gap:8px;align-items:flex-end}',
    '.sa-in textarea{flex:1;resize:none;max-height:110px;border-radius:12px;border:1px solid rgba(255,255,255,.12);background:#0b1220;color:#e2e8f0;padding:8px 12px;font:13px system-ui,sans-serif;outline:none}',
    '.sa-in textarea:focus{border-color:#38bdf8}',
    '.sa-send{border:0;border-radius:12px;background:#0ea5e9;color:#020617;font-weight:700;padding:9px 12px;cursor:pointer}.sa-send:disabled{opacity:.4;cursor:default}',
    '.sa-note{font-size:10px;color:#94a3b8;margin:6px 4px 0}',
    '.sa-edit{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:10px}',
    '.sa-edit label{display:block;font-weight:700;font-size:12px}.sa-edit small{display:block;color:#94a3b8;font-weight:400;font-size:11px;margin:2px 0 4px}',
    '.sa-edit textarea{width:100%;box-sizing:border-box;border-radius:10px;border:1px solid rgba(255,255,255,.12);background:#0b1220;color:#e2e8f0;padding:8px;font:12px system-ui,sans-serif}',
    '.sa-link{background:none;border:0;color:#94a3b8;cursor:pointer;font-size:12px;font-weight:600;padding:0;text-align:left}',
  ].join('\n');

  async function init() {
    if (!getToken()) return;
    var me;
    try { me = (await call('GET', '/api/v1/auth/me')).user; } catch (e) { return; }
    if (!me) return;
    // Server quyết định chế độ: chỉ thành viên ĐÃ DUYỆT của trường mới có thông tin trường đó
    var ctx;
    try { ctx = await call('GET', '/api/v1/assistant/context'); } catch (e) { return; }
    var schoolMode = ctx && ctx.mode === 'school';

    var role = String(me.role || '').toUpperCase();
    var schoolId = schoolMode ? ctx.school_id : null;
    var storeKey = 'stem_assistant_' + me.id + '_' + (schoolMode ? schoolId : 'platform');
    var messages = [];
    try { messages = JSON.parse(sessionStorage.getItem(storeKey) || '[]'); } catch (e) { messages = []; }
    var sending = false;

    var style = el('style'); style.textContent = CSS; document.head.appendChild(style);

    var fab = el('button', 'sa-fab');
    fab.setAttribute('aria-label', 'Mở trợ lý AI');
    fab.appendChild(el('span', '', '🤖'));
    fab.appendChild(el('span', '', 'Hỏi trợ lý AI'));

    var panel = el('div', 'sa-panel');
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', 'Trợ lý AI');
    panel.style.display = 'none';

    var head = el('div', 'sa-head');
    head.appendChild(el('span', '', '🤖'));
    var t = el('div', 'sa-t'); t.appendChild(el('b', '', 'Trợ lý EduSAMS')); t.appendChild(el('small', '', (schoolMode && ctx.school_name ? ctx.school_name : 'Hướng dẫn chung') + ' · Trả lời tự động, có thể chưa chính xác'));
    head.appendChild(t);
    var btnEdit = null;
    if (schoolMode && EDIT_ROLES.indexOf(role) >= 0) {
      btnEdit = el('button', 'sa-ib', '⚙'); btnEdit.title = 'Nội dung cho trợ lý'; btnEdit.setAttribute('aria-label', 'Nội dung cho trợ lý');
      head.appendChild(btnEdit);
    }
    var btnClear = el('button', 'sa-ib', '🗑'); btnClear.title = 'Xoá cuộc trò chuyện'; btnClear.setAttribute('aria-label', 'Xoá cuộc trò chuyện');
    var btnClose = el('button', 'sa-ib', '✕'); btnClose.setAttribute('aria-label', 'Đóng');
    head.appendChild(btnClear); head.appendChild(btnClose);
    panel.appendChild(head);

    var body = el('div', 'sa-body');
    var foot = el('form', 'sa-foot');
    var inRow = el('div', 'sa-in');
    var ta = el('textarea'); ta.rows = 1; ta.placeholder = 'Nhập câu hỏi...'; ta.maxLength = 1000; ta.setAttribute('aria-label', 'Câu hỏi');
    var send = el('button', 'sa-send', 'Gửi'); send.type = 'submit';
    inRow.appendChild(ta); inRow.appendChild(send);
    foot.appendChild(inRow);
    foot.appendChild(el('p', 'sa-note', '🛡 Chỉ trả lời về dữ liệu bạn có quyền xem. Nội dung được lưu để nhà trường kiểm tra.'));
    var editView = el('div', 'sa-edit'); editView.style.display = 'none';
    panel.appendChild(body); panel.appendChild(editView); panel.appendChild(foot);

    document.body.appendChild(fab);
    document.body.appendChild(panel);

    var greeting = !schoolMode
      ? (ctx && ctx.pending_school_name
        ? 'Yêu cầu tham gia ' + ctx.pending_school_name + ' của bạn đang chờ Ban giám hiệu duyệt. Sau khi được duyệt, bạn sẽ hỏi được về nội quy và thông tin của trường. Trong lúc chờ, tôi có thể hướng dẫn cách dùng trang web.'
        : 'Bạn chưa tham gia trường nào. Tôi có thể hướng dẫn đăng ký, tìm và gửi yêu cầu tham gia trường, đăng nhập và lấy lại mật khẩu.')
      : role === 'PARENT'
      ? 'Xin chào Quý phụ huynh! Tôi có thể hướng dẫn sử dụng trang web, giải đáp nội quy, giờ giấc của trường và tình hình điểm danh của con (với các con đã được nhà trường xác minh).'
      : role === 'STUDENT'
        ? 'Chào bạn! Mình có thể hướng dẫn bạn dùng trang web, trả lời về nội quy, giờ giấc, giới thiệu trường và tình hình điểm danh của chính bạn.'
        : 'Xin chào! Tôi có thể hướng dẫn sử dụng mọi chức năng của trang web, trả lời về nội quy, giờ giấc và thông tin giới thiệu của trường.';

    function botRow(text, extraCls) {
      var row = el('div', 'sa-row'); row.appendChild(el('div', 'sa-av', '🤖'));
      var b = el('div', 'sa-bub' + (extraCls ? ' ' + extraCls : '')); richText(b, text); row.appendChild(b);
      return row;
    }

    function render() {
      body.textContent = '';
      body.appendChild(botRow(greeting));
      if (!messages.length) {
        var sugs = el('div', 'sa-sugs');
        (!schoolMode ? SUGGESTIONS.PLATFORM : (SUGGESTIONS[role] || SUGGESTIONS.DEFAULT)).forEach(function (s) {
          var b = el('button', 'sa-sug', s); b.type = 'button';
          b.onclick = function () { ask(s); };
          sugs.appendChild(b);
        });
        body.appendChild(sugs);
      }
      messages.forEach(function (m) {
        if (m.role === 'user') {
          var row = el('div', 'sa-row me'); row.appendChild(el('div', 'sa-bub', m.content)); body.appendChild(row);
        } else {
          body.appendChild(botRow(m.content, m.error ? 'err' : m.flagged ? 'flag' : ''));
        }
      });
      if (sending) body.appendChild(el('div', 'sa-typing', 'Đang trả lời...'));
      btnClear.style.display = messages.length ? '' : 'none';
      send.disabled = sending;
      body.scrollTop = body.scrollHeight;
      try { sessionStorage.setItem(storeKey, JSON.stringify(messages.slice(-30))); } catch (e) { /* bỏ qua */ }
    }

    async function ask(text) {
      var q = String(text || ta.value).trim();
      if (!q || sending) return;
      var history = messages.filter(function (m) { return !m.error; }).slice(-16)
        .map(function (m) { return { role: m.role, content: m.content }; });
      messages.push({ role: 'user', content: q });
      ta.value = '';
      ta.style.height = '';
      sending = true; render();
      try {
        var res = await call('POST', schoolMode ? '/api/v1/s/' + schoolId + '/assistant/chat' : '/api/v1/assistant/chat', { message: q, history: history });
        messages.push({ role: 'assistant', content: (res && res.answer) || '(Không có câu trả lời)', flagged: res && res.flagged });
      } catch (e) {
        messages.push({ role: 'assistant', content: e.message || 'Có lỗi, vui lòng thử lại.', error: true });
      }
      sending = false; render();
    }

    async function openEditor() {
      body.style.display = 'none'; foot.style.display = 'none'; editView.style.display = '';
      editView.textContent = '';
      var back = el('button', 'sa-link', '← Quay lại trò chuyện'); back.type = 'button';
      back.onclick = function () { editView.style.display = 'none'; body.style.display = ''; foot.style.display = ''; };
      editView.appendChild(back);
      editView.appendChild(el('p', '', 'Trợ lý chỉ trả lời dựa trên nội dung dưới đây và giờ giấc đã cấu hình. Ai đăng nhập cũng có thể hỏi tới nội dung này, vì vậy không ghi thông tin cá nhân.'));
      var k;
      try { k = await call('GET', '/api/v1/s/' + schoolId + '/assistant/knowledge'); }
      catch (e) { editView.appendChild(el('div', 'sa-bub err', e.message)); return; }
      var fields = {};
      [['intro_text', 'Giới thiệu trường', 'Lịch sử, quy mô, thành tích, liên hệ văn phòng...', 5],
       ['rules_text', 'Nội quy', 'Dán toàn văn nội quy học sinh.', 8],
       ['faq_text', 'Hỏi đáp thường gặp', 'Mỗi dòng một câu hỏi và trả lời.', 5]].forEach(function (f) {
        var lb = el('label', '', f[1]); lb.appendChild(el('small', '', f[2]));
        var area = el('textarea'); area.rows = f[3]; area.value = k[f[0]] || '';
        lb.appendChild(area); editView.appendChild(lb); fields[f[0]] = area;
      });
      var save = el('button', 'sa-send', 'Lưu'); save.type = 'button';
      var msg = el('span', 'sa-note', '');
      save.onclick = async function () {
        save.disabled = true; msg.textContent = '';
        try {
          await call('PUT', '/api/v1/s/' + schoolId + '/assistant/knowledge', {
            intro_text: fields.intro_text.value, rules_text: fields.rules_text.value, faq_text: fields.faq_text.value,
          });
          msg.textContent = 'Đã lưu. Trợ lý sẽ dùng nội dung mới ngay.';
        } catch (e) { msg.textContent = e.message; }
        save.disabled = false;
      };
      var row = el('div'); row.appendChild(save); row.appendChild(msg); editView.appendChild(row);
    }

    fab.onclick = function () { fab.style.display = 'none'; panel.style.display = 'flex'; render(); ta.focus(); };
    btnClose.onclick = function () { panel.style.display = 'none'; fab.style.display = ''; };
    btnClear.onclick = function () { messages = []; render(); };
    if (btnEdit) btnEdit.onclick = openEditor;
    foot.onsubmit = function (e) { e.preventDefault(); ask(); };
    ta.addEventListener('input', function () {
      ta.style.height = 'auto';
      ta.style.height = Math.min(ta.scrollHeight, 110) + 'px';
    });
    ta.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask(); }
    });
    document.addEventListener('keydown', function (e) {
      if ((e.key === 'Escape' || e.key === 'Esc') && panel.style.display === 'flex' && !document.querySelector('.modal-overlay.active')) {
        panel.style.display = 'none';
        fab.style.display = '';
      }
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
