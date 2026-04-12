import request from "../utils/request";

export const drugsApi = {
  /** 分页列表 + 搜索 + 筛选 */
  list(params) {
    return request.get("/drugs", { params });
  },
  /** 按 ID 获取药品详情 */
  getDetail(id) {
    return request.get(`/drugs/${id}`);
  },
};
