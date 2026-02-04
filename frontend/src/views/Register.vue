<template>
  <div class="register-page">
    <div class="register-card">
      <div class="header">
        <div class="logo">✨</div>
        <h2>创建账号</h2>
        <p>加入 本草·循证 知识图谱</p>
      </div>

      <div class="form-body">
        <Input v-model="username" label="用户名" placeholder="设置一个用户名" />
        <Input v-model="email" label="邮箱" placeholder="example@tcm.com" />
        <Input v-model="password" label="密码" type="password" placeholder="设置登录密码" />
        
        <Button :loading="loading" @click="handleRegister">立即注册</Button>
        
        <div class="footer">
          <span style="color: #666; font-size: 14px; margin-right: 5px;">已有账号？</span>
          <Button type="text" style="display: inline; width: auto; padding: 0;" @click="$router.push('/login')">去登录</Button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import Input from '../components/Input.vue'
import Button from '../components/Button.vue'

const router = useRouter()
const loading = ref(false)

// 这里用 reactive 管理表单更方便
const form = reactive({
  username: '',
  email: '',
  password: ''
})

const handleRegister = async () => {
  if (!form.username || !form.password || !form.email) return alert('请填写完整')
  
  loading.value = true
  try {
    const res = await axios.post('/api/auth/register', form)
    
    // 注册成功后自动登录
    localStorage.setItem('token', res.data.access_token)
    localStorage.setItem('username', res.data.username)
    router.push('/')
    
  } catch (error) {
    alert('注册失败: ' + (error.response?.data?.detail || '未知错误'))
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
/* 复用 Login 的样式，保持一致性 */
.register-page {
  height: 100vh; display: flex; justify-content: center; align-items: center;
  background: radial-gradient(circle at bottom left, #e3fdf5, #f4f6f8);
}
.register-card {
  width: 100%; max-width: 400px;
  background: white; padding: 40px; border-radius: 16px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
}
.header { text-align: center; margin-bottom: 30px; }
.logo { font-size: 48px; margin-bottom: 10px; }
.header h2 { margin: 0; font-size: 24px; color: var(--text-main); }
.header p { margin: 8px 0 0; color: var(--text-light); font-size: 14px; }
.footer { margin-top: 20px; text-align: center; display: flex; justify-content: center; align-items: center;}
</style>