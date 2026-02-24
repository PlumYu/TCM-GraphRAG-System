import request from '../utils/request'

/**
 * 👤 用户认证相关 API 封装
 */
export const userApi = {
  // 1. 登录接口
  login(data) {
    return request.post('/auth/login', data)
  },

  // 2. 注册接口（预留）
  register(data) {
    return request.post('/auth/register', data)
  }
}