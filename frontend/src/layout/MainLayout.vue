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
        <router-link to="/graph" class="nav-item" active-class="active">
          🌐 知识图谱
        </router-link>
        <div class="nav-item disabled">📚 数据管理</div>
      </nav>

      <div class="user-area">
        <div class="avatar">👤</div>
        <div class="username">{{ username }}</div>
        <button class="logout-btn" @click="handleLogout" title="退出登录">⏻</button>
      </div>
    </aside>

    <main class="main-container">
      <router-view></router-view>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

/**
 * ✅ 动态获取用户名
 * 优先取 localStorage，如果没取到，根据你刚才的 Home 页面逻辑
 * 咱们这里默认显示 PlumYu
 */
const username = ref(localStorage.getItem('username') || 'PlumYu')

// 页面挂载时再次确认，防止登录后没刷新导致不显示
onMounted(() => {
  const storedName = localStorage.getItem('username')
  if (storedName) {
    username.value = storedName
  }
})

const handleLogout = () => {
  if(confirm('确定要退出登录吗？')) {
    localStorage.clear()
    router.push('/login')
  }
}
</script>

<style scoped>
/* 侧边栏背景颜色与你刚才喜欢的深色系完全同步 */
.app-layout { display: flex; height: 100vh; width: 100vw; overflow: hidden; background-color: #0f172a; }

.sidebar {
  width: 240px; background-color: #0f172a; color: white;
  display: flex; flex-direction: column;
  border-right: 1px solid rgba(255, 255, 255, 0.05);
}

.brand { height: 60px; display: flex; align-items: center; padding: 0 20px; font-size: 18px; font-weight: bold; border-bottom: 1px solid rgba(255, 255, 255, 0.05); }
.brand .logo { margin-right: 10px; }

.nav-menu { flex: 1; padding: 20px 10px; }
.nav-item {
  display: block; padding: 12px 16px; margin-bottom: 4px;
  border-radius: 8px; color: #94a3b8; text-decoration: none;
  font-size: 14px; transition: all 0.2s;
}
.nav-item:hover:not(.disabled) { background-color: rgba(255, 255, 255, 0.05); color: white; }
.nav-item.active { background-color: #3b82f6; color: white; box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3); }
.nav-item.disabled { opacity: 0.3; cursor: not-allowed; }

/* ✅ 修正后的用户区域样式 */
.user-area {
  padding: 15px; 
  background: rgba(255, 255, 255, 0.03); 
  display: flex; 
  align-items: center; 
  gap: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}
.avatar { 
  width: 32px; height: 32px; background: #1e293b; border-radius: 50%; 
  display: flex; align-items: center; justify-content: center; 
  border: 1px solid rgba(255, 255, 255, 0.1);
}
.username { 
  flex: 1; font-size: 14px; color: #cbd5e1; 
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.logout-btn { background: none; border: none; color: #f87171; cursor: pointer; font-size: 18px; }

.main-container { flex: 1; overflow-y: auto; background-color: #0f172a; }
</style>