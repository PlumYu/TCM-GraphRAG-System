# 本草·循证 - 前端

Vue 3 + Vite (Rolldown) + Pinia + Element Plus + Tailwind CSS 4

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | >= 3.5 | 前端框架（Composition API） |
| Vue Router | >= 4.6 | 路由管理（含 JWT 路由守卫） |
| Pinia | >= 3.0.4 | 状态管理 |
| Axios | >= 1.13 | HTTP 请求（含拦截器） |
| Element Plus | >= 2.13.6 | UI 组件库 |
| Tailwind CSS | >= 4.2.2 | 原子化 CSS（零配置模式） |
| ECharts | >= 6.0 | 知识图谱力导向图可视化 |
| markdown-it | >= 14.1 | Markdown 渲染 |
| highlight.js | >= 11.11 | 代码高亮 |
| Vitest | >= 4.1 | 单元测试框架 |
| Vue Test Utils | >= 2.4 | Vue 组件测试工具 |

## 目录结构

```
src/
├── main.js                     # 应用入口
├── App.vue                     # 根组件
├── style.css                   # 全局样式 + CSS 变量 + Tailwind 导入
├── api/                        # API 封装层
│   ├── chat.js                 # 对话 API（stream/history/sessions）
│   ├── user.js                 # 用户/认证 API（login/register/profile/constitution）
│   ├── memory.js               # 记忆 API（CRUD）
│   └── graph.js                # 知识图谱 API（visualize）
├── composables/                # 组合式函数
│   └── useSSEStream.ts         # SSE 事件流核心（fetch + AbortController + UTF-8 流解码）
├── stores/                     # Pinia 状态管理
│   ├── authStore.ts            # 认证状态 + 体质 + 偏好 + localStorage 持久化
│   └── chatStore.ts            # 会话列表 + 消息 + 工具调用 + 冲突警告 + SSE 状态
├── components/                 # 通用组件
│   ├── MarkdownRenderer.vue    # Markdown 渲染（markdown-it + highlight.js + github-markdown-css）
│   ├── ConflictWarningCard.vue # 配伍禁忌警告卡片（CRITICAL/WARNING/INFO 三级）
│   ├── Button.vue              # 按钮组件（loading 状态）
│   └── Input.vue               # 输入框组件（标签 + 前缀图标）
├── views/                      # 页面视图
│   ├── Chat.vue                # AI 对话（SSE 流式 + 工具推理面板 + 冲突警告）
│   ├── Home.vue                # 首页仪表盘（时间问候 + 功能入口）
│   ├── Login.vue               # 登录页
│   ├── Register.vue            # 注册页（含性别选择）
│   ├── ConstitutionTest.vue    # 体质测评（极速9题 / 专业60题）
│   ├── Profile.vue             # 体质档案（体质特征 + 饮食建议）
│   ├── Memories.vue            # 记忆管理（分类展示 + 删除）
│   └── Graph.vue               # 知识图谱（ECharts 力导向图 + 搜索）
├── layout/                     # 布局组件
│   └── MainLayout.vue          # 侧边栏导航 + 内容区 + 用户信息
├── router/                     # 路由配置
│   └── index.js                # 路由定义 + JWT 路由守卫
└── utils/                      # 工具函数
    ├── request.js              # Axios 实例（baseURL=/api, 30s 超时, JWT 拦截器, 401 自动跳转）
    ├── message.js              # 自定义 Toast 通知（success/error/warning）
    └── tcmQuestions.js         # 体质测评题库（SimpleQuestions + ProQuestions）
```

## 开发命令

```bash
npm install          # 安装依赖
npm run dev          # 开发服务器（http://localhost:5173）
npm run build        # 生产构建
npm run test         # 运行测试
npm run test:watch   # 监听模式测试
npm run test:coverage # 覆盖率测试
```

## 页面路由

| 路由 | 页面 | 认证 | 功能 |
|------|------|------|------|
| `/login` | Login.vue | 否 | 用户登录 |
| `/register` | Register.vue | 否 | 用户注册 |
| `/home` | Home.vue | 是 | 首页仪表盘 |
| `/chat` | Chat.vue | 是 | AI 对话（SSE 流式） |
| `/constitution` | ConstitutionTest.vue | 是 | 体质测评 |
| `/profile` | Profile.vue | 是 | 体质档案 |
| `/memories` | Memories.vue | 是 | 记忆管理 |
| `/graph` | Graph.vue | 是 | 知识图谱可视化 |

## SSE 事件处理

`useSSEStream.ts` 处理后端推送的 7 种事件：

| 事件 | 处理方式 |
|------|----------|
| `agent_start` | 确认流开始 |
| `tool_call` | 创建 pending 状态的工具调用记录 |
| `tool_result` | 更新对应工具调用为 done，存储结果 |
| `content` | 逐字追加到消息内容 |
| `conflict_warning` | 推入冲突警告数组，渲染警告卡片 |
| `done` | 设置 isStreaming=false |
| `error` | 设置错误信息，停止流 |

## 构建配置

- 构建工具: Rolldown-Vite (`npm:rolldown-vite@7.2.5`)
- CSS: Tailwind CSS 4 零配置模式（`@tailwindcss/vite` 插件）
- 开发代理: `/api/*` -> `http://127.0.0.1:8000`（vite.config.js）
- 测试环境: happy-dom（轻量级 DOM 模拟）
