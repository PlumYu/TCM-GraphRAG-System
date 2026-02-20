<template>
  <div class="home-page">
    <div class="welcome-section">
      <h1>{{ greeting }}，{{ username }}</h1>
      <p>准备好探索中医药的知识海洋了吗？</p>
    </div>

    <div class="cards-grid">
      <div class="card interactive" @click="$router.push('/chat')">
        <div class="icon">🤖</div>
        <h3>AI 问答助手</h3>
        <p>基于 RAG 技术，精准回答中医药相关问题。</p>
        <span class="link">立即开始 &rarr;</span>
      </div>

      <div class="card interactive" @click="$router.push('/graph')">
        <div class="icon">🕸️</div>
        <h3>知识图谱</h3>
        <p>可视化展示中药、成分、功效的关联。</p>
        <span class="link">立即探索 &rarr;</span>
      </div>

      <div class="card">
        <div class="icon">📚</div>
        <h3>数据管理 <span class="badge">开发中</span></h3>
        <p>录入和维护中药数据库（敬请期待）。</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

/**
 * 用户名逻辑
 */
const username = ref(localStorage.getItem('username') || 'PlumYu')

/**
 * 动态时间判断：根据系统当前小时切换问候语
 */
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
.home-page { 
  padding: 60px 40px; 
  max-width: 1200px; 
  margin: 0 auto; 
}

.welcome-section { margin-bottom: 50px; }

h1 { 
  margin: 0 0 12px 0; 
  color: #ffffff; 
  font-size: 2.5rem;
  font-weight: 600;
}

p { 
  color: #94a3b8; 
  font-size: 1.1rem;
}

.cards-grid { 
  display: grid; 
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); 
  gap: 30px; 
}

/* ✅ 核心修改：增加卡片对比度和阴影，防止与背景混淆 */
.card {
  background: rgba(255, 255, 255, 0.05); /* 稍微加深一点透明度 */
  padding: 32px; 
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.1); /* 显眼的边框 */
  transition: all 0.4s cubic-bezier(0.165, 0.84, 0.44, 1);
  position: relative; 
  overflow: hidden;
  backdrop-filter: blur(12px); /* 磨砂玻璃感 */
}

/* ✅ 悬浮增强：增加蓝色外发光阴影 */
.card.interactive:hover {
  transform: translateY(-8px);
  /* 解决看不清卡片边界的核心：深色背景下的发光阴影 */
  box-shadow: 
    0 20px 40px rgba(0, 0, 0, 0.4), 
    0 0 20px rgba(59, 130, 246, 0.3); 
  border-color: rgba(59, 130, 246, 0.5);
  background: rgba(255, 255, 255, 0.08);
  cursor: pointer;
}

.icon { font-size: 40px; margin-bottom: 24px; }

h3 { 
  margin: 0 0 12px 0; 
  font-size: 20px; 
  color: #ffffff; 
  display: flex; 
  align-items: center; 
  gap: 10px;
}

/* “开发中”标签样式 */
.badge { 
  font-size: 11px; 
  background: rgba(255, 255, 255, 0.1); 
  color: #94a3b8; 
  padding: 2px 8px; 
  border-radius: 4px; 
  font-weight: normal;
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.card p { 
  color: #94a3b8; 
  line-height: 1.6;
  font-size: 14px;
}

.link { 
  display: inline-block; 
  margin-top: 24px; 
  color: #3b82f6; 
  font-weight: 600; 
  font-size: 15px; 
}

.card.interactive:hover .link {
  color: #60a5fa;
  text-decoration: underline;
}
</style>