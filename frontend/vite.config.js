import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    tailwindcss()
  ],
  server: {
    host: '0.0.0.0', // 允许局域网访问
    proxy: {
      // 告诉 Vite：凡是 /api 开头的请求，都帮我转发到后台 8000 端口
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        // rewrite: (path) => path.replace(/^\/api/, '') // 我们的后端路由本身就有 /api 前缀，所以不需要 rewrite 去掉它
      }
    }
  }
})