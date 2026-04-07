<template>
  <div class="home-page">
    <div class="welcome-section">
      <h1>{{ greeting }}，{{ username }}</h1>
      <p>准备好探索中医药的知识海洋了吗？</p>
    </div>

    <div class="cards-grid">
      <div class="card interactive" @click="$router.push('/chat')">
        <div class="icon-wrapper">
          <span class="icon">🤖</span>
        </div>
        <h3>AI 问答助手</h3>
        <p>基于 RAG 技术，精准回答中医药相关问题。</p>
        <span class="link">立即开始 &rarr;</span>
      </div>

      <div class="card interactive" @click="$router.push('/graph')">
        <div class="icon-wrapper">
          <span class="icon">🕸️</span>
        </div>
        <h3>知识图谱</h3>
        <p>可视化展示中药、成分、功效的关联。</p>
        <span class="link">立即探索 &rarr;</span>
      </div>

      <div class="card interactive" @click="$router.push('/drugs')">
        <div class="icon-wrapper">
          <span class="icon">💊</span>
        </div>
        <h3>中成药库</h3>
        <p>浏览 4000+ 中成药说明书，支持搜索和筛选。</p>
        <span class="link">立即查看 &rarr;</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const username = ref(localStorage.getItem('username') || 'PlumYu')

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour >= 5 && hour < 12) return '🌅 早安'
  if (hour >= 12 && hour < 14) return '🍱 午安'
  if (hour >= 14 && hour < 18) return '☕ 下午好'
  if (hour >= 18 && hour < 22) return '🌙 晚上好'
  return '🌃 夜深了'
})
</script>

<style scoped>
/* ==========================================
   🌿 首页全局排版
========================================== */
.home-page { 
  padding: 60px 50px; 
  max-width: 1200px; 
  margin: 0 auto; 
}

.welcome-section { 
  margin-bottom: 50px; 
}

/* 标题改成深蓝色，副标题改成板岩灰 */
h1 { 
  margin: 0 0 12px 0; 
  color: #1e293b; 
  font-size: 2.5rem;
  font-weight: 700;
  letter-spacing: -0.5px;
}

.welcome-section p { 
  color: #64748b; 
  font-size: 1.15rem;
}

/* ==========================================
   💳 卡片网格布局
========================================== */
.cards-grid { 
  display: grid; 
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); 
  gap: 30px; 
}

/* ✅ 核心修正：纯白实体卡片 + 柔和基础阴影 */
.card {
  background: #ffffff; 
  padding: 35px; 
  border-radius: 24px;
  border: 1px solid #e2e8f0; 
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative; 
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
}

/* ✅ 悬浮增强：卡片上浮 + 蓝框高亮 + 深度阴影 */
.card.interactive:hover {
  transform: translateY(-6px);
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
  border-color: #3b82f6;
  cursor: pointer;
}

/* 🎨 图标增加底座，更加立体 */
.icon-wrapper {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  background: #eff6ff; /* 极浅的蓝色底座 */
  border-radius: 16px;
  margin-bottom: 24px;
}
.icon-wrapper.disabled-icon {
  background: #f1f5f9; /* 置灰卡片的图标底座 */
}
.icon { font-size: 32px; }

h3 { 
  margin: 0 0 12px 0; 
  font-size: 22px; 
  color: #0f172a; 
  display: flex; 
  align-items: center; 
  gap: 12px;
  font-weight: 600;
}

/* “开发中”标签样式：适应浅色主题 */
.badge { 
  font-size: 12px; 
  background: #f1f5f9; 
  color: #64748b; 
  padding: 4px 10px; 
  border-radius: 6px; 
  font-weight: 500;
  border: 1px solid #e2e8f0;
}

.card p { 
  color: #475569; 
  line-height: 1.6;
  font-size: 15px;
  margin: 0;
}

/* 跳转链接 */
.link { 
  display: inline-block; 
  margin-top: 24px; 
  color: #3b82f6; 
  font-weight: 600; 
  font-size: 15px; 
  transition: color 0.2s;
}

.card.interactive:hover .link {
  color: #2563eb;
  /* 去掉下划线，直接靠颜色加深提供反馈 */
}
</style>