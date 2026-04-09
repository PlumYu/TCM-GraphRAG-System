<template>
  <div class="login-page">
    <div class="login-card">
      <div class="header">
        <div class="logo-icon">
          <Leaf :size="24" />
        </div>
        <h2>欢迎回来</h2>
        <p>登录 本草·循证 AI 系统</p>
      </div>

      <div class="form-body">
        <Input v-model="username" label="用户名" placeholder="请输入用户名" />
        <Input
          v-model="password"
          label="密码"
          type="password"
          placeholder="请输入密码"
          @enter="handleLogin"
        />

        <button class="submit-btn" :disabled="loading" @click="handleLogin">
          <Loader2 v-if="loading" :size="18" class="spin" />
          <span v-else>立即登录</span>
        </button>

        <div class="footer">
          <span class="footer-text">还没有账号？</span>
          <router-link to="/register" class="footer-link">去注册</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { userApi } from "../api/user";
import { useAuthStore } from "../stores/authStore";
import Input from "../components/Input.vue";
import { Leaf, Loader2 } from "lucide-vue-next";

const router = useRouter();
const username = ref("");
const password = ref("");
const loading = ref(false);
const authStore = useAuthStore();

const handleLogin = async () => {
  if (!username.value || !password.value) return alert("请输入完整信息");

  loading.value = true;
  try {
    const res = await userApi.login({
      username: username.value,
      password: password.value,
    });

    authStore.login(res.access_token, res.username, res.role || "patient");
    router.push("/");
  } catch (error) {
    console.error("登录流程异常", error);
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, var(--brand-bg) 0%, var(--bg-page) 50%, var(--accent-bg) 100%);
}

.login-card {
  width: 100%;
  max-width: 400px;
  background: var(--bg-card);
  padding: 40px;
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  border: 1px solid var(--border);
}

.header {
  text-align: center;
  margin-bottom: 32px;
}

.logo-icon {
  width: 56px;
  height: 56px;
  margin: 0 auto 16px;
  background: linear-gradient(135deg, var(--brand) 0%, var(--brand-hover) 100%);
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.header h2 {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
}

.header p {
  margin: 6px 0 0;
  color: var(--text-muted);
  font-size: 14px;
}

.form-body {
  display: flex;
  flex-direction: column;
}

.submit-btn {
  width: 100%;
  padding: 12px;
  margin-top: 8px;
  border: none;
  border-radius: var(--radius);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
  background: var(--brand);
  color: white;
  transition: all var(--transition);
}

.submit-btn:hover:not(:disabled) {
  background: var(--brand-hover);
}

.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  100% { transform: rotate(360deg); }
}

.footer {
  margin-top: 20px;
  text-align: center;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
}

.footer-text {
  color: var(--text-muted);
  font-size: 13px;
}

.footer-link {
  color: var(--brand);
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
}

.footer-link:hover {
  text-decoration: underline;
}
</style>
