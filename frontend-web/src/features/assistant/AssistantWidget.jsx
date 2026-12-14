/**
 * src/features/assistant/AssistantWidget.jsx — Khung chat Trợ lý AI nổi góc phải màn hình.
 * Hiện cho mọi tài khoản đã đăng nhập & đã thuộc trường.
 * Quyền xem dữ liệu con/em do server quyết định — giao diện không tự lọc.
 */
import React, { useEffect, useRef, useState } from 'react';
import { Bot, X, Send, Loader2, Settings2, Trash2, ArrowLeft, Check, ShieldCheck } from 'lucide-react';
import { assistantService } from '../../services/assistantService';

const SUGGESTIONS = {
  PARENT: ['Hướng dẫn tôi sử dụng trang web', 'Con tôi hay đi muộn, tôi nên làm gì?', 'Hôm nay con tôi đi học lúc mấy giờ?', 'Tháng này con có vi phạm gì không?', 'Làm sao để xin nghỉ phép cho con?', 'Nội quy về đồng phục thế nào?'],
  STUDENT: ['Hướng dẫn mình sử dụng trang web', 'Mình hay đi học muộn, có giải pháp nào không?', 'Hướng dẫn mình cách quét mặt', 'Hôm nay mình có bị ghi trễ không?', 'Mấy giờ thì bị tính là đi trễ?', 'Điểm nề nếp của mình còn bao nhiêu?', 'Giới thiệu về trường mình'],
  PLATFORM: ['Làm sao để tham gia trường?', 'Tôi quên mật khẩu thì làm thế nào?', 'Hướng dẫn tôi sử dụng trang web'],
  TEACHER: ['Hướng dẫn tôi sử dụng trang web', 'Lớp tôi có em nào hay đi muộn không, giải pháp thế nào?', 'Hướng dẫn quét FaceID cho học sinh', 'Giờ vào lớp buổi sáng là mấy giờ?'],
  DEFAULT: ['Hướng dẫn tôi sử dụng trang web', 'Giới thiệu về trường', 'Giờ vào lớp buổi sáng là mấy giờ?', 'Nội quy về đồng phục thế nào?', 'Đi trễ bị trừ mấy điểm?'],
};
const EDIT_ROLES = ['HEADMASTER', 'VICE_PRINCIPAL', 'ADMIN', 'PLATFORM_ADMIN'];
const MAX_LEN = 1000;

/** Hiển thị **đậm** và xuống dòng; không dùng innerHTML. */
function RichText({ text }) {
  return (
    <>
      {text.split('\n').map((line, i) => (
        <p key={i} className={line.trim() === '' ? 'h-2' : ''}>
          {line.split(/(\*\*[^*]+\*\*)/g).map((seg, j) =>
            seg.startsWith('**') && seg.endsWith('**')
              ? <strong key={j}>{seg.slice(2, -2)}</strong>
              : <React.Fragment key={j}>{seg.replace(/^\s*[*-]\s+/, '• ')}</React.Fragment>
          )}
        </p>
      ))}
    </>
  );
}

function KnowledgeEditor({ schoolId, onBack }) {
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    assistantService.getKnowledge(schoolId)
      .then((k) => setForm({ intro_text: k.intro_text || '', rules_text: k.rules_text || '', faq_text: k.faq_text || '' }))
      .catch((e) => setMsg(e.message));
  }, [schoolId]);

  const save = async () => {
    setSaving(true);
    setMsg('');
    try {
      await assistantService.updateKnowledge(schoolId, form);
      setMsg('Đã lưu. Trợ lý sẽ dùng nội dung mới ngay.');
    } catch (e) {
      setMsg(e.message || 'Lưu thất bại.');
    } finally {
      setSaving(false);
    }
  };

  const field = (key, label, hint, rows) => (
    <label className="block space-y-1">
      <span className="text-xs font-bold text-slate-900 dark:text-white">{label}</span>
      <span className="block text-[11px] text-slate-500 dark:text-slate-400">{hint}</span>
      <textarea
        rows={rows}
        value={form[key]}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="w-full rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-slate-900 p-2.5 text-xs text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500/40"
      />
    </label>
  );

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-3">
      <button onClick={onBack} className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white min-h-0">
        <ArrowLeft className="w-4 h-4" />Quay lại trò chuyện
      </button>
      <p className="text-xs text-slate-600 dark:text-slate-300">Trợ lý chỉ trả lời dựa trên nội dung dưới đây và giờ giấc đã cấu hình. Nội dung này ai đăng nhập cũng có thể hỏi tới, vì vậy không ghi thông tin cá nhân.</p>
      {!form ? <Loader2 className="w-5 h-5 animate-spin mx-auto text-blue-600" /> : (
        <>
          {field('intro_text', 'Giới thiệu trường', 'Lịch sử, quy mô, thành tích, liên hệ văn phòng...', 5)}
          {field('rules_text', 'Nội quy', 'Dán toàn văn nội quy học sinh.', 8)}
          {field('faq_text', 'Hỏi đáp thường gặp', 'Mỗi dòng một câu hỏi và trả lời, ví dụ: "Học phí nội trú? — Miễn phí."', 5)}
          <div className="flex items-center gap-3">
            <button onClick={save} disabled={saving} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-700 hover:bg-blue-800 dark:bg-sky-500 dark:text-slate-950 text-white text-xs font-bold disabled:opacity-50 min-h-0">
              {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}Lưu
            </button>
            {msg && <span className="text-[11px] text-slate-600 dark:text-slate-300">{msg}</span>}
          </div>
        </>
      )}
    </div>
  );
}

export function AssistantWidget({ currentUser }) {
  const role = (currentUser?.role || '').toUpperCase();
  // Server quyết định chế độ: chỉ thành viên ĐÃ DUYỆT của trường mới có thông tin trường đó
  const [ctx, setCtx] = useState(null);
  const schoolMode = ctx?.mode === 'school';
  const schoolId = schoolMode ? ctx.school_id : null;
  const storeKey = `stem_assistant_${currentUser?.id || 'x'}_${schoolMode ? schoolId : 'platform'}`;

  const [open, setOpen] = useState(false);
  const [view, setView] = useState('chat');
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    let alive = true;
    assistantService.getContext()
      .then((c) => alive && setCtx(c))
      .catch(() => alive && setCtx(null));
    return () => { alive = false; };
  }, [currentUser?.id, currentUser?.school_id]);

  useEffect(() => {
    if (!ctx) return;
    try { setMessages(JSON.parse(sessionStorage.getItem(storeKey) || '[]')); } catch { setMessages([]); }
  }, [ctx, storeKey]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    if (!ctx) return;
    try { sessionStorage.setItem(storeKey, JSON.stringify(messages.slice(-30))); } catch { /* bỏ qua */ }
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, storeKey, open]);

  if (!ctx) return null;

  const greeting = !schoolMode
    ? (ctx.pending_school_name
      ? `Yêu cầu tham gia ${ctx.pending_school_name} của bạn đang chờ Ban giám hiệu duyệt. Sau khi được duyệt, bạn sẽ hỏi được về nội quy và thông tin của trường. Trong lúc chờ, tôi có thể hướng dẫn cách dùng trang web.`
      : 'Bạn chưa tham gia trường nào. Tôi có thể hướng dẫn đăng ký, tìm và gửi yêu cầu tham gia trường, đăng nhập và lấy lại mật khẩu.')
    : role === 'PARENT'
    ? 'Xin chào Quý phụ huynh! Tôi có thể hướng dẫn sử dụng trang web, giải đáp nội quy, giờ giấc của trường và tình hình điểm danh của con (với các con đã được nhà trường xác minh).'
    : role === 'STUDENT'
      ? 'Chào bạn! Mình có thể hướng dẫn bạn dùng trang web, trả lời về nội quy, giờ giấc, giới thiệu trường và tình hình điểm danh của chính bạn.'
      : 'Xin chào! Tôi có thể hướng dẫn sử dụng mọi chức năng của trang web, trả lời về nội quy, giờ giấc và thông tin giới thiệu của trường.';
  const suggestions = !schoolMode ? SUGGESTIONS.PLATFORM : (SUGGESTIONS[role] || SUGGESTIONS.DEFAULT);

  const send = async (text) => {
    const q = (text ?? input).trim();
    if (!q || sending) return;
    const history = messages.filter((m) => !m.error).slice(-16).map(({ role: r, content }) => ({ role: r, content }));
    setMessages((m) => [...m, { role: 'user', content: q }]);
    setInput('');
    setSending(true);
    try {
      const res = schoolMode
        ? await assistantService.chat(schoolId, q, history)
        : await assistantService.platformChat(q, history);
      setMessages((m) => [...m, { role: 'assistant', content: res?.answer || '(Không có câu trả lời)', flagged: res?.flagged }]);
    } catch (e) {
      setMessages((m) => [...m, { role: 'assistant', content: e.message || 'Có lỗi, vui lòng thử lại.', error: true }]);
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      {!open && (
        <button
          onClick={() => setOpen(true)}
          aria-label="Mở trợ lý AI"
          className="fixed bottom-5 right-5 z-40 flex items-center gap-2 pl-3.5 pr-4 py-3 rounded-full bg-gradient-to-r from-indigo-600 to-blue-600 text-white shadow-xl shadow-indigo-500/30 hover:scale-105 transition-transform min-h-0"
        >
          <Bot className="w-5 h-5" />
          <span className="text-sm font-bold hidden sm:inline">Hỏi trợ lý AI</span>
        </button>
      )}

      {open && (
        <div
          role="dialog"
          aria-label="Trợ lý AI"
          className="fixed z-50 inset-x-2 bottom-2 top-16 sm:inset-auto sm:bottom-5 sm:right-5 sm:w-[380px] sm:h-[580px] flex flex-col rounded-2xl border border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f1524] shadow-2xl overflow-hidden"
        >
          <div className="flex items-center gap-2.5 px-4 py-3 bg-gradient-to-r from-indigo-600 to-blue-600 text-white">
            <Bot className="w-5 h-5 shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-bold leading-tight">Trợ lý EduSAMS</p>
              <p className="text-[10px] opacity-80 leading-tight truncate">
                {schoolMode ? ctx.school_name : 'Hướng dẫn chung'} · Trả lời tự động, có thể chưa chính xác
              </p>
            </div>
            {schoolMode && EDIT_ROLES.includes(role) && (
              <button onClick={() => setView(view === 'chat' ? 'edit' : 'chat')} title="Nội dung cho trợ lý" aria-label="Nội dung cho trợ lý" className="p-1.5 rounded-lg hover:bg-white/15 min-h-0">
                <Settings2 className="w-4 h-4" />
              </button>
            )}
            {messages.length > 0 && view === 'chat' && (
              <button onClick={() => setMessages([])} title="Xoá cuộc trò chuyện" aria-label="Xoá cuộc trò chuyện" className="p-1.5 rounded-lg hover:bg-white/15 min-h-0">
                <Trash2 className="w-4 h-4" />
              </button>
            )}
            <button onClick={() => setOpen(false)} aria-label="Đóng" className="p-1.5 rounded-lg hover:bg-white/15 min-h-0">
              <X className="w-4 h-4" />
            </button>
          </div>

          {view === 'edit' ? <KnowledgeEditor schoolId={schoolId} onBack={() => setView('chat')} /> : (
            <>
              <div className="flex-1 overflow-y-auto p-3.5 space-y-3 text-[13px] leading-relaxed">
                <div className="flex gap-2">
                  <div className="w-7 h-7 rounded-full bg-indigo-50 dark:bg-indigo-500/15 flex items-center justify-center shrink-0"><Bot className="w-4 h-4 text-indigo-600 dark:text-indigo-300" /></div>
                  <div className="rounded-2xl rounded-tl-sm bg-slate-100 dark:bg-white/[0.06] px-3 py-2 text-slate-800 dark:text-slate-100">{greeting}</div>
                </div>

                {messages.length === 0 && (
                  <div className="flex flex-wrap gap-1.5 pl-9">
                    {suggestions.map((s) => (
                      <button key={s} onClick={() => send(s)} className="px-2.5 py-1.5 rounded-full border border-indigo-200 dark:border-indigo-500/30 text-[11px] font-semibold text-indigo-700 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-500/10 text-left min-h-0">
                        {s}
                      </button>
                    ))}
                  </div>
                )}

                {messages.map((m, i) => m.role === 'user' ? (
                  <div key={i} className="flex justify-end">
                    <div className="max-w-[85%] rounded-2xl rounded-tr-sm bg-blue-600 dark:bg-sky-500 text-white dark:text-slate-950 px-3 py-2 whitespace-pre-line break-words">{m.content}</div>
                  </div>
                ) : (
                  <div key={i} className="flex gap-2">
                    <div className="w-7 h-7 rounded-full bg-indigo-50 dark:bg-indigo-500/15 flex items-center justify-center shrink-0"><Bot className="w-4 h-4 text-indigo-600 dark:text-indigo-300" /></div>
                    <div className={`max-w-[85%] rounded-2xl rounded-tl-sm px-3 py-2 break-words space-y-0.5 ${
                      m.error ? 'bg-rose-50 text-rose-700 dark:bg-rose-500/10 dark:text-rose-300'
                        : m.flagged ? 'bg-amber-50 text-slate-800 border border-amber-200 dark:bg-amber-500/10 dark:text-slate-100 dark:border-amber-500/30'
                          : 'bg-slate-100 dark:bg-white/[0.06] text-slate-800 dark:text-slate-100'}`}>
                      <RichText text={m.content} />
                    </div>
                  </div>
                ))}

                {sending && (
                  <div className="flex gap-2 items-center pl-9 text-xs text-slate-500 dark:text-slate-400">
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />Đang trả lời...
                  </div>
                )}
                <div ref={endRef} />
              </div>

              <form onSubmit={(e) => { e.preventDefault(); send(); }} className="border-t border-slate-200 dark:border-white/10 p-2.5 space-y-1.5">
                <div className="flex items-end gap-2">
                  <textarea
                    value={input}
                    onChange={(e) => setInput(e.target.value.slice(0, MAX_LEN))}
                    onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } }}
                    rows={1}
                    placeholder="Nhập câu hỏi..."
                    aria-label="Câu hỏi"
                    className="flex-1 resize-none max-h-28 rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-slate-900 px-3 py-2 text-[13px] text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500/40"
                  />
                  <button type="submit" disabled={!input.trim() || sending} aria-label="Gửi" className="p-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 dark:bg-sky-500 dark:text-slate-950 text-white disabled:opacity-40 min-h-0">
                    <Send className="w-4 h-4" />
                  </button>
                </div>
                <p className="flex items-center gap-1 text-[10px] text-slate-400 dark:text-slate-500 px-1">
                  <ShieldCheck className="w-3 h-3" />Chỉ trả lời về dữ liệu bạn có quyền xem. Nội dung được lưu để nhà trường kiểm tra.
                </p>
              </form>
            </>
          )}
        </div>
      )}
    </>
  );
}
