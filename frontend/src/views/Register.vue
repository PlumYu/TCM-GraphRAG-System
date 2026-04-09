<template>
  <div class="register-page">
    <div class="register-card">
      <div class="header">
        <div class="logo-icon">
          <Leaf :size="24" />
        </div>
        <h2>创建账号</h2>
        <p>加入 本草·循证 知识图谱</p>
      </div>

      <div class="form-body">
        <Input v-model="form.username" label="用户名" placeholder="设置一个用户名" />
        <Input v-model="form.email" label="邮箱" placeholder="example@tcm.com" />
        <Input v-model="form.password" label="密码" type="password" placeholder="至少 8 位密码" />

        <div class="gender-selector">
          <span class="label">性别</span>
          <div class="gender-options">
            <button
              :class="['gender-btn', { active: form.gender === '男' }]"
              @click="form.gender = '男'"
            >
              <User :size="14" /> 先生
            </button>
            <button
              :class="['gender-btn', { active: form.gender === '女' }]"
              @click="form.gender = '女'"
            >
              <User :size="14" /> 女士
            </button>
          </div>
        </div>

        <button class="submit-btn" :disabled="loading" @click="handleRegister">
          <Loader2 v-if="loading" :size="18" class="spin" />
          <span v-else>立即注册</span>
        </button>

        <div class="footer">
          <span class="footer-text">已有账号？</span>
          <router-link to="/login" class="footer-link">去登录</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue";
import { useRouter } from "vue-router";
import { userApi } from "../api/user";
import { Message } from "../utils/message";
import { useAuthStore } from "../stores/authStore";
import Input from "../components/Input.vue";
import { Leaf, Loader2, User } from "lucide-vue-next";

const router = useRouter();
const loading = ref(false);
const authStore = useAuthStore();

const form = reactive({
  username: "",
  email: "",
  password: "",
  gender: "",
});

const handleRegister = async () => {
  if (!form.username || !form.password || !form.email) {
    return Message.warning("请将表单填写完整");
  }
  if (!form.gender) {
    return Message.warning("请选择性别，这对中医辨证非常重要");
  }
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(form.email)) {
    return Message.error("邮箱格式有误，请检查");
  }
  if (form.password.length < 8) {
    return Message.warning("密码长度至少 8 位");
  }

  loading.value = true;
  try {
    const res = await userApi.register(form);
    authStore.login(res.access_token, res.username, res.role || "patient");
    Message.success("注册成功！正在自动登录...");
    setTimeout(() => {
      router.push("/");
    }, 800);
  } catch (error) {
    console.error("注册流程异常", error);
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.register-page {
  height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, var(--accent-bg) 0%, var(--bg-page) 50%, var(--brand-bg) 100%);
}

.register-card {
  width: 100%;
  max-width: 400px;
  background: var(--bg-card);
  padding: 36px 40px;
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  border: 1px solid var(--border);
}

.header {
  text-align: center;
  margin-bottom: 28px;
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

/* Gender */
.gender-selector {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4px;
  margin-bottom: 20px;
}

.gender-selector .label {
  font-size: 14px;
  color: var(--text-secondary);
  font-weight: 600;
}

.gender-options {
  display: flex;
  gap: 8px;
}

.gender-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 7px 16px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
  background: var(--bg-page);
  transition: all var(--transition);
}

.gender-btn.active {
  background: var(--brand-bg);
  border-color: var(--brand);
  color: var(--brand);
  font-weight: 600;
}

/* Submit */
.submit-btn {
  width: 100%;
  padding: 12px;
  margin-top: 4px;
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
