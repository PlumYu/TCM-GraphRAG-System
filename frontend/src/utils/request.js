import axios from 'axios'
import { Message } from './message'

// 创建 axios 实例
const service = axios.create({
  baseURL: '/api', // 统一 API 前缀
  timeout: 10000   // 请求超时时间
})

// 1. 请求拦截器：每次请求前，自动把本地 Token 塞进 Header
service.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      // 🚨 注意：这里必须严格遵循 "Bearer " + token 的格式
      config.headers['Authorization'] = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 2. 响应拦截器：专门对付 401 和其他错误
service.interceptors.response.use(
  (response) => {
    // 如果后端返回了业务代码（比如 res.data.code），可以在这里统一处理
    return response.data
  },
  (error) => {
    console.dir(error) // 调试用
    
    if (error.response) {
      const status = error.response.status
      
      // 🚨 重点：处理 401 凭证过期
      if (status === 401) {
        const isAuthPage = window.location.pathname === '/login' || window.location.pathname === '/register'
        const detail = error.response.data?.detail || '用户名或密码错误'

        if (isAuthPage) {
          // 登录/注册页：只显示错误提示，不跳转
          Message.error(detail)
        } else {
          // 其他页面：token 过期，清除并跳转
          Message.error('登录已过期，请重新登录')
          localStorage.clear()
          window.location.href = '/login'
        }
        return Promise.reject(new Error(detail))
      }
      
      // 其他错误处理（如 500, 403, 404）
      const message = error.response.data?.detail || '服务器异常'
      Message.error(`Error ${status}: ${message}`)
    } else {
      Message.error('网络异常，请检查后端服务是否启动')
    }
    
    return Promise.reject(error)
  }
)

export default service