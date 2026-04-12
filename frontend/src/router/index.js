// frontend/src/router/index.js
import { createRouter, createWebHistory } from "vue-router";
// 引入页面组件
import Login from "../views/Login.vue";
import Register from "../views/Register.vue";
import Home from "../views/Home.vue";
import Chat from "../views/Chat.vue";
import MainLayout from "../layout/MainLayout.vue";
import AdminLayout from "../layout/AdminLayout.vue";
import Graph from "../views/Graph.vue";
import ConstitutionTest from "../views/ConstitutionTest.vue";

const routes = [
  // 1. 单独的登录页
  {
    path: "/login",
    name: "Login",
    component: Login,
  },

  // 2. 单独的注册页
  {
    path: "/register",
    name: "Register",
    component: Register,
  },

  // 3. 系统内部页面 (带有侧边栏布局的)
  {
    path: "/",
    component: MainLayout,
    redirect: "/home",
    children: [
      { path: "home", component: Home },
      { path: "constitution", component: ConstitutionTest },
      { path: "chat", component: Chat },
      { path: "graph", component: Graph },
      { path: "drugs", component: () => import("../views/DrugDatabase.vue") },
      { path: "drugs/:id", component: () => import("../views/DrugDetail.vue") },
      { path: "compare", component: () => import("../views/DrugCompare.vue") },
      { path: "medication", component: () => import("../views/MedicationManager.vue") },
      { path: "articles/:id", component: () => import("../views/ArticleDetail.vue") },
    ],
  },

  // 4. 管理后台 (独立布局)
  {
    path: "/admin",
    component: AdminLayout,
    redirect: "/admin/dashboard",
    meta: { requiresAdmin: true },
    children: [
      { path: "dashboard", component: () => import("../views/Dashboard.vue") },
      { path: "articles", component: () => import("../views/admin/ArticleManager.vue") },
      { path: "articles/new", component: () => import("../views/admin/ArticleEditor.vue") },
      { path: "articles/:id/edit", component: () => import("../views/admin/ArticleEditor.vue") },
      { path: "drugs", component: () => import("../views/admin/DrugManager.vue") },
      { path: "users", component: () => import("../views/admin/UserManager.vue") },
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

  // 如果要去 登录 或 注册，直接放行
  if (to.path === "/login" || to.path === "/register") {
    next();
  } else if (!token) {
    next("/login");
  } else if (to.matched.some(r => r.meta.requiresAdmin) && localStorage.getItem("is_superuser") !== "1") {
    next("/home");
  } else {
    next();
  }
});

export default router;
