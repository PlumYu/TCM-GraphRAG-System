import request from "../utils/request";

/**
 * 👤 用户相关 API 封装
 */
export const userApi = {
  // 1. 登录接口
  login(data) {
    return request.post("/auth/login", data);
  },

  // 2. 注册接口
  register(data) {
    return request.post("/auth/register", data);
  },

  /**
   * 🌟 3. 统一体质测评提交接口 (支持 9题/60题)
   * @param {Object} data - 格式: { mode: 'pro'|'simple', answers: { "1": 5, ... } }
   */
  updateConstitution(data) {
    // 路径必须和后端 router.post("/user/constitution-test") 一致
    return request.post("/user/constitution-test", data);
  },

  /**
   * 🌟 4. 获取用户个人档案 (包含性别、最新体质结果等)
   */
  getProfile() {
    return request.get("/user/profile");
  },
};
