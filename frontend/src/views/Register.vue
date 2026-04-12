<template>
  <div class="register-page">
    <div class="register-card">
      <div class="header">
        <div class="logo">🌿</div>
        <h2>创建账号</h2>
        <p>加入 本草·循证 知识图谱</p>
      </div>

      <div class="form-body">
        <div class="inputs-group">
          <Input
            v-model="form.username"
            label="用户名"
            placeholder="设置一个用户名"
          />
          <Input
            v-model="form.email"
            label="邮箱"
            placeholder="example@tcm.com"
          />
          <Input
            v-model="form.password"
            label="密码"
            type="password"
            placeholder="设置登录密码"
          />
        </div>

        <div class="gender-selector">
          <span class="label">性别</span>
          <div class="gender-options">
            <div
              class="gender-btn"
              :class="{ active: form.gender === '男' }"
              @click="form.gender = '男'"
            >
              👦 先生
            </div>
            <div
              class="gender-btn"
              :class="{ active: form.gender === '女' }"
              @click="form.gender = '女'"
            >
              👧 女士
            </div>
          </div>
        </div>

        <Button :loading="loading" @click="handleRegister">立即注册</Button>

        <div class="footer">
          <span style="color: #666; font-size: 14px; margin-right: 5px"
            >已有账号？</span
          >
          <Button
            type="text"
            style="display: inline; width: auto; padding: 0"
            @click="$router.push('/login')"
            >去登录</Button
          >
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

import Input from "../components/Input.vue";
import Button from "../components/Button.vue";

const router = useRouter();
const loading = ref(false);

const form = reactive({
  username: "",
  email: "",
  password: "",
  gender: "",
});

const handleRegister = async () => {
  if (!form.username || !form.password || !form.email) {
    return Message.warning("请将表单填写完整哦~");
  }
  if (!form.gender) {
    return Message.warning("请告诉小元您的性别哦，这对中医辨证非常重要！");
  }
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(form.email)) {
    return Message.error("邮箱格式有误，请检查是否包含 @ 和正确的域名");
  }
  if (form.password.length < 6) {
    return Message.warning("为了您的账号安全，密码长度至少需要 6 位");
  }

  loading.value = true;
  try {
    const res = await userApi.register(form);
    localStorage.setItem("token", res.access_token);
    localStorage.setItem("username", res.username);
    localStorage.setItem("is_superuser", res.is_superuser ? "1" : "0");
    Message.success("注册成功！正在为您自动登录 🎉");
    setTimeout(() => {
      router.push("/");
    }, 1000);
  } catch (error) {
    console.error("注册流程异常", error);
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
/* --- 基础布局：保持 Login 同款纯净感 --- */
.register-page {
  height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: var(--bg-color) url('/bg.webp') center / cover no-repeat;
}

.register-card {
  width: 100%;
  max-width: 400px;
  background: white;
  padding: 32px 40px; /* 🌟 压缩：上下 padding 减小，让卡片变短 */
  border-radius: 16px;
  box-shadow:
    0 20px 25px -5px rgba(0, 0, 0, 0.1),
    0 10px 10px -5px rgba(0, 0, 0, 0.04);
}

.header {
  text-align: center;
  margin-bottom: 24px;
} /* 🌟 压缩：下边距减小 */
.logo {
  font-size: 40px;
  margin-bottom: 4px;
} /* 🌟 压缩：图标边距减小 */
.header h2 {
  margin: 0;
  font-size: 24px;
  color: #1f2937;
}
.header p {
  margin: 4px 0 0;
  color: #6b7280;
  font-size: 14px;
}

/* --- 表单布局：方案二的核心精髓 --- */
.form-body {
  display: flex;
  flex-direction: column;
  gap: 18px; /* 🌟 调整：这是大块（Inputs组、性别、按钮）之间的间距 */
}

.inputs-group {
  display: flex;
  flex-direction: column;
}

/* --- 性别选择器：精致化压缩 --- */
.gender-selector {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4px;
}
.gender-selector .label {
  font-size: 14px;
  color: #374151;
  font-weight: 500;
}
.gender-options {
  display: flex;
  gap: 10px;
}
.gender-btn {
  padding: 6px 16px; /* 🌟 压缩：按钮内边距减小 */
  border-radius: 8px;
  border: 1px solid var(--border-color);
  color: var(--text-light);
  font-size: 13px; /* 🌟 微调：字体稍小一点点 */
  cursor: pointer;
  background: var(--bg-color);
  transition: all 0.2s;
}
.gender-btn.active {
  background: var(--primary-light);
  border-color: var(--primary-color);
  color: var(--primary-hover);
  font-weight: 600;
}

/* --- 按钮与页脚 --- */
.form-body > :deep(button:not(.is-text)) {
  padding: 12px; /* 🌟 压缩：按钮高度稍微降一点 */
}

.footer {
  margin-top: 8px; /* 🌟 压缩：离上面更近 */
  text-align: center;
  display: flex;
  justify-content: center;
  align-items: center;
}
</style>
