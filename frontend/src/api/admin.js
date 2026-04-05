import request from "../utils/request";

/**
 * 管理后台 API 封装（超级用户专属）
 */
export const adminApi = {
  /**
   * 获取中药列表（分页+搜索）
   * @param {Object} params - 查询参数
   * @param {number} params.page - 页码
   * @param {number} params.page_size - 每页数量
   * @param {string} [params.search] - 搜索关键词
   * @returns {Promise<{drugs: Array, total: number, page: number, page_size: number}>}
   */
  listAdminDrugs(params) {
    return request.get("/admin/drugs", { params });
  },

  /**
   * 创建中药条目
   * @param {Object} data - 中药数据
   * @returns {Promise<DrugAdminOut>}
   */
  createDrug(data) {
    return request.post("/admin/drugs", data);
  },

  /**
   * 更新中药条目
   * @param {number} id - 中药 ID
   * @param {Object} data - 更新数据（仅非 null 字段生效）
   * @returns {Promise<DrugAdminOut>}
   */
  updateDrug(id, data) {
    return request.put(`/admin/drugs/${id}`, data);
  },

  /**
   * 删除中药条目
   * @param {number} id - 中药 ID
   * @returns {Promise<{message: string, id: number, sync_status: string}>}
   */
  deleteDrug(id) {
    return request.delete(`/admin/drugs/${id}`);
  },
};
