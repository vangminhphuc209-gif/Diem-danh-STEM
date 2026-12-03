/**
 * src/services/userService.js — Quản lý Nhân sự & Phân quyền Trường Học
 */
import { api } from './api';

export const userService = {
  /** Lấy danh sách thành viên trong trường */
  getSchoolUsers: (schoolId, params = {}) => {
    const searchParams = new URLSearchParams();
    if (params.role) searchParams.append('role', params.role);
    if (params.status) searchParams.append('status', params.status);
    if (params.q) searchParams.append('q', params.q);
    if (params.subordinate_only) searchParams.append('subordinate_only', 'true');
    if (params.page) searchParams.append('page', params.page);
    if (params.limit) searchParams.append('limit', params.limit);

    const qs = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return api.get(`/api/v1/s/${schoolId}/users${qs}`);
  },

  /** Lấy chi tiết hồ sơ thành viên */
  getSchoolUserDetail: (schoolId, userId) =>
    api.get(`/api/v1/s/${schoolId}/users/${userId}`),

  /** Hiệu trưởng cập nhật chủ động thông tin thành viên cấp dưới */
  updateSchoolUser: (schoolId, userId, payload) =>
    api.put(`/api/v1/s/${schoolId}/users/${userId}`, payload),

  /** Hiệu trưởng đặt lại mật khẩu cho thành viên cấp dưới */
  resetSchoolUserPassword: (schoolId, userId, newPassword) =>
    api.post(`/api/v1/s/${schoolId}/users/${userId}/reset-password`, { new_password: newPassword }),

  /** Khóa hoặc mở khóa trạng thái hoạt động của thành viên cấp dưới */
  toggleSchoolUserStatus: (schoolId, userId, status = null) =>
    api.post(`/api/v1/s/${schoolId}/users/${userId}/toggle-status`, { status }),

  /** Lọc danh sách tài khoản không sử dụng */
  getUnusedSchoolUsers: (schoolId, params = {}) => {
    const searchParams = new URLSearchParams();
    if (params.inactive_days !== undefined) searchParams.append('inactive_days', String(params.inactive_days));
    if (params.never_logged_in_only !== undefined) searchParams.append('never_logged_in_only', String(params.never_logged_in_only));
    if (params.include_never_logged_in !== undefined) searchParams.append('include_never_logged_in', String(params.include_never_logged_in));
    if (params.include_suspended !== undefined) searchParams.append('include_suspended', String(params.include_suspended));
    if (params.min_age_days !== undefined) searchParams.append('min_age_days', String(params.min_age_days));
    if (params.role && params.role !== 'ALL') searchParams.append('role', params.role);

    const qs = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return api.get(`/api/v1/s/${schoolId}/users/unused${qs}`);
  },

  /** Xóa hàng loạt tài khoản không sử dụng */
  bulkDeleteUnusedUsers: (schoolId, userIds) =>
    api.post(`/api/v1/s/${schoolId}/users/unused/delete`, { user_ids: userIds }),

  /** Xóa một tài khoản cấp dưới */
  deleteSchoolUser: (schoolId, userId) =>
    api.delete(`/api/v1/s/${schoolId}/users/${userId}`),

  /** Admin xóa toàn bộ tài khoản trong trường (trừ Admin) */
  deleteAllSchoolUsers: (schoolId, role = 'ALL') =>
    api.post(`/api/v1/s/${schoolId}/users/delete-all`, { confirm: true, role }),

  /** Tự động tạo bảng tài khoản theo danh sách học sinh khối 10 (hoặc khối 11/12) */
  generateGradeAccounts: (schoolId, payload = { grade_level: 10 }) =>
    api.post(`/api/v1/s/${schoolId}/users/generate-grade-accounts`, payload),
};
