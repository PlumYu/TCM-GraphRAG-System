<template>
  <div class="login-page">
    <div class="login-card">
      <div class="header">
        <div class="logo">🌿</div>
        <h2>欢迎回来</h2>
        <p>登录 本草·循证 AI 系统</p>
      </div>

      <div class="form-body">
        <Input v-model="username" label="用户名" placeholder="请输入用户名" />
        <Input v-model="password" label="密码" type="password" placeholder="请输入密码" @enter="handleLogin" />
        
        <Button :loading="loading" @click="handleLogin">立即登录</Button>
        
        <div class="footer">
          <Button type="text" @click="$router.push('/register')">没有账号？去注册</Button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
// ✅ 引用路径变了
import Input from '../components/Input.vue'
import Button from '../components/Button.vue'

const router = useRouter()
const username = ref('')
const password = ref('')
const loading = ref(false)

const handleLogin = async () => {
  if (!username.value || !password.value) return alert('请输入完整信息')
  
  loading.value = true
  try {
    const res = await axios.post('/api/auth/login', {
      username: username.value,
      password: password.value
    })
    localStorage.setItem('token', res.data.access_token)
    localStorage.setItem('username', res.data.username)
    router.push('/')
  } catch (error) {
    alert('登录失败: ' + (error.response?.data?.detail || '未知错误'))
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  height: 100vh; display: flex; justify-content: center; align-items: center;
  background: radial-gradient(circle at top right, #e3fdf5, #f4f6f8);
}
.login-card {
  width: 100%; max-width: 400px;
  background: white; padding: 40px; border-radius: 16px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
}
.header { text-align: center; margin-bottom: 30px; }
.logo { font-size: 48px; margin-bottom: 10px; }
.header h2 { margin: 0; font-size: 24px; color: var(--text-main); }
.header p { margin: 8px 0 0; color: var(--text-light); font-size: 14px; }
.footer { margin-top: 10px; text-align: center; }
</style>