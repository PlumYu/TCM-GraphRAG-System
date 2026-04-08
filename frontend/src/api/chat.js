import request from "../utils/request";

/**
 * 🚀 聊天相关 API 封装
 */
export const chatApi = {
  // 1. 获取特定会话的历史记录
  getHistory(sessionId) {
    return request.get("/chat/history", {
      params: { session_id: sessionId },
    });
  },

  // 2. 获取所有会话列表
  getSessions() {
    return request.get("/chat/sessions");
  },

  // 3. 重命名会话 (FRNT-05)
  renameSession(sessionId, title) {
    return request.patch(`/chat/sessions/${sessionId}`, { title });
  },

  // 4. 删除会话 (FRNT-05)
  deleteSession(sessionId) {
    return request.delete(`/chat/sessions/${sessionId}`);
  },
};
