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
          🤖 AI 问答
        </router-link>
        <div class="nav-item disabled">🕸️ 知识图谱</div>
        <div class="nav-item disabled">📚 数据管理</div>
      </nav>

      <div class="user-area">
        <div class="avatar">👤</div>
        <div class="username">{{ username }}</div>
        <button class="logout-btn" @click="handleLogout" title="退出">⏻</button>
      </div>
    </aside>

    <main class="main-container">
      <router-view></router-view>
    </main>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const username = ref(localStorage.getItem('username') || 'User')

const handleLogout = () => {
  if(confirm('确定要退出登录吗？')) {
    localStorage.clear()
    router.push('/login')
  }
}
</script>

<style scoped>
/* 布局容器 */
.app-layout { display: flex; height: 100vh; width: 100vw; overflow: hidden; }

/* 侧边栏样式 */
.sidebar {
  width: 240px; background-color: #202123; color: white;
  display: flex; flex-direction: column;
  border-right: 1px solid #333;
}

.brand { height: 60px; display: flex; align-items: center; padding: 0 20px; font-size: 18px; font-weight: bold; border-bottom: 1px solid #333; }
.brand .logo { margin-right: 10px; }

.nav-menu { flex: 1; padding: 20px 10px; }
.nav-item {
  display: block; padding: 12px 16px; margin-bottom: 4px;
  border-radius: var(--radius); color: #9ca3af; text-decoration: none;
  font-size: 14px; transition: all 0.2s;
}
.nav-item:hover:not(.disabled) { background-color: #343541; color: white; }
.nav-item.active { background-color: var(--primary-color); color: white; }
.nav-item.disabled { opacity: 0.4; cursor: not-allowed; }

.user-area {
  padding: 15px; background: #343541; display: flex; align-items: center; gap: 10px;
}
.avatar { width: 32px; height: 32px; background: #555; border-radius: 50%; display: flex; align-items: center; justify-content: center; }
.username { flex: 1; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}
.logout-btn { background: none; border: none; color: #ef4444; cursor: pointer; font-size: 18px; }
.logout-btn:hover { opacity: 0.8; }

/* 内容区样式 */
.main-container { flex: 1; background-color: var(--bg-color); overflow-y: auto; padding: 0; position: relative;}
</style>