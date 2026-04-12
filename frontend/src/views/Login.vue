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
        <Input
          v-model="password"
          label="密码"
          type="password"
          placeholder="请输入密码"
          @enter="handleLogin"
        />

        <Button :loading="loading" @click="handleLogin">立即登录</Button>

        <div class="footer">
          <Button type="text" @click="$router.push('/register')"
            >没有账号？去注册</Button
          >
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { userApi } from "../api/user";
import { Message } from "../utils/message";
import Input from "../components/Input.vue";
import Button from "../components/Button.vue";

const router = useRouter();
const username = ref("");
const password = ref("");
const loading = ref(false);

const handleLogin = async () => {
  if (!username.value || !password.value) return Message.warning("请输入完整信息");

  loading.value = true;
  try {
    // ✅ 使用封装好的 login 接口
    const res = await userApi.login({
      username: username.value,
      password: password.value,
    });

    // 这里的 res 已经是拦截器处理过的 res.data 了
    localStorage.setItem("token", res.access_token);
    localStorage.setItem("username", res.username);
    localStorage.setItem("is_superuser", res.is_superuser ? "1" : "0");

    // 登录成功，直接起飞
    router.push("/");
  } catch (error) {
    // 🚨 注意：大部分通用报错已经在 request.js 拦截器里 alert 过了
    // 如果这里需要特殊的业务逻辑处理，才写在 catch 里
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
  background: var(--bg-color) url('/bg.webp') center / cover no-repeat;
}
.login-card {
  width: 100%;
  max-width: 400px;
  background: white;
  padding: 40px;
  border-radius: 16px;
  box-shadow:
    0 20px 25px -5px rgba(0, 0, 0, 0.1),
    0 10px 10px -5px rgba(0, 0, 0, 0.04);
}
.header {
  text-align: center;
  margin-bottom: 30px;
}
.logo {
  font-size: 48px;
  margin-bottom: 10px;
}
.header h2 {
  margin: 0;
  font-size: 24px;
  color: var(--text-main);
}
.header p {
  margin: 8px 0 0;
  color: var(--text-light);
  font-size: 14px;
}
.footer {
  margin-top: 10px;
  text-align: center;
}
</style>
