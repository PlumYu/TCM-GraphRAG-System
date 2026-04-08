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
        <router-link to="/constitution" class="nav-item" active-class="active">
          🧬 体质测试
        </router-link>
        <router-link to="/chat" class="nav-item" active-class="active">
          🤖 AI 问答
        </router-link>
        <router-link to="/graph" class="nav-item" active-class="active">
          🌐 知识图谱
        </router-link>
        <router-link to="/drugs" class="nav-item" active-class="active">
          💊 中成药库
        </router-link>
        <router-link to="/medication" class="nav-item" active-class="active">
          💉 用药管理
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

const router = useRouter();

/**
 * ✅ 动态获取用户名
 */
const username = ref(localStorage.getItem("username") || "PlumYu");

onMounted(() => {
  const storedName = localStorage.getItem("username");
  if (storedName) {
    username.value = storedName;
  }
});

const handleLogout = () => {
  if (confirm("确定要退出登录吗？")) {
    localStorage.clear();
    router.push("/login");
  }
};
</script>

<style scoped>
/* ==========================================
   🌿 全局布局：宣纸色背景
========================================== */
.app-layout {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background-color: var(--bg-color);
}

/* ==========================================
   侧边栏：草药绿渐变 + 古典气质
========================================== */
.sidebar {
  width: 240px;
  background: var(--sidebar-bg);
  color: #e8f0e8;
  display: flex;
  flex-direction: column;
  box-shadow: 2px 0 12px rgba(45, 95, 45, 0.15);
}

.brand {
  height: 65px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  font-size: 20px;
  font-weight: 700;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  color: #ffffff;
  font-family: 'Noto Serif SC', serif;
  letter-spacing: 2px;
}
.brand .logo {
  margin-right: 10px;
  font-size: 24px;
}

/* ==========================================
   导航菜单：暗底亮字 + 金色激活态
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
  color: rgba(255, 255, 255, 0.65);
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s;
}

.nav-item:hover:not(.disabled) {
  background-color: rgba(255, 255, 255, 0.1);
  color: #ffffff;
}

.nav-item.active {
  background: linear-gradient(135deg, var(--tcm-accent), #d4a017);
  color: #ffffff;
  box-shadow: 0 4px 12px rgba(184, 134, 11, 0.35);
  font-weight: 600;
}

.nav-item.disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* ==========================================
   用户区域：深绿底 + 暖色文字
========================================== */
.user-area {
  padding: 15px;
  background: rgba(0, 0, 0, 0.15);
  display: flex;
  align-items: center;
  gap: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.avatar {
  width: 32px;
  height: 32px;
  background: rgba(255, 255, 255, 0.15);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid rgba(255, 255, 255, 0.2);
  font-size: 14px;
}

.username {
  flex: 1;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.85);
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.logout-btn {
  background: none;
  border: none;
  color: #f0a0a0;
  cursor: pointer;
  font-size: 18px;
  transition: transform 0.2s;
}

.logout-btn:hover {
  transform: scale(1.1);
  color: #ff6b6b;
}

/* ==========================================
   右侧主容器
========================================== */
.main-container {
  flex: 1;
  overflow-y: auto;
  background-color: var(--bg-color);
}
</style>
