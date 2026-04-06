import request from "../utils/request";

/**
 * 🚀 聊天相关 API 封装
 */
export const chatApi = {
  // 1. 发送消息接口
  sendMessage(question, sessionId) {
    return request.post("/chat", null, {
      params: {
        question: question,
        session_id: sessionId,
      },
    });
  },

  // 2. 获取特定会话的历史记录
  getHistory(sessionId) {
    return request.get("/chat/history", {
      params: { session_id: sessionId },
    });
  },

  // 3. 获取所有会话列表
  getSessions() {
    return request.get("/chat/sessions");
  },

  // 4. 重命名会话 (FRNT-05)
  renameSession(sessionId, title) {
    return request.patch(`/chat/sessions/${sessionId}`, { title });
  },

  // 5. 删除会话 (FRNT-05)
  deleteSession(sessionId) {
    return request.delete(`/chat/sessions/${sessionId}`);
  },
};
