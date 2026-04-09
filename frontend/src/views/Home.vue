<template>
  <div class="home-page">
    <!-- Welcome -->
    <div class="welcome">
      <div class="welcome-text">
        <h1>{{ greeting }}，{{ username }}</h1>
        <p>基于知识图谱的中医药智能诊疗系统</p>
      </div>
    </div>

    <!-- Quick Stats -->
    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-icon" style="background: var(--brand-bg); color: var(--brand)">
          <MessageCircle :size="20" />
        </div>
        <div class="stat-body">
          <span class="stat-label">AI 问诊</span>
          <span class="stat-desc">基于 RAG 精准问答</span>
        </div>
        <button class="stat-action" @click="$router.push('/chat')">
          <ArrowRight :size="16" />
        </button>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: var(--accent-bg); color: var(--accent)">
          <Network :size="20" />
        </div>
        <div class="stat-body">
          <span class="stat-label">知识图谱</span>
          <span class="stat-desc">可视化药物关联</span>
        </div>
        <button class="stat-action" @click="$router.push('/graph')">
          <ArrowRight :size="16" />
        </button>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: #fef3c7; color: #d97706">
          <ClipboardCheck :size="20" />
        </div>
        <div class="stat-body">
          <span class="stat-label">体质测评</span>
          <span class="stat-desc">中医体质辨识</span>
        </div>
        <button class="stat-action" @click="$router.push('/constitution')">
          <ArrowRight :size="16" />
        </button>
      </div>
    </div>

    <!-- Feature Cards -->
    <div class="section-header">
      <h2>核心能力</h2>
    </div>
    <div class="cards-grid">
      <div class="feature-card" @click="$router.push('/chat')">
        <div class="feature-header">
          <div class="feature-icon brand">
            <Sparkles :size="24" />
          </div>
          <span class="feature-badge">核心</span>
        </div>
        <h3>GraphRAG 智能问答</h3>
        <p>四库协同检索（MySQL + Neo4j + Qdrant + Redis），RRF 融合排序 + 交叉编码器重排序，消除 LLM 幻觉，确保每一条回答有据可查。</p>
        <span class="feature-link">开始对话 <ArrowRight :size="14" /></span>
      </div>

      <div class="feature-card" @click="$router.push('/graph')">
        <div class="feature-header">
          <div class="feature-icon accent">
            <Network :size="24" />
          </div>
        </div>
        <h3>中药知识图谱</h3>
        <p>Neo4j 图数据库存储药物、成分、症状三层节点关系，支持可视化探索药物关联，内置十八反/十九畏配伍禁忌检测。</p>
        <span class="feature-link">探索图谱 <ArrowRight :size="14" /></span>
      </div>

      <div class="feature-card" @click="$router.push('/profile')">
        <div class="feature-header">
          <div class="feature-icon warm">
            <Heart :size="24" />
          </div>
        </div>
        <h3>体质辨识 & 记忆</h3>
        <p>九型体质量表（极速 9 题 / 专业 60 题）精准辨识。Mem0 记忆系统记住您的体质、过敏史和偏好，实现个性化问诊。</p>
        <span class="feature-link">查看档案 <ArrowRight :size="14" /></span>
      </div>
    </div>

    <!-- Tech Stack -->
    <div class="tech-strip">
      <span class="tech-label">技术驱动</span>
      <div class="tech-tags">
        <span class="tech-tag">LangGraph ReAct Agent</span>
        <span class="tech-tag">Neo4j 图谱</span>
        <span class="tech-tag">Qdrant 向量库</span>
        <span class="tech-tag">BGE Embedding</span>
        <span class="tech-tag">配伍禁忌检测</span>
        <span class="tech-tag">Mem0 记忆</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import {
  MessageCircle,
  Network,
  ClipboardCheck,
  ArrowRight,
  Sparkles,
  Heart,
} from "lucide-vue-next";

const username = ref(localStorage.getItem("username") || "User");

const greeting = computed(() => {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 12) return "早安";
  if (hour >= 12 && hour < 14) return "午安";
  if (hour >= 14 && hour < 18) return "下午好";
  if (hour >= 18 && hour < 22) return "晚上好";
  return "夜深了";
});
</script>

<style scoped>
.home-page {
  padding: 32px 40px;
  max-width: 1080px;
  margin: 0 auto;
}

/* Welcome */
.welcome {
  margin-bottom: 32px;
}

.welcome h1 {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 6px;
}

.welcome p {
  color: var(--text-muted);
  font-size: 14px;
}

/* Stats Row */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 40px;
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: all var(--transition);
}

.stat-card:hover {
  box-shadow: var(--shadow-md);
  border-color: var(--gray-300);
}

.stat-icon {
  width: 42px;
  height: 42px;
  border-radius: var(--radius);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.stat-desc {
  font-size: 12px;
  color: var(--text-muted);
}

.stat-action {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: var(--bg-card);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
  cursor: pointer;
  transition: all var(--transition);
}

.stat-action:hover {
  background: var(--brand-bg);
  color: var(--brand);
  border-color: var(--brand);
}

/* Section Header */
.section-header {
  margin-bottom: 16px;
}

.section-header h2 {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

/* Feature Cards */
.cards-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 40px;
}

.feature-card {
  background: var(--bg-card);
  padding: 24px;
  border-radius: var(--radius-xl);
  border: 1px solid var(--border);
  cursor: pointer;
  transition: all var(--transition-slow);
}

.feature-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
  border-color: var(--brand);
}

.feature-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.feature-icon {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
}

.feature-icon.brand {
  background: var(--brand-bg);
  color: var(--brand);
}

.feature-icon.accent {
  background: var(--accent-bg);
  color: var(--accent);
}

.feature-icon.warm {
  background: #fef3c7;
  color: #d97706;
}

.feature-badge {
  font-size: 11px;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: 6px;
  background: var(--brand-bg);
  color: var(--brand);
}

.feature-card h3 {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.feature-card p {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin-bottom: 16px;
}

.feature-link {
  font-size: 13px;
  font-weight: 600;
  color: var(--brand);
  display: inline-flex;
  align-items: center;
  gap: 4px;
  transition: gap var(--transition);
}

.feature-card:hover .feature-link {
  gap: 8px;
}

/* Tech Strip */
.tech-strip {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
}

.tech-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  white-space: nowrap;
}

.tech-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tech-tag {
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 6px;
  background: var(--gray-100);
  color: var(--text-secondary);
  font-weight: 500;
}
</style>
