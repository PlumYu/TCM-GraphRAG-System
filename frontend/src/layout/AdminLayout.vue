<template>
  <div class="admin-layout">
    <aside class="admin-sidebar">
      <div class="brand">
        <span class="logo">⚙️</span>
        <span class="title">管理后台</span>
      </div>

      <nav class="nav-menu">
        <router-link to="/admin/dashboard" class="nav-item" :class="{ active: isActive('/admin/dashboard') }">
          📊 数据大屏
        </router-link>
        <router-link to="/admin/articles" class="nav-item" :class="{ active: isActive('/admin/articles') }">
          📝 内容管理
        </router-link>
        <router-link to="/admin/drugs" class="nav-item" :class="{ active: isActive('/admin/drugs') }">
          💊 中药管理
        </router-link>
        <router-link to="/admin/users" class="nav-item" :class="{ active: isActive('/admin/users') }">
          👥 用户管理
        </router-link>
      </nav>

      <div class="sidebar-bottom">
        <router-link to="/home" class="back-link">
          ← 返回前台
        </router-link>
        <div class="user-area">
          <div class="avatar">👤</div>
          <div class="username">{{ username }}</div>
          <button class="logout-btn" @click="showLogoutConfirm = true" title="退出登录">
            ⏻
          </button>
        </div>
      </div>
    </aside>

    <main class="admin-main">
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
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()

function isActive(path) {
  return route.path === path || route.path.startsWith(path + "/");
}
const username = ref(localStorage.getItem('username') || 'Admin')
const showLogoutConfirm = ref(false)

const confirmLogout = () => {
  localStorage.clear()
  router.push('/login')
}
</script>

<style scoped>
.admin-layout {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background-color: var(--bg-color);
}

.admin-sidebar {
  width: 220px;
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
  font-size: 18px;
  font-weight: 700;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  color: #ffffff;
  letter-spacing: 1px;
}

.brand .logo {
  margin-right: 10px;
  font-size: 22px;
}

.nav-menu {
  flex: 1;
  padding: 20px 10px;
}

.nav-item {
  display: block;
  padding: 12px 16px;
  margin-bottom: 4px;
  border-radius: 8px;
  color: rgba(255, 255, 255, 0.6);
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s;
}

.nav-item:hover {
  background-color: rgba(255, 255, 255, 0.08);
  color: #ffffff;
}

.nav-item.active {
  background: linear-gradient(135deg, var(--tcm-accent), #d4a017);
  color: #ffffff;
  box-shadow: 0 4px 12px rgba(184, 134, 11, 0.35);
  font-weight: 600;
}

.sidebar-bottom {
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}

.back-link {
  display: block;
  padding: 14px 20px;
  color: rgba(255, 255, 255, 0.5);
  text-decoration: none;
  font-size: 13px;
  transition: color 0.2s;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.back-link:hover {
  color: #ffffff;
}

.user-area {
  padding: 15px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar {
  width: 32px;
  height: 32px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid rgba(255, 255, 255, 0.15);
  font-size: 14px;
}

.username {
  flex: 1;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.8);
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

.admin-main {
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
