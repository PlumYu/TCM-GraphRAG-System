import request from "../utils/request";

/**
 * 文章管理 API 封装
 */
export const articlesApi = {
  // 公开接口：获取已发布文章列表
  getList(params) {
    return request.get("/articles", { params });
  },

  // 公开接口：获取个性化推荐文章列表
  getRecommended(params) {
    return request.get("/articles/recommended", { params });
  },

  // 公开接口：获取文章详情
  getDetail(id) {
    return request.get(`/articles/${id}`);
  },

  // 管理员：获取所有文章（含草稿）
  adminList(params) {
    return request.get("/admin/articles", { params });
  },

  // 管理员：创建文章
  create(data) {
    return request.post("/admin/articles", data);
  },

  // 管理员：更新文章
  update(id, data) {
    return request.put(`/admin/articles/${id}`, data);
  },

  // 管理员：删除文章
  delete(id) {
    return request.delete(`/admin/articles/${id}`);
  },

  // 管理员：上传文件（图片/视频）
  upload(file) {
    const formData = new FormData();
    formData.append("file", file);
    return request.post("/admin/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 60000,
    });
  },
};
