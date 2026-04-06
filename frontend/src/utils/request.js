import axios from 'axios'
import { ElMessage } from 'element-plus'

// 创建 axios 实例
const service = axios.create({
  baseURL: '/api', // 统一 API 前缀
  timeout: 30000   // 请求超时时间（AI 生成可能需要较长时间）
})

// 1. 请求拦截器：每次请求前，自动把本地 Token 塞进 Header
service.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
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
    return response.data
  },
  (error) => {
    if (error.response) {
      const status = error.response.status

      if (status === 401) {
        localStorage.clear()
        ElMessage.error('登录已过期，请重新登录')
        window.location.href = '/login'
        return Promise.reject(new Error('登录已过期，请重新登录'))
      }

      const message = error.response.data?.detail || '服务器异常'
      ElMessage.error(`Error ${status}: ${message}`)
    } else {
      ElMessage.error('网络异常，请检查后端服务是否启动')
    }

    return Promise.reject(error)
  }
)

export default service
