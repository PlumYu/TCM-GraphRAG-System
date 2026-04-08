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

    <!-- 今日养生科普区块 -->
    <div class="tips-section" v-if="tipsData && tipsData.tips && tipsData.tips.length">
      <div class="tips-header">
        <h2 class="tips-title">🍃 今日养生</h2>
        <div class="tips-meta">
          <span class="season-tag">{{ tipsData.season }}</span>
          <span v-for="c in tipsData.constitutions" :key="c" class="constitution-tag">{{ c }}</span>
        </div>
      </div>
      <div class="tips-carousel">
        <div
          v-for="(tip, idx) in tipsData.tips"
          :key="idx"
          class="tip-card"
          :class="{ active: currentTip === idx }"
          @click="currentTip = idx"
        >
          <div class="tip-tag" v-if="tip.tag">{{ tip.tag }}</div>
          <h4 class="tip-title">{{ tip.title }}</h4>
          <p class="tip-content">{{ tip.content }}</p>
          <span class="tip-constitution" v-if="tip.constitution">{{ tip.constitution }}</span>
        </div>
      </div>
      <div class="tips-dots" v-if="tipsData.tips.length > 1">
        <span
          v-for="(_, idx) in tipsData.tips"
          :key="idx"
          class="dot"
          :class="{ active: currentTip === idx }"
          @click="currentTip = idx"
        ></span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { tipsApi } from '../api/tips'

const username = ref(localStorage.getItem('username') || 'PlumYu')

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour >= 5 && hour < 12) return '🌅 早安'
  if (hour >= 12 && hour < 14) return '🍱 午安'
  if (hour >= 14 && hour < 18) return '☕ 下午好'
  if (hour >= 18 && hour < 22) return '🌙 晚上好'
  return '🌃 夜深了'
})

const tipsData = ref(null)
const currentTip = ref(0)
let tipTimer = null

onMounted(async () => {
  try {
    const res = await tipsApi.getPersonalized()
    tipsData.value = res.data
    // Auto-rotate tips every 5 seconds
    if (res.data && res.data.tips && res.data.tips.length > 1) {
      tipTimer = setInterval(() => {
        currentTip.value = (currentTip.value + 1) % res.data.tips.length
      }, 5000)
    }
  } catch (e) {
    console.error('Failed to load tips:', e)
  }
})

onUnmounted(() => {
  if (tipTimer) clearInterval(tipTimer)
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
  color: var(--text-main); 
  font-size: 2.5rem;
  font-weight: 700;
  letter-spacing: -0.5px;
}

.welcome-section p { 
  color: var(--text-light); 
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
  border: 1px solid var(--border-color); 
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative; 
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
}

/* ✅ 悬浮增强：卡片上浮 + 蓝框高亮 + 深度阴影 */
.card.interactive:hover {
  transform: translateY(-6px);
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
  border-color: var(--primary-color);
  cursor: pointer;
}

/* 🎨 图标增加底座，更加立体 */
.icon-wrapper {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  background: var(--primary-light); /* 极浅的蓝色底座 */
  border-radius: 16px;
  margin-bottom: 24px;
}
.icon-wrapper.disabled-icon {
  background: var(--border-light); /* 置灰卡片的图标底座 */
}
.icon { font-size: 32px; }

h3 { 
  margin: 0 0 12px 0; 
  font-size: 22px; 
  color: var(--text-main); 
  display: flex; 
  align-items: center; 
  gap: 12px;
  font-weight: 600;
}

/* “开发中”标签样式：适应浅色主题 */
.badge { 
  font-size: 12px; 
  background: var(--border-light); 
  color: var(--text-light); 
  padding: 4px 10px; 
  border-radius: 6px; 
  font-weight: 500;
  border: 1px solid var(--border-color);
}

.card p { 
  color: var(--text-secondary); 
  line-height: 1.6;
  font-size: 15px;
  margin: 0;
}

/* 跳转链接 */
.link { 
  display: inline-block; 
  margin-top: 24px; 
  color: var(--primary-color); 
  font-weight: 600; 
  font-size: 15px; 
  transition: color 0.2s;
}

.card.interactive:hover .link {
  color: var(--primary-hover);
  /* 去掉下划线，直接靠颜色加深提供反馈 */
}

/* ==========================================
   🍃 今日养生科普区块
========================================== */
.tips-section {
  margin-top: 48px;
}

.tips-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.tips-title {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

.tips-meta {
  display: flex;
  gap: 8px;
  align-items: center;
}

.season-tag {
  font-size: 13px;
  padding: 4px 12px;
  background: #ecfdf5;
  color: #059669;
  border-radius: 6px;
  font-weight: 600;
}

.constitution-tag {
  font-size: 13px;
  padding: 4px 12px;
  background: var(--primary-light);
  color: var(--primary-color);
  border-radius: 6px;
  font-weight: 500;
}

.tips-carousel {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
}

.tip-card {
  background: #ffffff;
  border: 1px solid var(--border-color);
  border-radius: 16px;
  padding: 24px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
}

.tip-card:hover,
.tip-card.active {
  border-color: #86efac;
  box-shadow: 0 8px 20px rgba(5, 150, 105, 0.08);
  transform: translateY(-2px);
}

.tip-tag {
  display: inline-block;
  font-size: 12px;
  padding: 3px 10px;
  background: #f0fdf4;
  color: #16a34a;
  border-radius: 4px;
  font-weight: 600;
  margin-bottom: 10px;
}

.tip-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 8px 0;
}

.tip-content {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.7;
  margin: 0;
}

.tip-constitution {
  display: inline-block;
  margin-top: 12px;
  font-size: 12px;
  padding: 2px 8px;
  background: #fef3c7;
  color: #b45309;
  border-radius: 4px;
  font-weight: 500;
}

.tips-dots {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-top: 16px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--border-color);
  cursor: pointer;
  transition: all 0.2s;
}

.dot.active {
  background: #059669;
  width: 24px;
  border-radius: 4px;
}
</style>