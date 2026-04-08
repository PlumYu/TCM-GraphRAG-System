// frontend/src/router/index.js
import { createRouter, createWebHistory } from "vue-router";
// 引入页面组件
import Login from "../views/Login.vue";
import Register from "../views/Register.vue";
import Home from "../views/Home.vue";
import Chat from "../views/Chat.vue";
import MainLayout from "../layout/MainLayout.vue";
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
  } else {
    // 否则必须要有 token
    if (!token) {
      next("/login"); // 没登录就踢回 /login
    } else {
      next();
    }
  }
});

export default router;
