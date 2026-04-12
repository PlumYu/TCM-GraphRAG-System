<template>
  <div class="app-layout">
    <aside class="sidebar">
      <div class="brand">
        <span class="logo">🌿</span>
        <span class="title">本草·循证</span>
      </div>

      <nav class="nav-menu">
        <router-link to="/home" class="nav-item" :class="{ active: isActive('/home') }">
          🏠 首页
        </router-link>
        <router-link to="/constitution" class="nav-item" :class="{ active: isActive('/constitution') }">
          🧬 体质测试
        </router-link>
        <router-link to="/chat" class="nav-item" :class="{ active: isActive('/chat') }">
          🤖 AI 问答
        </router-link>
        <router-link to="/graph" class="nav-item" :class="{ active: isActive('/graph') }">
          🌐 知识图谱
        </router-link>
        <router-link to="/drugs" class="nav-item" :class="{ active: isActive('/drugs') }">
          💊 中成药库
        </router-link>
        <router-link to="/compare" class="nav-item" :class="{ active: isActive('/compare') }">
          ⚖️ 方剂对比
        </router-link>
        <router-link to="/medication" class="nav-item" :class="{ active: isActive('/medication') }">
          💉 用药管理
        </router-link>
      </nav>

      <div class="user-area">
        <div class="avatar">👤</div>
        <div class="user-info">
          <div class="username">{{ username }}</div>
          <router-link v-if="isSuperuser" to="/admin" class="admin-link">管理后台 →</router-link>
        </div>
        <button class="logout-btn" @click="handleLogout" title="退出登录">
          ⏻
        </button>
      </div>
    </aside>

    <main class="main-container">
      <router-view></router-view>
    </main>

    <!-- 退出确认弹窗 -->
    <div class="modal-overlay" v-if="showLogoutConfirm" @click.self="showLogoutConfirm = false">
      <div class="modal-card">
        <h3>退出确认</h3>
        <p>确定要退出登录吗？</p>
        <div class="modal-actions">
          <button class="btn-cancel" @click="showLogoutConfirm = false">取消</button>
          <button class="btn-confirm" @click="confirmLogout">确定退出</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { Message } from "../utils/message";

const router = useRouter();
const route = useRoute();

function isActive(path) {
  return route.path === path || route.path.startsWith(path + "/");
}

const username = ref(localStorage.getItem("username") || "PlumYu");
const isSuperuser = ref(localStorage.getItem("is_superuser") === "1");

const showLogoutConfirm = ref(false);

onMounted(() => {
  const storedName = localStorage.getItem("username");
  if (storedName) {
    username.value = storedName;
  }
});

const handleLogout = () => {
  showLogoutConfirm.value = true;
};

const confirmLogout = () => {
  localStorage.clear();
  router.push("/login");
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

.user-info {
  flex: 1;
  min-width: 0;
}

.username {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.85);
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.admin-link {
  display: inline-block;
  margin-top: 3px;
  font-size: 12px;
  color: var(--tcm-accent, #d4a017);
  text-decoration: none;
  transition: color 0.2s;
}

.admin-link:hover {
  color: #fff;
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
  background-image: url('/bg.svg');
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  background-attachment: fixed;
}

/* 弹窗 */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}
.modal-card {
  background: #fff;
  border-radius: 16px;
  padding: 32px;
  width: 340px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15);
  text-align: center;
}
.modal-card h3 { margin: 0 0 12px; font-size: 18px; color: var(--text-main); }
.modal-card p { margin: 0 0 24px; font-size: 14px; color: var(--text-secondary); }
.modal-actions { display: flex; justify-content: center; gap: 12px; }
.btn-cancel {
  background: #fff; border: 1px solid var(--border-color); padding: 8px 24px;
  border-radius: 8px; font-size: 14px; cursor: pointer; color: var(--text-secondary);
}
.btn-cancel:hover { border-color: var(--primary-color); color: var(--primary-color); }
.btn-confirm {
  background: var(--tcm-red, #c0392b); color: #fff; border: none; padding: 8px 24px;
  border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer;
}
.btn-confirm:hover { opacity: 0.9; }
</style>
