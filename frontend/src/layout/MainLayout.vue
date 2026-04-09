<template>
  <div class="app-layout">
    <aside class="sidebar">
      <div class="brand">
        <span class="logo">🌿</span>
        <span class="title">本草·循证</span>
      </div>

      <nav class="nav-menu">
        <router-link to="/home" class="nav-item" active-class="active">
          🏠 首页
        </router-link>
        <router-link to="/chat" class="nav-item" active-class="active">
          💬 对话
        </router-link>
        <router-link to="/profile" class="nav-item" active-class="active">
          🌿 体质档案
        </router-link>
        <router-link to="/memories" class="nav-item" active-class="active">
          🧠 记忆管理
        </router-link>
        <router-link v-if="hasRole(authStore.userRole, 'doctor')" to="/documents" class="nav-item" active-class="active">
          📄 文档管理
        </router-link>
        <router-link to="/graph" class="nav-item" active-class="active">
          📊 知识图谱
        </router-link>
        <router-link v-if="hasRole(authStore.userRole, 'admin')" to="/admin" class="nav-item" active-class="active">
          ⚙️ 管理后台
        </router-link>
      </nav>

      <div class="user-area">
        <div class="avatar">👤</div>
        <div class="username">{{ username }}</div>
        <button class="logout-btn" @click="handleLogout" title="退出登录">
          ⏻
        </button>
      </div>
    </aside>

    <main class="main-container">
      <router-view></router-view>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { userApi } from "../api/user";
import { useAuthStore, hasRole } from "../stores/authStore";

const router = useRouter();
const authStore = useAuthStore();

/**
 * 动态获取用户名
 */
const username = ref(localStorage.getItem("username") || "PlumYu");

onMounted(async () => {
  const storedName = localStorage.getItem("username");
  if (storedName) {
    username.value = storedName;
  }
  // 从 /user/profile 获取角色信息（per D-08: 旧 JWT 兼容）
  try {
    const res = await userApi.getProfile();
    const profileRole = res.data?.role || "patient";
    // 同步角色到 authStore（兼容旧 token 用户首次访问）
    if (profileRole !== authStore.role) {
      authStore.role = profileRole;
      localStorage.setItem("role", profileRole);
    }
  } catch {
    // 获取失败不影响页面展示，使用 localStorage 中的角色
  }
});

const handleLogout = () => {
  if (confirm("确定要退出登录吗？")) {
    authStore.logout();
    router.push("/login");
  }
};
</script>

<style scoped>
/* ==========================================
   🌿 全局布局：柔和浅色背景
========================================== */
.app-layout {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background-color: #f8fafc; /* 与聊天界面的底色完美融合 */
}

/* ==========================================
   侧边栏：纯白底色 + 浅灰边框
========================================== */
.sidebar {
  width: 240px;
  background-color: #ffffff;
  color: #1e293b;
  display: flex;
  flex-direction: column;
  border-right: 1px solid #e2e8f0;
  box-shadow: 1px 0 5px rgba(0, 0, 0, 0.02); /* 微微的立体感 */
}

.brand {
  height: 65px; /* 与右侧 Header 高度对齐 */
  display: flex;
  align-items: center;
  padding: 0 20px;
  font-size: 18px;
  font-weight: 600;
  border-bottom: 1px solid #e2e8f0;
}
.brand .logo {
  margin-right: 10px;
}

/* ==========================================
   导航菜单：舒适的悬浮态与激活态
========================================== */
.nav-menu {
  flex: 1;
  padding: 20px 10px;
}

.nav-item {
  display: block;
  padding: 12px 16px;
  margin-bottom: 4px;
  border-radius: 8px;
  color: #64748b; /* 默认使用低调的灰蓝色 */
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s;
}

.nav-item:hover:not(.disabled) {
  background-color: #f1f5f9;
  color: #0f172a;
}

.nav-item.active {
  background-color: #3b82f6;
  color: white;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.25);
}

.nav-item.disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* ==========================================
   用户区域：清爽的头像与文字
========================================== */
.user-area {
  padding: 15px;
  background: #ffffff;
  display: flex;
  align-items: center;
  gap: 12px;
  border-top: 1px solid #e2e8f0;
}

.avatar {
  width: 32px;
  height: 32px;
  background: #f8fafc;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid #e2e8f0;
  font-size: 14px;
}

.username {
  flex: 1;
  font-size: 14px;
  color: #334155;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.logout-btn {
  background: none;
  border: none;
  color: #ef4444;
  cursor: pointer;
  font-size: 18px;
  transition: transform 0.2s;
}

.logout-btn:hover {
  transform: scale(1.1);
}

/* ==========================================
   右侧主容器
========================================== */
.main-container {
  flex: 1;
  overflow-y: auto;
  background-color: #f8fafc;
}
</style>
