import React, { useState, useEffect } from 'react';
import {
  Users, Search, RefreshCw, Edit3, Key, Lock, Unlock,
  Phone, Mail, CheckCircle2, AlertCircle,
  UserCheck, ChevronLeft, ChevronRight, Loader2, Trash2, UserMinus, Clock
} from 'lucide-react';
import { userService } from '../../services/userService';
import { Button } from '../../components/common/Button';
import { Modal } from '../../components/common/Modal';

const PAGE_LIMIT = 50;

const ROLE_BADGES = {
  HEADMASTER: { label: 'Hiệu Trưởng', color: 'bg-rose-50 border-rose-200 text-rose-700 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  VICE_PRINCIPAL: { label: 'Phó Hiệu Trưởng', color: 'bg-rose-50 border-rose-200 text-rose-700 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  SCHOOL_ADMIN: { label: 'Quản Lý', color: 'bg-rose-50 border-rose-200 text-rose-700 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-rose-400' },
  TEACHER: { label: 'Giáo Viên', color: 'bg-violet-50 border-violet-200 text-violet-700 dark:bg-violet-500/15 dark:border-violet-500/30 dark:text-violet-400' },
  INSPECTOR: { label: 'Giám Thị', color: 'bg-orange-50 border-orange-200 text-orange-700 dark:bg-orange-500/15 dark:border-orange-500/30 dark:text-orange-400' },
  PARENT: { label: 'Phụ Huynh', color: 'bg-emerald-50 border-emerald-200 text-emerald-700 dark:bg-emerald-500/15 dark:border-emerald-500/30 dark:text-emerald-400' },
  STUDENT: { label: 'Học Sinh', color: 'bg-sky-50 border-sky-200 text-sky-700 dark:bg-sky-500/15 dark:border-sky-500/30 dark:text-sky-400' },
  ADMIN: { label: 'Super Admin', color: 'bg-red-50 border-red-200 text-red-700 dark:bg-red-500/15 dark:border-red-500/30 dark:text-red-400' },
  PLATFORM_ADMIN: { label: 'Super Admin', color: 'bg-red-50 border-red-200 text-red-700 dark:bg-red-500/15 dark:border-red-500/30 dark:text-red-400' },
};

export function SchoolMemberManagement({ schoolId, currentUser }) {
  const userRole = (currentUser?.role || '').toUpperCase();
  const isAdmin = userRole === 'ADMIN' || userRole === 'PLATFORM_ADMIN';

  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRole, setSelectedRole] = useState('ALL');
  const [selectedStatus, setSelectedStatus] = useState('ALL');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  // Edit Modal State
  const [editingUser, setEditingUser] = useState(null);
  const [editFormData, setEditFormData] = useState({
    full_name: '',
    phone: '',
    email: '',
    dob: '',
    gender: 'Nam',
    role: 'TEACHER',
    status: 'ACTIVE',
  });
  const [editLoading, setEditLoading] = useState(false);
  const [editError, setEditError] = useState('');
  const [editSuccess, setEditSuccess] = useState('');

  // Reset Password Modal State
  const [resetPwUser, setResetPwUser] = useState(null);
  const [newPassword, setNewPassword] = useState('123456');
  const [pwLoading, setPwLoading] = useState(false);
  const [pwError, setPwError] = useState('');
  const [pwSuccess, setPwSuccess] = useState('');

  // Unused Accounts Cleanup State
  const [activeView, setActiveView] = useState('MEMBERS'); // MEMBERS | UNUSED
  const [unusedUsers, setUnusedUsers] = useState([]);
  const [unusedLoading, setUnusedLoading] = useState(false);

  // Admin Delete-All & Grade 10 Account Table State
  const [deleteAllLoading, setDeleteAllLoading] = useState(false);
  const [gradeModalOpen, setGradeModalOpen] = useState(false);
  const [gradeLoading, setGradeLoading] = useState(false);
  const [gradeAccounts, setGradeAccounts] = useState([]);
  const [gradeSummary, setGradeSummary] = useState(null);
  const [resetExistingGradePw, setResetExistingGradePw] = useState(false);
  const [gradeError, setGradeError] = useState('');
  const [unusedFilters, setUnusedFilters] = useState({
    inactive_days: 90,
    never_logged_in_only: false,
    include_never_logged_in: true,
    include_suspended: true,
    role: 'ALL',
  });
  const [selectedUnusedIds, setSelectedUnusedIds] = useState([]);
  const [bulkDeleteLoading, setBulkDeleteLoading] = useState(false);
  const [unusedFeedback, setUnusedFeedback] = useState({ type: '', text: '' });

  const fetchUsers = async () => {
    if (!schoolId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setFetchError('');
    try {
      const params = {
        page,
        limit: PAGE_LIMIT,
      };
      if (selectedRole !== 'ALL') params.role = selectedRole;
      if (selectedStatus !== 'ALL') params.status = selectedStatus;
      if (searchQuery.trim()) params.q = searchQuery.trim();

      const res = await userService.getSchoolUsers(schoolId, params);
      if (res?.status === 'success') {
        setUsers(res.users || []);
        setTotal(res.total || 0);
      } else {
        setFetchError(res?.message || 'Không thể tải danh sách thành viên.');
      }
    } catch (err) {
      console.error('Lỗi khi tải danh sách thành viên:', err);
      setFetchError(err?.message || 'Không thể kết nối máy chủ để tải danh sách thành viên.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchUsers();
    }, 250);
    return () => clearTimeout(timer);
  }, [schoolId, selectedRole, selectedStatus, searchQuery, page]);

  const fetchUnusedUsers = async () => {
    if (!schoolId) return;
    setUnusedLoading(true);
    setUnusedFeedback({ type: '', text: '' });
    try {
      const res = await userService.getUnusedSchoolUsers(schoolId, unusedFilters);
      if (res?.status === 'success') {
        setUnusedUsers(res.users || []);
        setSelectedUnusedIds([]);
      }
    } catch (err) {
      setUnusedFeedback({
        type: 'error',
        text: err.message || 'Không thể tải danh sách tài khoản không sử dụng.',
      });
    } finally {
      setUnusedLoading(false);
    }
  };

  useEffect(() => {
    if (activeView === 'UNUSED') {
      fetchUnusedUsers();
    }
  }, [schoolId, activeView, unusedFilters]);

  const handleDeleteSingleUser = async (user, fromUnusedView = false) => {
    if (
      !window.confirm(
        `Bạn có chắc muốn XÓA VĨNH VIỄN tài khoản "${user.full_name}" (@${user.username})?\nHành động này không thể hoàn tác.`
      )
    ) {
      return;
    }
    try {
      const res = await userService.deleteSchoolUser(schoolId, user.id);
      if (res?.status === 'success') {
        setUsers((prev) => prev.filter((u) => u.id !== user.id));
        setTotal((prev) => Math.max(0, prev - 1));
        setUnusedUsers((prev) => prev.filter((u) => u.id !== user.id));
        setSelectedUnusedIds((prev) => prev.filter((id) => id !== user.id));
        if (fromUnusedView) {
          setUnusedFeedback({
            type: 'success',
            text: res.message || `Đã xóa tài khoản "${user.full_name}".`,
          });
        }
      }
    } catch (err) {
      if (fromUnusedView) {
        setUnusedFeedback({ type: 'error', text: err.message || 'Lỗi khi xóa tài khoản.' });
      } else {
        alert(err.message || 'Lỗi khi xóa tài khoản.');
      }
    }
  };

  const toggleSelectUnused = (userId) => {
    setSelectedUnusedIds((prev) =>
      prev.includes(userId) ? prev.filter((id) => id !== userId) : [...prev, userId]
    );
  };

  const toggleSelectAllUnused = () => {
    if (selectedUnusedIds.length === unusedUsers.length && unusedUsers.length > 0) {
      setSelectedUnusedIds([]);
    } else {
      setSelectedUnusedIds(unusedUsers.map((u) => u.id));
    }
  };

  const handleBulkDeleteUnused = async () => {
    if (selectedUnusedIds.length === 0) return;
    if (
      !window.confirm(
        `Bạn có chắc muốn XÓA VĨNH VIỄN ${selectedUnusedIds.length} tài khoản không sử dụng đã chọn?\nHành động này không thể hoàn tác.`
      )
    ) {
      return;
    }
    setBulkDeleteLoading(true);
    setUnusedFeedback({ type: '', text: '' });
    try {
      const res = await userService.bulkDeleteUnusedUsers(schoolId, selectedUnusedIds);
      if (res?.status === 'success') {
        const deletedSet = new Set(res.deleted_ids || []);
        setUnusedUsers((prev) => prev.filter((u) => !deletedSet.has(u.id)));
        setUsers((prev) => prev.filter((u) => !deletedSet.has(u.id)));
        setTotal((prev) => Math.max(0, prev - deletedSet.size));
        setSelectedUnusedIds([]);
        setUnusedFeedback({
          type: 'success',
          text: res.message || `Đã xóa ${res.deleted_count} tài khoản thành công.`,
        });
      }
    } catch (err) {
      setUnusedFeedback({
        type: 'error',
        text: err.message || 'Lỗi khi xóa hàng loạt tài khoản.',
      });
    } finally {
      setBulkDeleteLoading(false);
    }
  };

  const handleDeleteAllAccounts = async () => {
    if (!isAdmin) return;
    const confirmText = window.prompt(
      'CẢNH BÁO: Thao tác này sẽ XÓA VĨNH VIỄN toàn bộ tài khoản thành viên (Giáo viên, Giám thị, Phụ huynh, Học sinh, Hiệu trưởng) trong trường này (chỉ giữ lại tài khoản Admin).\n\nNhập "XOA TAT CA" để xác nhận:'
    );
    if (confirmText !== 'XOA TAT CA') return;

    setDeleteAllLoading(true);
    try {
      const res = await userService.deleteAllSchoolUsers(schoolId, 'ALL');
      window.alert(res?.message || `Đã xóa ${res?.deleted_count || 0} tài khoản.`);
      fetchUsers();
      if (activeView === 'UNUSED') fetchUnusedUsers();
    } catch (err) {
      window.alert(err?.message || err?.detail || 'Lỗi khi xóa toàn bộ tài khoản.');
    } finally {
      setDeleteAllLoading(false);
    }
  };

  const handleGenerateGrade10Accounts = async (resetPw = resetExistingGradePw) => {
    setGradeModalOpen(true);
    setGradeLoading(true);
    setGradeError('');
    try {
      const res = await userService.generateGradeAccounts(schoolId, {
        grade_level: 10,
        reset_existing_passwords: resetPw,
      });
      setGradeAccounts(res?.accounts || []);
      setGradeSummary(res || null);
      fetchUsers();
    } catch (err) {
      setGradeError(err?.message || err?.detail || 'Không thể tạo bảng tài khoản học sinh lớp 10.');
    } finally {
      setGradeLoading(false);
    }
  };

  const handleExportGradeCsv = () => {
    if (!gradeAccounts.length) return;
    const header = ['STT', 'Ma HS', 'Ho Ten', 'Lop', 'Ten Dang Nhap', 'Mat Khau', 'Trang Thai'];
    const rows = gradeAccounts.map((a) => [
      a.stt,
      a.student_code,
      a.full_name,
      a.class_name,
      a.username,
      a.password,
      a.status,
    ]);
    const csv = '\uFEFF' + [header, ...rows]
      .map((r) => r.map((v) => `"${String(v ?? '').replace(/"/g, '""')}"`).join(','))
      .join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `bang_tai_khoan_khoi_10_truong_${schoolId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Open Edit Modal
  const handleOpenEdit = (user) => {
    setEditingUser(user);
    setEditFormData({
      full_name: user.full_name || '',
      phone: user.phone || '',
      email: user.email || '',
      dob: user.dob || '',
      gender: user.gender || 'Nam',
      role: user.role || 'TEACHER',
      status: user.status || 'ACTIVE',
    });
    setEditError('');
    setEditSuccess('');
  };

  // Submit Edit Form
  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!editingUser) return;
    setEditLoading(true);
    setEditError('');
    setEditSuccess('');

    try {
      const res = await userService.updateSchoolUser(schoolId, editingUser.id, editFormData);
      if (res?.status === 'success') {
        setEditSuccess(res.message || 'Cập nhật thành công!');
        // Update local state
        setUsers((prev) =>
          prev.map((u) => (u.id === editingUser.id ? { ...u, ...res.user } : u))
        );
        setTimeout(() => {
          setEditingUser(null);
          setEditSuccess('');
        }, 1000);
      }
    } catch (err) {
      setEditError(err.message || 'Lỗi cập nhật thông tin thành viên.');
    } finally {
      setEditLoading(false);
    }
  };

  // Toggle User Status
  const handleToggleStatus = async (user) => {
    const nextStatus = user.status === 'ACTIVE' ? 'SUSPENDED' : 'ACTIVE';
    const actionLabel = nextStatus === 'ACTIVE' ? 'mở khóa' : 'tạm khóa';
    if (!window.confirm(`Bạn có chắc muốn ${actionLabel} tài khoản của "${user.full_name}"?`)) {
      return;
    }
    try {
      const res = await userService.toggleSchoolUserStatus(schoolId, user.id, nextStatus);
      if (res?.status === 'success') {
        setUsers((prev) =>
          prev.map((u) => (u.id === user.id ? { ...u, status: nextStatus } : u))
        );
      }
    } catch (err) {
      alert(err.message || 'Lỗi khi thay đổi trạng thái tài khoản.');
    }
  };

  // Reset Password Action
  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (!resetPwUser) return;
    if (newPassword.length < 6) {
      setPwError('Mật khẩu mới phải có tối thiểu 6 ký tự.');
      return;
    }
    setPwLoading(true);
    setPwError('');
    setPwSuccess('');

    try {
      const res = await userService.resetSchoolUserPassword(schoolId, resetPwUser.id, newPassword);
      if (res?.status === 'success') {
        setPwSuccess(res.message || 'Đã đặt lại mật khẩu thành công!');
        setTimeout(() => {
          setResetPwUser(null);
          setPwSuccess('');
        }, 1200);
      }
    } catch (err) {
      setPwError(err.message || 'Lỗi khi đặt lại mật khẩu.');
    } finally {
      setPwLoading(false);
    }
  };

  const roleTabs = [
    { id: 'ALL', label: 'Tất cả' },
    { id: 'TEACHER', label: 'Giáo viên' },
    { id: 'INSPECTOR', label: 'Giám thị / Sao đỏ' },
    { id: 'PARENT', label: 'Phụ huynh' },
    { id: 'STUDENT', label: 'Học sinh' },
    { id: 'HEADMASTER', label: 'BGH / Hiệu trưởng' },
    { id: 'VICE_PRINCIPAL', label: 'Phó Hiệu trưởng' },
  ];

  const totalPages = Math.max(1, Math.ceil(total / PAGE_LIMIT));
  const fieldCls = 'w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl px-3.5 py-2.5 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-gray-500 focus:outline-none focus:border-purple-600 dark:focus:border-purple-500';

  return (
    <div className="bento-card rounded-2xl p-4 sm:p-6 shadow-xl space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200/80 dark:border-white/10 pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-xl bg-purple-50 dark:bg-purple-500/15 border border-purple-200 dark:border-purple-500/30 flex items-center justify-center text-purple-600 dark:text-purple-400 shrink-0">
              <Users className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-slate-900 dark:text-white text-lg leading-tight">
                Quản Lý Nhân Sự &amp; Thành Viên Trường Học
              </h3>
              <p className="text-xs text-slate-500 dark:text-gray-400 mt-0.5">
                Hiệu trưởng chủ động cập nhật số điện thoại, email và hồ sơ các vai trò cấp dưới (Giáo viên, Giám thị, Phụ huynh, Học sinh)
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isAdmin && (
            <div className="inline-flex rounded-xl bg-slate-100 dark:bg-[#0f1117] p-1 border border-slate-200 dark:border-white/10">
              <button
                type="button"
                onClick={() => setActiveView('MEMBERS')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer flex items-center gap-1.5 min-h-0 ${
                  activeView === 'MEMBERS'
                    ? 'bg-purple-600 text-white shadow'
                    : 'text-slate-600 dark:text-gray-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                <Users className="w-3.5 h-3.5" />
                <span>Thành Viên</span>
              </button>
              <button
                type="button"
                onClick={() => setActiveView('UNUSED')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer flex items-center gap-1.5 min-h-0 ${
                  activeView === 'UNUSED'
                    ? 'bg-rose-600 text-white shadow'
                    : 'text-slate-600 dark:text-gray-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                <UserMinus className="w-3.5 h-3.5" />
                <span>Xóa TK Không Sử Dụng</span>
              </button>
            </div>
          )}

          {isAdmin && (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleGenerateGrade10Accounts(false)}
                disabled={gradeLoading}
                className="gap-1.5 border-emerald-500/40 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-50 dark:hover:bg-emerald-500/10"
              >
                <Users className="w-3.5 h-3.5" />
                <span>Tạo Bảng TK Lớp 10</span>
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleDeleteAllAccounts}
                disabled={deleteAllLoading}
                className="gap-1.5 border-rose-500/50 text-rose-700 dark:text-rose-300 hover:bg-rose-50 dark:hover:bg-rose-500/15"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>{deleteAllLoading ? 'Đang xóa...' : 'Xóa Toàn Bộ TK'}</span>
              </Button>
            </>
          )}

          <Button
            variant="outline"
            size="sm"
            onClick={activeView === 'UNUSED' ? fetchUnusedUsers : fetchUsers}
            disabled={activeView === 'UNUSED' ? unusedLoading : loading}
            className="gap-1.5"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${(activeView === 'UNUSED' ? unusedLoading : loading) ? 'animate-spin' : ''}`} />
            <span>Tải Lại</span>
          </Button>
          <span className="text-xs bg-purple-50 dark:bg-purple-500/20 text-purple-700 dark:text-purple-300 font-bold px-3 py-1.5 rounded-full border border-purple-200 dark:border-purple-500/30">
            {activeView === 'UNUSED' ? `${unusedUsers.length} TK không dùng` : `${total} thành viên`}
          </span>
        </div>
      </div>

      {isAdmin && activeView === 'UNUSED' ? (
        <div className="space-y-4">
          {/* Unused Filters */}
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#12141d] border border-slate-200 dark:border-white/10 space-y-3">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-3">
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-rose-600 dark:text-rose-400" />
                  <label className="text-xs font-semibold text-slate-700 dark:text-gray-300">Không đăng nhập quá:</label>
                  <select
                    value={unusedFilters.never_logged_in_only ? 'NEVER' : String(unusedFilters.inactive_days)}
                    onChange={(e) => {
                      const val = e.target.value;
                      if (val === 'NEVER') {
                        setUnusedFilters((prev) => ({
                          ...prev,
                          never_logged_in_only: true,
                        }));
                      } else {
                        setUnusedFilters((prev) => ({
                          ...prev,
                          never_logged_in_only: false,
                          inactive_days: Number(val),
                        }));
                      }
                    }}
                    className="bg-white dark:bg-[#0f1117] border border-slate-200 dark:border-white/10 rounded-lg px-2.5 py-1.5 text-xs text-slate-900 dark:text-white focus:outline-none focus:border-rose-500"
                  >
                    <option value="30">30 ngày</option>
                    <option value="60">60 ngày</option>
                    <option value="90">90 ngày (Mặc định)</option>
                    <option value="180">180 ngày</option>
                    <option value="365">365 ngày</option>
                    <option value="NEVER">Chỉ chưa từng đăng nhập</option>
                  </select>
                </div>

                <select
                  value={unusedFilters.role}
                  onChange={(e) => setUnusedFilters((prev) => ({ ...prev, role: e.target.value }))}
                  className="bg-white dark:bg-[#0f1117] border border-slate-200 dark:border-white/10 rounded-lg px-2.5 py-1.5 text-xs text-slate-700 dark:text-gray-300 focus:outline-none focus:border-rose-500"
                >
                  <option value="ALL">Tất cả vai trò cấp dưới</option>
                  <option value="TEACHER">Giáo viên</option>
                  <option value="INSPECTOR">Giám thị / Sao đỏ</option>
                  <option value="PARENT">Phụ huynh</option>
                  <option value="STUDENT">Học sinh</option>
                </select>
              </div>

              {!unusedFilters.never_logged_in_only && (
                <div className="flex flex-wrap items-center gap-4 text-xs text-slate-700 dark:text-gray-300">
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={unusedFilters.include_never_logged_in}
                      onChange={(e) =>
                        setUnusedFilters((prev) => ({ ...prev, include_never_logged_in: e.target.checked }))
                      }
                      className="rounded border-slate-300 dark:border-white/20 text-rose-600 focus:ring-rose-500"
                    />
                    <span>Chưa từng đăng nhập</span>
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={unusedFilters.include_suspended}
                      onChange={(e) =>
                        setUnusedFilters((prev) => ({ ...prev, include_suspended: e.target.checked }))
                      }
                      className="rounded border-slate-300 dark:border-white/20 text-rose-600 focus:ring-rose-500"
                    />
                    <span>Đang tạm khóa</span>
                  </label>
                </div>
              )}
            </div>

            {/* Bulk Action Bar */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3 border-t border-slate-200 dark:border-white/10">
              <div className="text-xs text-slate-600 dark:text-gray-400">
                Đã chọn <span className="font-bold text-slate-900 dark:text-white">{selectedUnusedIds.length}</span> / {unusedUsers.length} tài khoản không sử dụng
              </div>
              <Button
                type="button"
                size="sm"
                loading={bulkDeleteLoading}
                disabled={selectedUnusedIds.length === 0 || bulkDeleteLoading}
                onClick={handleBulkDeleteUnused}
                className="bg-rose-600 hover:bg-rose-500 text-white gap-1.5 disabled:opacity-50"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Xóa {selectedUnusedIds.length > 0 ? `${selectedUnusedIds.length} ` : ''}Tài Khoản Đã Chọn</span>
              </Button>
            </div>
          </div>

          {unusedFeedback.text && (
            <div
              className={`p-3 rounded-xl border text-xs flex items-center gap-2 ${
                unusedFeedback.type === 'success'
                  ? 'bg-emerald-50 dark:bg-emerald-500/15 border-emerald-200 dark:border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
                  : 'bg-rose-50 dark:bg-rose-500/15 border-rose-200 dark:border-rose-500/30 text-rose-700 dark:text-rose-300'
              }`}
            >
              {unusedFeedback.type === 'success' ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
              ) : (
                <AlertCircle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0" />
              )}
              <span>{unusedFeedback.text}</span>
            </div>
          )}

          {/* Unused Users Table */}
          <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-[#12141d]">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/[0.02] text-slate-500 dark:text-gray-400 uppercase tracking-wider text-[10px]">
                  <th className="p-3.5 w-10">
                    <input
                      type="checkbox"
                      checked={unusedUsers.length > 0 && selectedUnusedIds.length === unusedUsers.length}
                      onChange={toggleSelectAllUnused}
                      aria-label="Chọn tất cả tài khoản không sử dụng"
                      className="rounded border-slate-300 dark:border-white/20 text-rose-600 focus:ring-rose-500 cursor-pointer"
                    />
                  </th>
                  <th className="p-3.5">Tài Khoản</th>
                  <th className="p-3.5">Vai Trò</th>
                  <th className="p-3.5">Đăng Nhập Cuối</th>
                  <th className="p-3.5">Lý Do Lọc</th>
                  <th className="p-3.5 text-right">Xóa</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200/70 dark:divide-white/5">
                {unusedLoading ? (
                  <tr>
                    <td colSpan={6} className="py-12 text-center text-slate-500 dark:text-gray-400">
                      <Loader2 className="w-6 h-6 animate-spin mx-auto text-rose-500 dark:text-rose-400 mb-2" />
                      <span>Đang quét các tài khoản không sử dụng...</span>
                    </td>
                  </tr>
                ) : unusedUsers.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-12 text-center text-slate-500 dark:text-gray-400">
                      <UserCheck className="w-8 h-8 mx-auto text-emerald-600 dark:text-emerald-500/70 mb-2" />
                      <span>Không có tài khoản không sử dụng nào khớp với bộ lọc hiện tại.</span>
                    </td>
                  </tr>
                ) : (
                  unusedUsers.map((u) => {
                    const roleBadge = ROLE_BADGES[u.role] || ROLE_BADGES.STUDENT;
                    const isChecked = selectedUnusedIds.includes(u.id);
                    return (
                      <tr key={u.id} className={`hover:bg-slate-50 dark:hover:bg-white/[0.02] transition ${isChecked ? 'bg-rose-50 dark:bg-rose-500/[0.04]' : ''}`}>
                        <td className="p-3.5">
                          <input
                            type="checkbox"
                            checked={isChecked}
                            onChange={() => toggleSelectUnused(u.id)}
                            className="rounded border-slate-300 dark:border-white/20 text-rose-600 focus:ring-rose-500 cursor-pointer"
                          />
                        </td>
                        <td className="p-3.5">
                          <div className="font-semibold text-slate-900 dark:text-white">{u.full_name}</div>
                          <div className="flex items-center gap-2 mt-0.5">
                            <span className="text-[11px] font-mono text-slate-500 dark:text-gray-400">@{u.username}</span>
                            <span className="text-[10px] text-purple-700 dark:text-purple-300/80 font-mono bg-purple-50 dark:bg-purple-500/10 px-1.5 rounded border border-purple-200 dark:border-purple-500/20">
                              #{u.member_code}
                            </span>
                          </div>
                        </td>
                        <td className="p-3.5 whitespace-nowrap">
                          <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border uppercase ${roleBadge.color}`}>
                            {roleBadge.label}
                          </span>
                        </td>
                        <td className="p-3.5 whitespace-nowrap text-slate-600 dark:text-gray-300 font-mono text-[11px]">
                          {u.last_login_at ? u.last_login_at : <span className="text-amber-600 dark:text-amber-400 italic">Chưa đăng nhập</span>}
                        </td>
                        <td className="p-3.5 whitespace-nowrap">
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-50 dark:bg-rose-500/15 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-500/30">
                            {u.unused_reason}
                          </span>
                        </td>
                        <td className="p-3.5 text-right whitespace-nowrap">
                          <button
                            type="button"
                            onClick={() => handleDeleteSingleUser(u, true)}
                            title="Xóa vĩnh viễn tài khoản này"
                            className="p-1.5 rounded-lg bg-rose-50 dark:bg-rose-500/10 hover:bg-rose-100 dark:hover:bg-rose-500/20 text-rose-600 dark:text-rose-400 transition cursor-pointer min-h-0"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <>

      {/* Role Filter Tabs */}
      <div className="flex gap-1.5 overflow-x-auto pb-1 scrollbar-none">
        {roleTabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => {
              setSelectedRole(tab.id);
              setPage(1);
            }}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition cursor-pointer min-h-0 ${
              selectedRole === tab.id
                ? 'bg-purple-600 text-white shadow-md shadow-purple-600/20'
                : 'bg-slate-100 dark:bg-white/5 hover:bg-slate-200 dark:hover:bg-white/10 text-slate-600 dark:text-gray-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Search & Status Filter */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400 w-4 h-4 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setPage(1);
            }}
            placeholder="Tìm theo họ tên, số điện thoại, email, mã định danh..."
            className="w-full bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl pl-10 pr-4 py-2.5 text-xs sm:text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-gray-500 focus:outline-none focus:border-purple-600 dark:focus:border-purple-500 transition"
          />
        </div>

        <select
          value={selectedStatus}
          onChange={(e) => {
            setSelectedStatus(e.target.value);
            setPage(1);
          }}
          className="bg-slate-100/80 dark:bg-[#0B0F19] border border-slate-200 dark:border-white/10 rounded-xl px-3 py-2.5 text-xs text-slate-700 dark:text-gray-300 focus:outline-none focus:border-purple-600 dark:focus:border-purple-500"
        >
          <option value="ALL">Tất cả trạng thái</option>
          <option value="ACTIVE">Đang hoạt động</option>
          <option value="SUSPENDED">Tạm khóa</option>
          <option value="PENDING_APPROVAL">Chờ duyệt</option>
        </select>
      </div>

      {fetchError && (
        <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-center justify-between gap-2">
          <span className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{fetchError}</span>
          </span>
          <button
            type="button"
            onClick={fetchUsers}
            className="px-3 py-1 rounded-lg bg-rose-600 hover:bg-rose-700 text-white font-semibold shrink-0 min-h-0"
          >
            Thử lại
          </button>
        </div>
      )}

      {/* Members Table */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-[#12141d]">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/[0.02] text-slate-500 dark:text-gray-400 uppercase tracking-wider text-[10px]">
              <th className="p-3.5">Thành Viên</th>
              <th className="p-3.5">Vai Trò</th>
              <th className="p-3.5">Số Điện Thoại</th>
              <th className="p-3.5">Email</th>
              <th className="p-3.5">Trạng Thái</th>
              <th className="p-3.5 text-right">Thao Tác</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200/70 dark:divide-white/5">
            {loading ? (
              <tr>
                <td colSpan={6} className="py-12 text-center text-slate-500 dark:text-gray-400">
                  <Loader2 className="w-6 h-6 animate-spin mx-auto text-purple-600 dark:text-purple-400 mb-2" />
                  <span>Đang tải danh sách thành viên...</span>
                </td>
              </tr>
            ) : users.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-12 text-center text-slate-500 dark:text-gray-400">
                  <Users className="w-8 h-8 mx-auto text-slate-400 dark:text-gray-600 mb-2" />
                  <span>Không tìm thấy thành viên nào phù hợp.</span>
                </td>
              </tr>
            ) : (
              users.map((u) => {
                const roleBadge = ROLE_BADGES[u.role] || ROLE_BADGES.STUDENT;
                return (
                  <tr key={u.id} className="hover:bg-slate-50 dark:hover:bg-white/[0.02] transition">
                    {/* User Info */}
                    <td className="p-3.5">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-xl bg-purple-100 dark:bg-purple-500/20 text-purple-700 dark:text-purple-300 font-bold flex items-center justify-center shrink-0">
                          {u.full_name ? u.full_name[0].toUpperCase() : 'U'}
                        </div>
                        <div className="min-w-0">
                          <div className="font-semibold text-slate-900 dark:text-white truncate flex items-center gap-1.5">
                            <span>{u.full_name}</span>
                            {u.verified_status === 'VERIFIED' && (
                              <span className="text-[10px] text-blue-700 dark:text-blue-400 bg-blue-50 dark:bg-blue-500/15 px-1 rounded border border-blue-200 dark:border-blue-500/30">
                                ✓
                              </span>
                            )}
                          </div>
                          <div className="flex items-center gap-2 mt-0.5">
                            <span className="text-[11px] font-mono text-slate-500 dark:text-gray-400">@{u.username}</span>
                            <span className="text-[10px] text-purple-700 dark:text-purple-300/80 font-mono bg-purple-50 dark:bg-purple-500/10 px-1.5 py-0.5 rounded border border-purple-200 dark:border-purple-500/20">
                              #{u.member_code}
                            </span>
                          </div>
                        </div>
                      </div>
                    </td>

                    {/* Role */}
                    <td className="p-3.5 whitespace-nowrap">
                      <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border uppercase ${roleBadge.color}`}>
                        {roleBadge.label}
                      </span>
                    </td>

                    {/* Phone */}
                    <td className="p-3.5 whitespace-nowrap">
                      {u.phone ? (
                        <span className="font-mono text-slate-700 dark:text-gray-200 flex items-center gap-1.5">
                          <Phone className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                          <span>{u.phone}</span>
                        </span>
                      ) : (
                        <span className="text-slate-400 dark:text-gray-500 italic text-[11px]">Chưa cập nhật</span>
                      )}
                    </td>

                    {/* Email */}
                    <td className="p-3.5">
                      {u.email ? (
                        <span className="text-slate-700 dark:text-gray-300 truncate max-w-[160px] inline-flex items-center gap-1.5" title={u.email}>
                          <Mail className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400 shrink-0" />
                          <span className="truncate">{u.email}</span>
                        </span>
                      ) : (
                        <span className="text-slate-400 dark:text-gray-500 italic text-[11px]">Chưa cập nhật</span>
                      )}
                    </td>

                    {/* Status */}
                    <td className="p-3.5 whitespace-nowrap">
                      {u.status === 'ACTIVE' ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 dark:bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-500/30">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 dark:bg-emerald-400" />
                          Hoạt động
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-50 dark:bg-red-500/15 text-rose-700 dark:text-red-400 border border-rose-200 dark:border-red-500/30">
                          <span className="w-1.5 h-1.5 rounded-full bg-rose-500 dark:bg-red-400" />
                          Tạm khóa
                        </span>
                      )}
                    </td>

                    {/* Actions */}
                    <td className="p-3.5 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5 justify-end">
                        {u.can_edit ? (
                          <>
                            <button
                              type="button"
                              onClick={() => handleOpenEdit(u)}
                              title="Chỉnh sửa thông tin thành viên"
                              className="p-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 text-slate-600 dark:text-gray-300 hover:text-slate-900 dark:hover:text-white transition cursor-pointer min-h-0"
                            >
                              <Edit3 className="w-4 h-4" />
                            </button>

                            <button
                              type="button"
                              onClick={() => {
                                setResetPwUser(u);
                                setNewPassword('123456');
                                setPwError('');
                                setPwSuccess('');
                              }}
                              title="Đặt lại mật khẩu"
                              className="p-1.5 rounded-lg bg-amber-50 hover:bg-amber-100 dark:bg-amber-500/10 dark:hover:bg-amber-500/20 text-amber-700 dark:text-amber-400 transition cursor-pointer min-h-0"
                            >
                              <Key className="w-4 h-4" />
                            </button>

                            <button
                              type="button"
                              onClick={() => handleToggleStatus(u)}
                              title={u.status === 'ACTIVE' ? 'Khóa tài khoản' : 'Mở khóa tài khoản'}
                              className={`p-1.5 rounded-lg transition cursor-pointer min-h-0 ${
                                u.status === 'ACTIVE'
                                  ? 'bg-rose-50 hover:bg-rose-100 dark:bg-red-500/10 dark:hover:bg-red-500/20 text-rose-600 dark:text-red-400'
                                  : 'bg-emerald-50 hover:bg-emerald-100 dark:bg-emerald-500/10 dark:hover:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400'
                              }`}
                            >
                              {u.status === 'ACTIVE' ? <Lock className="w-4 h-4" /> : <Unlock className="w-4 h-4" />}
                            </button>

                            {isAdmin && (
                              <button
                                type="button"
                                onClick={() => handleDeleteSingleUser(u, false)}
                                title="Xóa tài khoản"
                                className="p-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 dark:bg-rose-500/10 dark:hover:bg-rose-500/20 text-rose-600 dark:text-rose-400 transition cursor-pointer min-h-0"
                              >
                                <Trash2 className="w-4 h-4" />
                              </button>
                            )}
                          </>
                        ) : (
                          <span className="text-[11px] text-slate-500 dark:text-gray-500 italic px-2 py-1 rounded bg-slate-100 dark:bg-white/[0.02]">
                            Tài khoản BGH
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination Bar */}
      {total > 0 && (
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1 text-xs text-slate-600 dark:text-gray-400">
          <span>
            Hiển thị{' '}
            <strong className="text-slate-900 dark:text-white">
              {(page - 1) * PAGE_LIMIT + 1}–{Math.min(page * PAGE_LIMIT, total)}
            </strong>{' '}
            / <strong className="text-slate-900 dark:text-white">{total}</strong> thành viên (Trang {page}/{totalPages})
          </span>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page <= 1 || loading}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="gap-1"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              <span>Trước</span>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page >= totalPages || loading}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="gap-1"
            >
              <span>Sau</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>
      )}
      </>
      )}

      {/* Edit User Modal */}
      {editingUser && (
        <Modal
          isOpen={!!editingUser}
          onClose={() => setEditingUser(null)}
          title={`Chỉnh Sửa Thông Tin — ${editingUser.full_name}`}
          subtitle={`Hiệu trưởng chủ động cập nhật số điện thoại, email, vai trò cấp dưới cho tài khoản @${editingUser.username}`}
          maxWidth="max-w-lg"
        >
          <form onSubmit={handleSaveEdit} className="space-y-4">
            {editSuccess && (
              <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-200 dark:border-emerald-500/30 text-emerald-700 dark:text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span>{editSuccess}</span>
              </div>
            )}

            {editError && (
              <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-500/15 border border-rose-200 dark:border-rose-500/30 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0" />
                <span>{editError}</span>
              </div>
            )}

            <div className="space-y-1">
              <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200">
                Họ và Tên đầy đủ <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                required
                value={editFormData.full_name}
                onChange={(e) => setEditFormData({ ...editFormData, full_name: e.target.value })}
                className={fieldCls}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200 flex items-center gap-1.5">
                  <Phone className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                  <span>Số điện thoại liên hệ</span>
                </label>
                <input
                  type="tel"
                  placeholder="0912345678"
                  value={editFormData.phone}
                  onChange={(e) => setEditFormData({ ...editFormData, phone: e.target.value })}
                  className={`${fieldCls} font-mono`}
                />
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200 flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400" />
                  <span>Email liên hệ</span>
                </label>
                <input
                  type="email"
                  placeholder="name@school.edu.vn"
                  value={editFormData.email}
                  onChange={(e) => setEditFormData({ ...editFormData, email: e.target.value })}
                  className={fieldCls}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200">Ngày sinh</label>
                <input
                  type="date"
                  value={editFormData.dob}
                  onChange={(e) => setEditFormData({ ...editFormData, dob: e.target.value })}
                  className={fieldCls}
                />
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200">Giới tính</label>
                <select
                  value={editFormData.gender}
                  onChange={(e) => setEditFormData({ ...editFormData, gender: e.target.value })}
                  className={fieldCls}
                >
                  <option value="Nam">Nam</option>
                  <option value="Nữ">Nữ</option>
                  <option value="Khác">Khác</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200">Vai trò cấp dưới</label>
                <select
                  value={editFormData.role}
                  onChange={(e) => setEditFormData({ ...editFormData, role: e.target.value })}
                  className={fieldCls}
                >
                  <option value="TEACHER">Giáo Viên (TEACHER)</option>
                  <option value="INSPECTOR">Giám Thị / Sao Đỏ (INSPECTOR)</option>
                  <option value="PARENT">Phụ Huynh (PARENT)</option>
                  <option value="STUDENT">Học Sinh (STUDENT)</option>
                </select>
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200">Trạng thái tài khoản</label>
                <select
                  value={editFormData.status}
                  onChange={(e) => setEditFormData({ ...editFormData, status: e.target.value })}
                  className={fieldCls}
                >
                  <option value="ACTIVE">Hoạt động bình thường</option>
                  <option value="SUSPENDED">Tạm khóa tài khoản</option>
                  <option value="PENDING_APPROVAL">Chờ duyệt</option>
                </select>
              </div>
            </div>

            <div className="pt-3 flex justify-end gap-3 border-t border-slate-200/80 dark:border-white/10">
              <Button type="button" variant="ghost" onClick={() => setEditingUser(null)} disabled={editLoading}>
                Hủy
              </Button>
              <Button type="submit" loading={editLoading} className="bg-purple-600 hover:bg-purple-500 text-white">
                Lưu Thay Đổi
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {/* Reset Password Modal */}
      {resetPwUser && (
        <Modal
          isOpen={!!resetPwUser}
          onClose={() => setResetPwUser(null)}
          title={`Đặt Lại Mật Khẩu — ${resetPwUser.full_name}`}
          subtitle={`Hiệu trưởng cấp lại mật khẩu cho tài khoản @${resetPwUser.username}`}
          maxWidth="max-w-md"
        >
          <form onSubmit={handleResetPassword} className="space-y-4">
            {pwSuccess && (
              <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-200 dark:border-emerald-500/30 text-emerald-700 dark:text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span>{pwSuccess}</span>
              </div>
            )}

            {pwError && (
              <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-500/15 border border-rose-200 dark:border-rose-500/30 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0" />
                <span>{pwError}</span>
              </div>
            )}

            <div className="space-y-1.5">
              <label className="block text-xs font-semibold text-slate-700 dark:text-gray-200">
                Mật khẩu mới (tối thiểu 6 ký tự)
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  required
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className={`flex-1 ${fieldCls} font-mono`}
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setNewPassword('123456')}
                  title="Đặt mặc định là 123456"
                >
                  123456
                </Button>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-gray-400">
                Tất cả các phiên đăng nhập cũ của tài khoản này sẽ tự động bị thu hồi.
              </p>
            </div>

            <div className="pt-3 flex justify-end gap-3 border-t border-slate-200/80 dark:border-white/10">
              <Button type="button" variant="ghost" onClick={() => setResetPwUser(null)} disabled={pwLoading}>
                Hủy
              </Button>
              <Button type="submit" loading={pwLoading} className="bg-amber-600 hover:bg-amber-500 text-white">
                Cập Nhật Mật Khẩu
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {gradeModalOpen && (
        <Modal
          isOpen={gradeModalOpen}
          onClose={() => setGradeModalOpen(false)}
          title="Bảng Tài Khoản Học Sinh Khối 10"
          subtitle="Tự động tạo tài khoản đăng nhập từ danh sách học sinh lớp 10 và xuất file CSV/Excel"
          maxWidth="max-w-4xl"
        >
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl bg-slate-50 dark:bg-[#0f1117] border border-slate-200 dark:border-white/10">
              <label className="flex items-center gap-2 text-xs text-slate-700 dark:text-gray-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={resetExistingGradePw}
                  onChange={(e) => setResetExistingGradePw(e.target.checked)}
                />
                <span>Đặt lại mật khẩu mới cho cả học sinh đã có tài khoản</span>
              </label>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => handleGenerateGrade10Accounts(resetExistingGradePw)}
                  disabled={gradeLoading}
                >
                  {gradeLoading ? 'Đang tạo...' : 'Tạo / Cập Nhật Bảng TK'}
                </Button>
                <Button
                  type="button"
                  size="sm"
                  onClick={handleExportGradeCsv}
                  disabled={!gradeAccounts.length}
                  className="bg-emerald-600 hover:bg-emerald-500 text-white"
                >
                  Xuất CSV / Excel
                </Button>
              </div>
            </div>

            {gradeSummary && (
              <div className="text-xs text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-200 dark:border-emerald-500/30 rounded-xl px-3 py-2">
                {gradeSummary.message}
              </div>
            )}
            {gradeError && (
              <div className="text-xs text-rose-700 dark:text-rose-300 bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/30 rounded-xl px-3 py-2">
                {gradeError}
              </div>
            )}

            <div className="max-h-[420px] overflow-auto rounded-xl border border-slate-200 dark:border-white/10">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-[#0f1117] text-slate-600 dark:text-gray-400 sticky top-0">
                  <tr>
                    <th className="px-3 py-2.5">STT</th>
                    <th className="px-3 py-2.5">Mã HS</th>
                    <th className="px-3 py-2.5">Họ Tên</th>
                    <th className="px-3 py-2.5">Lớp</th>
                    <th className="px-3 py-2.5">Tên Đăng Nhập</th>
                    <th className="px-3 py-2.5">Mật Khẩu</th>
                    <th className="px-3 py-2.5">Trạng Thái</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200/70 dark:divide-white/10">
                  {gradeLoading ? (
                    <tr><td colSpan={7} className="px-3 py-6 text-center text-slate-500 dark:text-gray-400">Đang xử lý danh sách học sinh lớp 10...</td></tr>
                  ) : gradeAccounts.length === 0 ? (
                    <tr><td colSpan={7} className="px-3 py-6 text-center text-slate-500 dark:text-gray-400">Chưa có học sinh khối 10 nào.</td></tr>
                  ) : (
                    gradeAccounts.map((a) => (
                      <tr key={a.student_id} className="hover:bg-slate-50 dark:hover:bg-white/5">
                        <td className="px-3 py-2 text-slate-500 dark:text-gray-400">{a.stt}</td>
                        <td className="px-3 py-2 font-mono text-sky-700 dark:text-sky-300">{a.student_code}</td>
                        <td className="px-3 py-2 font-semibold text-slate-900 dark:text-white">{a.full_name}</td>
                        <td className="px-3 py-2 text-slate-600 dark:text-gray-300">{a.class_name}</td>
                        <td className="px-3 py-2 font-mono text-emerald-700 dark:text-emerald-300">{a.username}</td>
                        <td className="px-3 py-2 font-mono text-amber-700 dark:text-amber-300">{a.password}</td>
                        <td className="px-3 py-2 text-slate-700 dark:text-gray-200">{a.status}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
