/**
 * src/services/trendService.js — Phân tích xu hướng vi phạm (thống kê + nhận xét AI)
 */
import { api } from './api';

export const trendService = {
  /** Danh sách học sinh vi phạm nhiều lần (GVCN chỉ thấy lớp mình) */
  getRepeatViolators: (schoolId, { days = 30, minViolationDays = 3, classId } = {}) => {
    const q = new URLSearchParams({ days, min_violation_days: minViolationDays });
    if (classId) q.set('class_id', classId);
    return api.get(`/api/v1/s/${schoolId}/trends/repeat-violators?${q}`);
  },

  /** Xu hướng của 1 học sinh; ai=true để kèm nhận xét AI */
  getStudentTrends: (schoolId, studentId, { days = 60, ai = false } = {}) =>
    api.get(`/api/v1/s/${schoolId}/trends/students/${studentId}?days=${days}&ai=${ai}`),

  /** Học sinh tự xem xu hướng của mình */
  getMyTrends: (schoolId, { days = 60, ai = false } = {}) =>
    api.get(`/api/v1/s/${schoolId}/trends/me?days=${days}&ai=${ai}`),

  /** Phụ huynh: danh sách con đã liên kết */
  getMyChildren: (schoolId) =>
    api.get(`/api/v1/s/${schoolId}/parents/my-children`),
};
