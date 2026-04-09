// frontend/src/router/index.js
import { createRouter, createWebHistory } from "vue-router";
import { hasRole } from "../stores/authStore";
// 引入页面组件
import Login from "../views/Login.vue";
import Register from "../views/Register.vue";
import Home from "../views/Home.vue";
import Chat from "../views/Chat.vue";
import MainLayout from "../layout/MainLayout.vue";
import Graph from "../views/Graph.vue";
import ConstitutionTest from "../views/ConstitutionTest.vue";
import Profile from "../views/Profile.vue";
import Memories from "../views/Memories.vue";
import Documents from "../views/Documents.vue";
import Admin from "../views/Admin.vue";

const routes = [
  // ✅ 1. 单独的登录页
  {
    path: "/login",
    name: "Login",
    component: Login,
  },

  // ✅ 2. 单独的注册页
  {
    path: "/register",
    name: "Register",
    component: Register,
  },

  // ✅ 3. 系统内部页面 (带有侧边栏布局的)
  {
    path: "/",
    component: MainLayout,
    redirect: "/home", // 访问 / 自动跳到 /home
    children: [
      { path: "home", component: Home },
      { path: "constitution", component: ConstitutionTest },
      { path: "chat", component: Chat },
      { path: "profile", component: Profile },
      { path: "memories", component: Memories },
      { path: "documents", component: Documents, meta: { requiredRole: "doctor" } },
      { path: "graph", component: Graph },
      { path: "admin", component: Admin, meta: { requiredRole: "admin" } },
    ],
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem("token");

  // 登录和注册页直接放行
  if (to.path === "/login" || to.path === "/register") {
    return next();
  }

  // 未登录踢回登录页
  if (!token) {
    return next("/login");
  }

  // D-11: 角色权限检查
  const requiredRole = to.meta?.requiredRole;
  if (requiredRole) {
    const userRole = localStorage.getItem("role") || "patient";
    if (!hasRole(userRole, requiredRole)) {
      return next("/home");
    }
  }

  next();
});

export default router;
