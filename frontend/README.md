# 本草·循证 - 前端

Vue 3 + Vite + Pinia + Element Plus + Tailwind CSS

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | 5.5.24 | 前端框架 |
| Vite | 7.2.5 | 构建工具 |
| Pinia | 3.0.4 | 状态管理 |
| Element Plus | 2.13.6 | UI 组件库 |
| Tailwind CSS | 4.2.2 | CSS 框架 |
| Vitest | 4.1.x | 测试框架 |

## 目录结构

```
src/
├── api/           # API 封装
│   ├── chat.js    # 对话 API
│   ├── memory.js  # 记忆 API
│   └── user.js    # 用户 API
├── components/    # 组件
│   ├── MarkdownRenderer.vue
│   └── ConflictWarningCard.vue
├── composables/   # 组合式函数
│   └── useSSEStream.ts
├── layout/        # 布局
│   └── MainLayout.vue
├── router/        # 路由
├── stores/        # Pinia 状态
│   ├── authStore.ts
│   └── chatStore.ts
└── views/         # 页面
    ├── Chat.vue
    ├── Profile.vue
    ├── Memories.vue
    └── ...
```

## 开发命令

```bash
npm install      # 安装依赖
npm run dev      # 开发服务器
npm run build    # 生产构建
npm run test     # 运行测试
```

## 页面路由

| 路由 | 页面 | 功能 |
|------|------|------|
| `/login` | Login.vue | 登录 |
| `/register` | Register.vue | 注册 |
| `/home` | Home.vue | 首页 |
| `/chat` | Chat.vue | AI 对话 |
| `/profile` | Profile.vue | 体质档案 |
| `/memories` | Memories.vue | 记忆管理 |
| `/constitution` | ConstitutionTest.vue | 体质测评 |
| `/graph` | Graph.vue | 知识图谱 |