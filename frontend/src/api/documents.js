import request from "../utils/request";

/**
 * 文档管理 API 封装
 */
export const documentsApi = {
  /**
   * 上传文档（multipart/form-data）
   * @param {File} file - 要上传的文件
   * @returns {Promise<{id: number, filename: string, status: string, message: string}>}
   */
  uploadDocument(file) {
    const formData = new FormData();
    formData.append("file", file);
    return request.post("/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000, // 上传超时设为 2 分钟
    });
  },

  /**
   * 获取文档列表（分页+搜索+排序）
   * @param {Object} params - 查询参数
   * @param {number} params.page - 页码
   * @param {number} params.page_size - 每页数量
   * @param {string} [params.search] - 搜索关键词
   * @param {string} [params.sort_by] - 排序字段
   * @param {string} [params.sort_order] - 排序方向
   * @returns {Promise<{documents: Array, total: number, page: number, page_size: number}>}
   */
  listDocuments(params) {
    return request.get("/documents", { params });
  },

  /**
   * 删除文档
   * @param {number} id - 文档 ID
   * @returns {Promise<{message: string, id: number}>}
   */
  deleteDocument(id) {
    return request.delete(`/documents/${id}`);
  },

  /**
   * 获取文档处理进度 SSE 的 URL（供 EventSource 使用）
   * @param {number} id - 文档 ID
   * @returns {string} SSE 进度流地址
   */
  getDocumentProgressUrl(id) {
    return `/api/documents/${id}/progress`;
  },
};
