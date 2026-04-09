<template>
  <div class="app-layout">
    <aside class="sidebar">
      <!-- Brand -->
      <div class="brand">
        <div class="brand-icon">
          <Leaf :size="22" :stroke-width="2.5" />
        </div>
        <div class="brand-text">
          <span class="brand-name">本草·循证</span>
          <span class="brand-sub">TCM GraphRAG</span>
        </div>
      </div>

      <!-- Navigation -->
      <nav class="nav-menu">
        <div class="nav-group">
          <span class="nav-group-label">主要功能</span>
          <router-link to="/home" class="nav-item" active-class="active">
            <Home :size="18" />
            <span>首页概览</span>
          </router-link>
          <router-link to="/chat" class="nav-item" active-class="active">
            <MessageCircle :size="18" />
            <span>AI 问诊</span>
          </router-link>
          <router-link to="/graph" class="nav-item" active-class="active">
            <Network :size="18" />
            <span>知识图谱</span>
          </router-link>
        </div>

        <div class="nav-group">
          <span class="nav-group-label">个人中心</span>
          <router-link to="/profile" class="nav-item" active-class="active">
            <UserCircle :size="18" />
            <span>体质档案</span>
          </router-link>
          <router-link to="/memories" class="nav-item" active-class="active">
            <Brain :size="18" />
            <span>记忆管理</span>
          </router-link>
        </div>

        <div v-if="hasRole(authStore.userRole, 'doctor')" class="nav-group">
          <span class="nav-group-label">专业工具</span>
          <router-link to="/documents" class="nav-item" active-class="active">
            <FileText :size="18" />
            <span>文档管理</span>
          </router-link>
        </div>

        <div v-if="hasRole(authStore.userRole, 'admin')" class="nav-group">
          <span class="nav-group-label">系统管理</span>
          <router-link to="/admin" class="nav-item" active-class="active">
            <Settings :size="18" />
            <span>管理后台</span>
          </router-link>
        </div>
      </nav>

      <!-- User Area -->
      <div class="user-area">
        <div class="user-info">
          <div class="user-avatar">
            <User :size="16" />
          </div>
          <div class="user-meta">
            <span class="user-name">{{ username }}</span>
            <span class="user-role">{{ roleLabel }}</span>
          </div>
        </div>
        <button class="logout-btn" @click="handleLogout" title="退出登录">
          <LogOut :size="16" />
        </button>
      </div>
    </aside>

    <main class="main-container">
      <router-view></router-view>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { userApi } from "../api/user";
import { useAuthStore, hasRole } from "../stores/authStore";
import {
  Home,
  MessageCircle,
  Network,
  UserCircle,
  Brain,
  FileText,
  Settings,
  User,
  LogOut,
  Leaf,
} from "lucide-vue-next";

const router = useRouter();
const authStore = useAuthStore();

const username = ref(localStorage.getItem("username") || "User");

const roleLabel = computed(() => {
  const labels = {
    admin: "管理员",
    doctor: "医师",
    student: "学生",
    patient: "普通用户",
  };
  return labels[authStore.userRole] || "普通用户";
});

onMounted(async () => {
  const storedName = localStorage.getItem("username");
  if (storedName) {
    username.value = storedName;
  }
  try {
    const res = await userApi.getProfile();
    const profileRole = res.data?.role || "patient";
    if (profileRole !== authStore.role) {
      authStore.role = profileRole;
      localStorage.setItem("role", profileRole);
    }
  } catch {
    // profile 获取失败不影响页面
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
.app-layout {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background-color: var(--bg-page);
}

/* ==========================================
   Sidebar
========================================== */
.sidebar {
  width: var(--sidebar-width);
  background-color: var(--bg-card);
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border);
  flex-shrink: 0;
}

/* Brand */
.brand {
  height: var(--header-height);
  display: flex;
  align-items: center;
  padding: 0 20px;
  gap: 12px;
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.brand-icon {
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, var(--brand) 0%, var(--brand-hover) 100%);
  border-radius: var(--radius);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.brand-name {
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: 0.5px;
}

.brand-sub {
  font-size: 11px;
  color: var(--text-muted);
  font-weight: 500;
  letter-spacing: 0.3px;
}

/* Navigation */
.nav-menu {
  flex: 1;
  padding: 16px 12px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.nav-group {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-group-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 0 12px 6px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: var(--radius);
  color: var(--text-secondary);
  font-size: 13.5px;
  font-weight: 500;
  transition: all var(--transition);
  text-decoration: none;
}

.nav-item:hover {
  background-color: var(--gray-100);
  color: var(--text-primary);
}

.nav-item.active {
  background-color: var(--brand-bg);
  color: var(--brand);
  font-weight: 600;
}

.nav-item.active svg {
  color: var(--brand);
}

/* User Area */
.user-area {
  padding: 12px 16px;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.user-avatar {
  width: 32px;
  height: 32px;
  background: var(--gray-100);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  flex-shrink: 0;
}

.user-meta {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.user-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-role {
  font-size: 11px;
  color: var(--text-muted);
}

.logout-btn {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: none;
  color: var(--text-muted);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--transition);
}

.logout-btn:hover {
  background: #fef2f2;
  color: var(--danger);
}

/* ==========================================
   Main Container
========================================== */
.main-container {
  flex: 1;
  overflow-y: auto;
  background-color: var(--bg-page);
}
</style>
