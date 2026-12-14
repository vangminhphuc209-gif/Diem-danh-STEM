/**
 * src/services/assistantService.js — Trợ lý AI hỏi đáp
 */
import { api } from './api';

export const assistantService = {
  /** Chế độ trợ lý: 'school' (thành viên đã duyệt) hoặc 'platform' (chưa có trường / đang chờ duyệt) */
  getContext: () => api.get('/api/v1/assistant/context'),

  /** Trợ lý chung của nền tảng — không có thông tin riêng của trường nào */
  platformChat: (message, history = []) =>
    api.post('/api/v1/assistant/chat', { message, history }),

  chat: (schoolId, message, history = []) =>
    api.post(`/api/v1/s/${schoolId}/assistant/chat`, { message, history }),

  getKnowledge: (schoolId) =>
    api.get(`/api/v1/s/${schoolId}/assistant/knowledge`),

  updateKnowledge: (schoolId, payload) =>
    api.put(`/api/v1/s/${schoolId}/assistant/knowledge`, payload),
};
