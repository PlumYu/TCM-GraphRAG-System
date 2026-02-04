<template>
  <div class="home-page">
    <div class="welcome-section">
      <h1>👋 早安，{{ username }}</h1>
      <p>准备好探索中医药的知识海洋了吗？</p>
    </div>

    <div class="cards-grid">
      <div class="card interactive" @click="$router.push('/chat')">
        <div class="icon">🤖</div>
        <h3>AI 问答助手</h3>
        <p>基于 RAG 技术，精准回答中医药相关问题。</p>
        <span class="link">立即开始 &rarr;</span>
      </div>

      <div class="card">
        <div class="icon">🕸️</div>
        <h3>知识图谱 <span class="badge">开发中</span></h3>
        <p>可视化展示中药、成分、功效的关联。</p>
      </div>

      <div class="card">
        <div class="icon">📚</div>
        <h3>数据管理 <span class="badge">开发中</span></h3>
        <p>录入和维护中药数据库。</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
const username = ref(localStorage.getItem('username') || '用户')
</script>

<style scoped>
.home-page { padding: 40px; max-width: 1200px; margin: 0 auto; }
.welcome-section { margin-bottom: 40px; }
h1 { margin: 0 0 10px 0; color: var(--text-main); }
p { color: var(--text-light); }

.cards-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 24px; }

.card {
  background: white; padding: 24px; border-radius: 12px;
  border: 1px solid var(--border-color);
  transition: all 0.3s ease; position: relative; overflow: hidden;
}
.card.interactive:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow);
  border-color: var(--primary-color);
  cursor: pointer;
}

.icon { font-size: 32px; margin-bottom: 16px; }
h3 { margin: 0 0 8px 0; font-size: 18px; color: var(--text-main); display: flex; align-items: center; gap: 8px;}
.badge { font-size: 12px; background: #eee; color: #666; padding: 2px 6px; border-radius: 4px; font-weight: normal;}
.link { display: inline-block; margin-top: 16px; color: var(--primary-color); font-weight: 600; font-size: 14px; }
</style>