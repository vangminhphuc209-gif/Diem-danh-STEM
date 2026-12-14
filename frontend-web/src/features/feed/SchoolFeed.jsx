import React, { useState, useEffect, useRef, Suspense, lazy } from 'react';
import { useRoleAccess } from '../../hooks/useRoleAccess';
import {
  Heart, Share2, Calendar, Trash2,
  Loader2, Megaphone, Send, School,
  AlertCircle, Sparkles, Clock, RefreshCw,
  CheckSquare, Camera, Settings, HeartHandshake, ArrowUpRight,
  LayoutDashboard, ShieldCheck
} from 'lucide-react';
import { postService } from '../../services/postService';

const AdminPendingRequests = lazy(() =>
  import('../admin/AdminPendingRequests').then((m) => ({ default: m.AdminPendingRequests }))
);
const SchoolMemberManagement = lazy(() =>
  import('../admin/SchoolMemberManagement').then((m) => ({ default: m.SchoolMemberManagement }))
);
const StudentQRCard = lazy(() =>
  import('../student/StudentQRCard').then((m) => ({ default: m.StudentQRCard }))
);
const ParentChildTimeline = lazy(() =>
  import('../parent/ParentChildTimeline').then((m) => ({ default: m.ParentChildTimeline }))
);
const ClassHub = lazy(() =>
  import('../classes/ClassHub').then((m) => ({ default: m.ClassHub }))
);
const HonorBoard = lazy(() =>
  import('../honor/HonorBoard').then((m) => ({ default: m.HonorBoard }))
);
const TrendAnalysis = lazy(() =>
  import('../trends/TrendAnalysis').then((m) => ({ default: m.TrendAnalysis }))
);

function TabLoader() {
  return (
    <div className="bento-card py-16 flex flex-col items-center justify-center gap-3 text-slate-500 dark:text-slate-400">
      <Loader2 className="w-7 h-7 animate-spin text-blue-600 dark:text-sky-400" />
      <span className="text-xs font-medium">Đang tải phân hệ...</span>
    </div>
  );
}

const FALLBACK_TAB_CONFIG = {
  class_attendance: {
    icon: CheckSquare,
    title: 'Điểm Danh Lớp Phụ Trách',
    desc: 'Theo dõi trạng thái đúng giờ, đi muộn, đồng phục và duyệt đơn xin phép của lớp chủ nhiệm theo thời gian thực.',
    view: 'view-attendance',
    cta: 'Mở Bảng Điểm Danh Lớp',
  },
  class_announcements: {
    icon: Megaphone,
    title: 'Thông Báo Lớp Chủ Nhiệm',
    desc: 'Quản lý danh sách lớp, gửi thông báo cho phụ huynh và theo dõi nề nếp từng học sinh trong lớp phụ trách.',
    view: 'view-homeroom',
    cta: 'Mở Không Gian GVCN',
  },
  moderation: {
    icon: HeartHandshake,
    title: 'Duyệt Thảo Luận & Khiếu Nại',
    desc: 'Xem xét các phản hồi, khiếu nại nề nếp và yêu cầu xác minh từ học sinh, phụ huynh trong trường.',
    view: 'view-disputes',
    cta: 'Mở Mục Xử Lý Khiếu Nại',
  },
  teacher_notes: {
    icon: Megaphone,
    title: 'Lời Nhắn & Theo Dõi Từ GVCN',
    desc: 'Xem nhật ký điểm danh, nhận xét nề nếp và gửi đơn xin nghỉ phép trực tiếp đến giáo viên chủ nhiệm.',
    view: 'view-my-attendance',
    cta: 'Xem Chi Tiết Trên Dashboard',
  },
  announcements: {
    icon: Megaphone,
    title: 'Ghim Thông Báo & Điều Hành Toàn Trường',
    desc: 'Truy cập trung tâm điều hành nhanh để xem báo cáo chuyên cần toàn trường và gửi thông báo khẩn.',
    view: 'view-launchpad',
    cta: 'Mở Trung Tâm Điều Hành',
  },
  ai_cameras: {
    icon: Camera,
    title: 'Hệ Thống AI Camera Giám Sát',
    desc: 'Xem luồng camera trực tiếp, kiểm tra trạng thái kết nối các cổng và nhật ký cảnh báo người lạ / che khuất.',
    view: 'view-cameras',
    cta: 'Mở Giám Sát Camera AI',
  },
  settings: {
    icon: Settings,
    title: 'Cấu Hình Quy Định & Giờ Giấc Trường',
    desc: 'Thiết lập khung giờ điểm danh sáng/chiều/tối, quy tắc đồng phục, điểm trừ và mã mời gia nhập trường.',
    view: 'view-config',
    cta: 'Mở Cấu Hình Trường',
  },
};

async function copyToClipboardSafe(text) {
  if (!text) return false;
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Fallback to execCommand below on non-HTTPS or denied clipboard permission
    }
  }
  try {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', '');
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(textarea);
    return ok;
  } catch {
    return false;
  }
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function friendlyTime(dateStr) {
  if (!dateStr) return '';
  const raw = String(dateStr).trim();
  const normalized = /^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}/.test(raw) ? raw.replace(' ', 'T') : raw;
  const now  = new Date();
  const then = new Date(normalized);
  if (Number.isNaN(then.getTime())) return String(dateStr);
  const diffMs  = now - then;
  const diffMin = Math.floor(diffMs / 60000);
  const diffH   = Math.floor(diffMin / 60);
  const diffD   = Math.floor(diffH / 24);

  if (diffMin < 1)  return 'Vừa xong';
  if (diffMin < 60) return `${diffMin} phút trước`;
  if (diffH < 24)   return `${diffH} giờ trước`;
  if (diffD === 1) {
    const hhmm = then.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
    return `Hôm qua lúc ${hhmm}`;
  }
  return then.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });
}

function getInitials(name = '') {
  return name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?';
}

const ROLE_AVATAR = {
  HEADMASTER:     'from-rose-500 to-red-600',
  VICE_PRINCIPAL: 'from-rose-500 to-red-600',
  SCHOOL_ADMIN:   'from-rose-500 to-red-600',
  TEACHER:        'from-violet-500 to-purple-600',
  INSPECTOR:      'from-orange-500 to-amber-500',
  STUDENT:        'from-sky-500 to-blue-600',
  PARENT:         'from-emerald-500 to-teal-500',
  ADMIN:          'from-red-600 to-pink-600',
  PLATFORM_ADMIN: 'from-red-600 to-pink-600',
};

const ROLE_TAG = {
  HEADMASTER:     { label: 'Hiệu Trưởng',     cls: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:text-rose-400 dark:border-rose-500/30' },
  VICE_PRINCIPAL: { label: 'Phó Hiệu Trưởng', cls: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:text-rose-400 dark:border-rose-500/30' },
  SCHOOL_ADMIN:   { label: 'Quản Lý',         cls: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/15 dark:text-rose-400 dark:border-rose-500/30' },
  TEACHER:        { label: 'Giáo Viên',       cls: 'bg-violet-50 text-violet-700 border-violet-200 dark:bg-violet-500/15 dark:text-violet-400 dark:border-violet-500/30' },
  INSPECTOR:      { label: 'Giám Thị',        cls: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:text-amber-400 dark:border-amber-500/30' },
  STUDENT:        { label: 'Học Sinh',        cls: 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-500/15 dark:text-sky-400 dark:border-sky-500/30' },
  PARENT:         { label: 'Phụ Huynh',       cls: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-400 dark:border-emerald-500/30' },
  ADMIN:          { label: 'Super Admin',     cls: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-red-500/15 dark:text-red-400 dark:border-red-500/30' },
  PLATFORM_ADMIN: { label: 'Super Admin',     cls: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-red-500/15 dark:text-red-400 dark:border-red-500/30' },
};

// ─── Skeleton Loader ──────────────────────────────────────────────────────────
function PostSkeleton() {
  return (
    <div className="bento-card p-6 space-y-4 animate-pulse">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-full bg-slate-200 dark:bg-white/10" />
        <div className="flex-1 space-y-2">
          <div className="h-3 w-32 bg-slate-200 dark:bg-white/10 rounded-full" />
          <div className="h-2.5 w-20 bg-slate-100 dark:bg-white/5 rounded-full" />
        </div>
      </div>
      <div className="space-y-2">
        <div className="h-3 bg-slate-200 dark:bg-white/10 rounded-full w-full" />
        <div className="h-3 bg-slate-200 dark:bg-white/10 rounded-full w-5/6" />
        <div className="h-3 bg-slate-200 dark:bg-white/10 rounded-full w-3/4" />
      </div>
      <div className="flex gap-4 pt-2 border-t border-slate-200/70 dark:border-white/5">
        <div className="h-3 w-16 bg-slate-100 dark:bg-white/5 rounded-full" />
        <div className="h-3 w-20 bg-slate-100 dark:bg-white/5 rounded-full" />
        <div className="h-3 w-12 bg-slate-100 dark:bg-white/5 rounded-full ml-auto" />
      </div>
    </div>
  );
}

// ─── Empty State ──────────────────────────────────────────────────────────────
function EmptyFeedState({ canPost }) {
  return (
    <div className="bento-card flex flex-col items-center justify-center py-16 px-6 space-y-5 text-center">
      <div className="w-16 h-16 rounded-2xl bg-blue-50 dark:bg-sky-500/10 border border-blue-200 dark:border-sky-500/25 flex items-center justify-center">
        <Megaphone className="w-8 h-8 text-blue-600 dark:text-sky-400" />
      </div>

      <div className="space-y-2 max-w-sm">
        <h4 className="font-heading text-base font-bold text-slate-900 dark:text-white flex items-center justify-center gap-2">
          <span>Bảng tin đang chờ bạn!</span>
          <Sparkles className="w-4 h-4 text-amber-500 shrink-0" />
        </h4>
        <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
          {canPost
            ? 'Hãy là người đầu tiên đăng thông báo để kết nối với toàn trường.'
            : 'Thầy cô và Ban Giám Hiệu sẽ sớm gửi thông báo mới nhất tại đây.'}
        </p>
      </div>

      {canPost && (
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-blue-50 dark:bg-sky-500/10 border border-blue-200 dark:border-sky-500/25 text-blue-700 dark:text-sky-400 text-xs font-semibold">
          <Megaphone className="w-3.5 h-3.5" />
          Soạn thông báo đầu tiên ngay bên trên
        </div>
      )}
    </div>
  );
}

// ─── Post Card ────────────────────────────────────────────────────────────────
function PostCard({ post, currentUser, onLike, onDelete }) {
  const [likeAnim, setLikeAnim] = useState(false);
  const [copied, setCopied]     = useState(false);

  const canDelete =
    ['ADMIN', 'PLATFORM_ADMIN', 'HEADMASTER', 'VICE_PRINCIPAL'].includes(currentUser?.role) ||
    (currentUser?.id && post.authorId === currentUser?.id);

  const role       = post.authorRole || 'STUDENT';
  const avatarGrad = ROLE_AVATAR[role] || ROLE_AVATAR.STUDENT;
  const tagConf    = ROLE_TAG[role] || ROLE_TAG.STUDENT;
  const isLiked    = post.isLiked ?? post.liked ?? false;
  const likesCount = post.likesCount ?? post.likes ?? 0;

  const handleLike = () => {
    setLikeAnim(true);
    onLike(post.id);
    setTimeout(() => setLikeAnim(false), 300);
  };

  const handleShare = async () => {
    const ok = await copyToClipboardSafe(window.location.href);
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const rawContent = String(post.content || '');
  const isUrgentPost = Boolean(post.urgent) || rawContent.startsWith('🚨 [KHẨN CẤP]');
  const cleanContent = rawContent.replace(/^🚨\s*\[KHẨN CẤP\]\s*/i, '');

  return (
    <article
      className={`bento-card bento-card-hover overflow-hidden ${
        isUrgentPost
          ? 'border-l-4 border-l-rose-600 dark:border-l-rose-500 ring-1 ring-rose-500/15'
          : ''
      }`}
    >
      {isUrgentPost && (
        <div className="px-5 sm:px-6 py-2 bg-rose-50/90 dark:bg-rose-500/15 border-b border-rose-200/70 dark:border-rose-500/20 flex items-center gap-2 text-xs font-bold text-rose-700 dark:text-rose-300">
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          <span>Thông báo khẩn toàn trường</span>
        </div>
      )}
      <div className="p-5 sm:p-6 space-y-4">
        {/* Author Row */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${avatarGrad} flex items-center justify-center text-white text-sm font-extrabold shadow-sm shrink-0`}>
              {post.avatarText || getInitials(post.author)}
            </div>
            <div>
              <h4 className="font-heading text-sm font-bold text-slate-900 dark:text-white leading-none">{post.author}</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 flex items-center gap-1.5">
                <Clock className="w-3 h-3 text-slate-400" />
                <span>{friendlyTime(post.createdAt || post.timeText)}</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <span className={`px-2.5 py-0.5 rounded-md text-[10px] font-bold border ${tagConf.cls}`}>
              {post.roleTag || tagConf.label}
            </span>
            {canDelete && (
              <button
                type="button"
                onClick={() => onDelete(post.id)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-500/10 transition min-h-0"
                title="Xóa bài viết"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Text Content */}
        <p className="text-sm text-slate-700 dark:text-slate-200 leading-relaxed whitespace-pre-wrap">{cleanContent}</p>
      </div>

      {/* Card Actions Footer */}
      <div className="px-5 sm:px-6 py-3 border-t border-slate-200/70 dark:border-white/[0.06] bg-slate-50/60 dark:bg-white/[0.02] flex items-center justify-between">
        <button
          type="button"
          onClick={handleLike}
          className={`flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-xl transition-all duration-150 min-h-0 ${
            isLiked
              ? 'text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-500/15'
              : 'text-slate-500 dark:text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-500/10'
          }`}
        >
          <Heart
            className={`w-4 h-4 transition-transform duration-200 ${
              likeAnim ? 'scale-125 fill-rose-500' : isLiked ? 'fill-rose-500' : ''
            }`}
          />
          <span>{likesCount}</span>
        </button>

        <button
          type="button"
          onClick={handleShare}
          className="flex items-center gap-1.5 text-xs font-medium text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white px-3 py-1.5 rounded-xl hover:bg-slate-200/60 dark:hover:bg-white/[0.06] transition min-h-0"
        >
          <Share2 className="w-3.5 h-3.5" />
          <span>{copied ? 'Đã sao chép!' : 'Chia sẻ'}</span>
        </button>
      </div>
    </article>
  );
}

// ─── Compose Box ─────────────────────────────────────────────────────────────
function ComposeBox({ currentUser, onPost }) {
  const [text, setText]             = useState('');
  const [urgent, setUrgent]         = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError]           = useState('');
  const textareaRef = useRef(null);

  const role       = currentUser?.role || 'TEACHER';
  const avatarGrad = ROLE_AVATAR[role] || ROLE_AVATAR.TEACHER;
  const authorName = currentUser?.fullName || currentUser?.username || 'Giáo Viên';

  const MAX_CHARS = 1000;
  const remaining = MAX_CHARS - text.length;
  const isOverLimit = remaining < 0;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!text.trim() || submitting || isOverLimit) return;

    setSubmitting(true);
    setError('');
    try {
      await onPost(text.trim(), urgent);
      setText('');
      setUrgent(false);
      if (textareaRef.current) textareaRef.current.style.height = 'auto';
    } catch (err) {
      setError(typeof err === 'string' ? err : err?.message || 'Lỗi đăng tin.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleInput = (e) => {
    setText(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = `${e.target.scrollHeight}px`;
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="bento-card overflow-hidden focus-within:border-blue-500/50 dark:focus-within:border-sky-400/50"
    >
      <div className="p-4 sm:p-5 flex gap-3.5">
        <div className={`w-10 h-10 rounded-full bg-gradient-to-br ${avatarGrad} flex items-center justify-center text-white text-xs font-extrabold shadow-md shrink-0`}>
          {getInitials(authorName)}
        </div>

        <textarea
          ref={textareaRef}
          rows={2}
          value={text}
          onChange={handleInput}
          className="w-full bg-transparent text-sm text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none resize-none leading-relaxed overflow-hidden"
          placeholder="Soạn thông báo chính thức hoặc chia sẻ tin tức mới với toàn trường..."
        />
      </div>

      <div className="px-4 sm:px-5 py-3 border-t border-slate-200/70 dark:border-white/[0.06] bg-slate-50/70 dark:bg-black/20 flex items-center gap-2">
        <button
          type="button"
          onClick={() => setUrgent((u) => !u)}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-[11px] font-semibold transition-all duration-150 min-h-0 ${
            urgent
              ? 'bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-500/20 dark:text-rose-400 dark:border-rose-500/30'
              : 'text-slate-500 dark:text-slate-400 hover:text-amber-600 dark:hover:text-amber-400 hover:bg-amber-50 dark:hover:bg-amber-500/10'
          }`}
          title="Đánh dấu thông báo gấp"
        >
          <AlertCircle className="w-3.5 h-3.5" />
          {urgent ? 'Thông báo gấp' : 'Gấp?'}
        </button>

        <span className={`text-[11px] font-mono ml-1 ${isOverLimit ? 'text-rose-600 dark:text-rose-400' : remaining < 50 ? 'text-amber-600 dark:text-amber-400' : 'text-slate-400'}`}>
          {remaining}
        </span>

        {error && <span className="text-[11px] text-rose-600 dark:text-rose-400 truncate max-w-[140px]">{error}</span>}

        <button
          type="submit"
          disabled={!text.trim() || submitting || isOverLimit}
          className="ml-auto flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-700 hover:bg-blue-800 dark:bg-sky-500 dark:hover:bg-sky-400 dark:text-slate-950 disabled:opacity-40 disabled:cursor-not-allowed text-white text-xs font-bold shadow-md shadow-blue-700/20 dark:shadow-sky-500/20 transition-all duration-150 min-h-0"
        >
          {submitting ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <Send className="w-3.5 h-3.5" />
          )}
          {submitting ? 'Đang đăng...' : 'Đăng Tin'}
        </button>
      </div>
    </form>
  );
}

// ─── SchoolFeed (Main) ────────────────────────────────────────────────────────
export function SchoolFeed({ currentUser, onOpenSearchSchool }) {
  const { tabs } = useRoleAccess(currentUser?.role || 'STUDENT');
  const [activeTab, setActiveTab] = useState(tabs[0]?.id || 'feed');
  const [posts, setPosts]         = useState([]);
  const [loading, setLoading]     = useState(false);
  const [feedError, setFeedError] = useState('');

  const schoolId  = currentUser?.school_id || currentUser?.schoolId;
  const hasSchool = !!schoolId;
  const canPost   = ['TEACHER', 'SCHOOL_ADMIN', 'HEADMASTER', 'VICE_PRINCIPAL', 'ADMIN', 'PLATFORM_ADMIN', 'INSPECTOR'].includes(currentUser?.role);

  useEffect(() => {
    if (!tabs.some((t) => t.id === activeTab)) {
      setActiveTab(tabs[0]?.id || 'feed');
    }
  }, [tabs, activeTab]);

  const fetchPosts = async () => {
    if (!schoolId) return;
    setLoading(true);
    setFeedError('');
    try {
      const res = await postService.getPosts(schoolId);
      if (res?.status === 'success' && Array.isArray(res.data)) {
        setPosts(res.data);
      }
    } catch (err) {
      console.error('Error fetching posts:', err);
      setFeedError(err?.message || 'Không thể tải bảng tin trường học.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchPosts(); }, [schoolId]);

  const handlePost = async (contentOrObj, urgentFlag) => {
    let content = '';
    let urgent = false;
    if (typeof contentOrObj === 'object' && contentOrObj !== null) {
      content = contentOrObj.content || '';
      urgent = !!contentOrObj.isUrgent;
    } else {
      content = String(contentOrObj || '');
      urgent = !!urgentFlag;
    }

    content = content.trim();
    if (!content) return;

    const finalContent = urgent && !content.startsWith('🚨 [KHẨN CẤP]')
      ? `🚨 [KHẨN CẤP] ${content}`
      : content;

    const res = await postService.createPost(finalContent, schoolId, { urgent });
    if (res?.status === 'success' && res.data) {
      setPosts((prev) => [res.data, ...prev]);
    } else {
      throw new Error(res?.detail || res?.message || 'Không thể đăng bài.');
    }
  };

  const handleLike = async (postId) => {
    setPosts((prev) => prev.map((p) => {
      if (p.id !== postId) return p;
      const wasLiked = p.isLiked ?? p.liked ?? false;
      const nextLiked = !wasLiked;
      const prevCount = p.likesCount ?? p.likes ?? 0;
      const nextCount = nextLiked ? prevCount + 1 : Math.max(0, prevCount - 1);
      return { ...p, liked: nextLiked, isLiked: nextLiked, likes: nextCount, likesCount: nextCount };
    }));
    try {
      const res = await postService.toggleLike(postId);
      if (res?.status === 'success') {
        setPosts((prev) => prev.map((p) =>
          p.id === postId
            ? { ...p, liked: res.liked, isLiked: res.liked, likes: res.likes, likesCount: res.likes }
            : p
        ));
      }
    } catch {}
  };

  const handleDelete = async (postId) => {
    if (!window.confirm('Xóa bài đăng này?')) return;
    try {
      await postService.deletePost(postId);
      setPosts((prev) => prev.filter((p) => p.id !== postId));
    } catch (err) {
      alert(err.message || 'Lỗi khi xóa bài viết.');
    }
  };

  const displayName = currentUser?.fullName || currentUser?.full_name || currentUser?.username || 'Thành viên';
  const schoolName = currentUser?.school_name || currentUser?.schoolName || (hasSchool ? `Trường #${schoolId}` : 'Chưa chọn trường');
  const memberCode = currentUser?.memberCode || currentUser?.user_code || currentUser?.student_code;
  const roleBadge = ROLE_TAG[currentUser?.role] || ROLE_TAG.STUDENT;

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-5">
      {/* Campus Workspace Header Strip */}
      {hasSchool && (
        <div className="bento-card p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-slate-200/90 dark:border-white/10">
          <div className="flex items-center gap-3.5 min-w-0">
            <div className="w-11 h-11 rounded-2xl bg-[#1E40AF] dark:bg-sky-500 flex items-center justify-center text-white dark:text-slate-950 shadow-sm shrink-0">
              <School className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="font-heading text-base sm:text-lg font-extrabold text-slate-900 dark:text-white truncate">
                  {schoolName}
                </h2>
                <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold border ${roleBadge.cls}`}>
                  {roleBadge.label}
                </span>
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5 flex items-center gap-2 flex-wrap">
                <span>Xin chào, <strong className="text-slate-800 dark:text-slate-200">{displayName}</strong></span>
                {memberCode && (
                  <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-white/[0.06] text-[#1E40AF] dark:text-sky-300 font-semibold">
                    {memberCode}
                  </span>
                )}
              </p>
            </div>
          </div>

          <a
            href={`/app/index.html?school_id=${schoolId}`}
            className="self-start sm:self-auto inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200/80 dark:bg-white/[0.06] dark:hover:bg-white/[0.12] border border-slate-200/90 dark:border-white/10 text-xs font-bold text-[#1E40AF] dark:text-sky-300 transition shrink-0 min-h-[40px]"
          >
            <LayoutDashboard className="w-4 h-4" />
            <span>Mở Bảng điều khiển &amp; Camera</span>
          </a>
        </div>
      )}

      {/* Onboarding Banner */}
      {!hasSchool && (
        <div className="bento-card relative overflow-hidden p-5 sm:p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-blue-200 dark:border-sky-500/25">
          <div className="absolute inset-0 bg-gradient-to-r from-blue-500/5 via-indigo-500/5 to-cyan-500/5 pointer-events-none" />
          <div className="relative space-y-1.5">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 dark:bg-sky-500/15 dark:border-sky-500/30 dark:text-sky-400 text-[11px] font-bold">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Bước tiếp theo</span>
            </span>
            <h3 className="font-heading text-base font-bold text-slate-900 dark:text-white">Bạn chưa tham gia trường học nào</h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 max-w-md leading-relaxed">
              Tìm kiếm và chọn ngôi trường của bạn để xem bảng tin, thời khóa biểu và đồng bộ điểm danh AI Camera.
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenSearchSchool}
            className="relative shrink-0 flex items-center gap-2 px-4 py-2.5 rounded-xl bg-orange-600 hover:bg-orange-700 dark:bg-amber-500 dark:hover:bg-amber-400 dark:text-slate-950 text-white text-xs font-bold shadow-lg shadow-orange-600/20 dark:shadow-amber-500/25 transition-all duration-150"
          >
            <School className="w-4 h-4" />
            Tìm &amp; Tham Gia Trường
          </button>
        </div>
      )}

      {/* Pending Review Banner */}
      {hasSchool && currentUser?.verified_status === 'PENDING_REVIEW' && (
        <div className="bento-card relative overflow-hidden p-5 sm:p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-amber-200 dark:border-amber-500/30">
          <div className="absolute inset-0 bg-gradient-to-r from-amber-500/5 to-orange-500/5 pointer-events-none" />
          <div className="relative space-y-1.5">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-500/15 dark:border-amber-500/30 dark:text-amber-400 text-[11px] font-bold">
              <Clock className="w-3.5 h-3.5" />
              <span>Đang Chờ Ban Giám Hiệu Phê Duyệt</span>
            </span>
            <h3 className="font-heading text-base font-bold text-slate-900 dark:text-white">Yêu cầu gia nhập trường đang được xử lý</h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 max-w-md leading-relaxed">
              Mã định danh tự động:{' '}
              <code className="text-amber-700 dark:text-amber-400 font-mono font-semibold">
                {currentUser?.user_code || currentUser?.student_code || `ID-${currentUser?.id}`}
              </code>
              . Sau khi Hiệu trưởng phê duyệt, tài khoản của bạn sẽ được kích hoạt chính thức.
            </p>
          </div>
          {onOpenSearchSchool && (
            <button
              type="button"
              onClick={onOpenSearchSchool}
              className="relative shrink-0 text-xs text-blue-600 dark:text-sky-400 font-semibold hover:underline"
            >
              Chọn trường khác
            </button>
          )}
        </div>
      )}

      {/* Role Navigation Tabs (Sticky Segmented Academic Bar) */}
      <div className="sticky top-[68px] z-30 edusams-glass rounded-2xl p-1.5 flex gap-1.5 overflow-x-auto scrollbar-none">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              type="button"
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-3.5 sm:px-4 py-2 rounded-xl text-xs font-semibold transition-all duration-150 whitespace-nowrap shrink-0 min-h-[40px] ${
                active
                  ? 'bg-[#1E40AF] dark:bg-sky-500 text-white dark:text-slate-950 shadow-sm shadow-blue-900/15 dark:shadow-sky-500/20'
                  : 'text-slate-600 dark:text-slate-300 hover:bg-slate-200/60 dark:hover:bg-white/[0.06] hover:text-slate-950 dark:hover:text-white'
              }`}
            >
              {Icon && <Icon className="w-3.5 h-3.5" />}
              {tab.label}
            </button>
          );
        })}
      </div>

      <Suspense fallback={<TabLoader />}>
        {/* ── Approvals Tab ── */}
        {activeTab === 'approvals' && (
          <AdminPendingRequests schoolId={schoolId} />
        )}

        {/* ── Members Management Tab ── */}
        {activeTab === 'members' && (
          <SchoolMemberManagement schoolId={schoolId} currentUser={currentUser} />
        )}

        {/* ── Feed Tab ── */}
        {activeTab === 'feed' && (
          <div className="space-y-4">
            {canPost && <ComposeBox currentUser={currentUser} onPost={handlePost} />}

            {feedError && (
              <div className="bento-card p-4 border-rose-200 dark:border-rose-500/30 bg-rose-50/80 dark:bg-rose-500/10 flex items-center justify-between gap-3 text-xs text-rose-700 dark:text-rose-300">
                <div className="flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0 text-rose-600 dark:text-rose-400" />
                  <span>{feedError}</span>
                </div>
                <button
                  type="button"
                  onClick={fetchPosts}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-semibold shrink-0 min-h-0"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  Thử lại
                </button>
              </div>
            )}

            {loading ? (
              <div className="space-y-4">
                <PostSkeleton />
                <PostSkeleton />
                <PostSkeleton />
              </div>
            ) : posts.length === 0 ? (
              <EmptyFeedState canPost={canPost} />
            ) : (
              <div className="space-y-4">
                {posts.map((post) => (
                  <PostCard
                    key={post.id}
                    post={post}
                    currentUser={currentUser}
                    onLike={handleLike}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {/* ── Attendance History Tab — Student QR Card ── */}
        {activeTab === 'attendance_history' && (
          <StudentQRCard currentUser={currentUser} />
        )}

        {/* ── Child Attendance Tab — Parent Timeline ── */}
        {activeTab === 'child_attendance' && (
          <ParentChildTimeline currentUser={currentUser} />
        )}

        {/* ── Classes & Discussion Tab — Class Hub ── */}
        {activeTab === 'classes' && (
          <ClassHub currentUser={currentUser} />
        )}

        {/* ── Honor Board Tab ── */}
        {activeTab === 'honor' && (
          <HonorBoard currentUser={currentUser} />
        )}

        {/* ── Trend Analysis Tab ── */}
        {activeTab === 'trends' && (
          <TrendAnalysis currentUser={currentUser} />
        )}

        {/* ── Deep-linked Dashboard Views for Role Tabs ── */}
        {!['approvals', 'members', 'feed', 'attendance_history', 'child_attendance', 'classes', 'honor', 'trends'].includes(activeTab) && (() => {
          const conf = FALLBACK_TAB_CONFIG[activeTab] || {};
          const TabIcon = conf.icon || tabs.find((t) => t.id === activeTab)?.icon || Calendar;
          const title = conf.title || tabs.find((t) => t.id === activeTab)?.label || activeTab;
          const desc = conf.desc || 'Tính năng này được quản lý đầy đủ trên trang Dashboard Chuyên Sâu theo phân quyền của bạn.';
          const viewQuery = conf.view ? `&view=${encodeURIComponent(conf.view)}` : '';
          const targetHref = `/app/index.html?school_id=${schoolId || 1}${viewQuery}`;
          return (
            <div className="bento-card p-8 text-center space-y-4">
              <div className="w-14 h-14 rounded-2xl bg-indigo-50 dark:bg-indigo-500/10 border border-indigo-200 dark:border-indigo-500/20 flex items-center justify-center mx-auto">
                <TabIcon className="w-7 h-7 text-indigo-600 dark:text-indigo-400" />
              </div>
              <div className="space-y-1.5">
                <h4 className="font-heading text-base font-bold text-slate-900 dark:text-white">
                  {title}
                </h4>
                <p className="text-xs text-slate-600 dark:text-slate-300 max-w-md mx-auto leading-relaxed">
                  {desc}
                </p>
              </div>
              <a
                href={targetHref}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 hover:opacity-95 text-white text-xs font-bold shadow-lg shadow-indigo-500/25 transition"
              >
                <span>{conf.cta || 'Mở Dashboard Chuyên Sâu'}</span>
                <ArrowUpRight className="w-4 h-4" />
              </a>
            </div>
          );
        })()}
      </Suspense>
    </div>
  );
}
