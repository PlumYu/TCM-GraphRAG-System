<template>
  <div class="home-page">
    <div class="welcome-section">
      <h1>{{ greeting }}，{{ username }}</h1>
      <p>准备好探索中医药的知识海洋了吗？</p>
    </div>

    <div class="home-layout">
      <!-- 左侧：文章列表 -->
      <div class="articles-column">
        <div class="section-header">
          <h2 class="section-title">健康资讯</h2>
        </div>

        <div v-if="articlesLoading" class="articles-loading">加载中...</div>

        <div v-else-if="articleList.length === 0" class="articles-empty">
          暂无文章，敬请期待
        </div>

        <div v-else class="article-list">
          <div
            v-for="item in articleList"
            :key="item.id"
            class="article-item"
            @click="$router.push(`/articles/${item.id}`)"
          >
            <div class="article-info">
              <h4 class="article-title">{{ item.title }}</h4>
              <p class="article-summary" v-if="item.summary">{{ item.summary }}</p>
              <div class="article-meta">
                <span class="meta-author">{{ item.author_name }}</span>
                <span class="meta-dot">·</span>
                <span class="meta-date">{{ formatDate(item.published_at) }}</span>
                <span class="meta-dot">·</span>
                <span class="meta-views">{{ item.view_count }} 阅读</span>
              </div>
            </div>
            <img v-if="item.cover_image" :src="item.cover_image" class="article-cover" />
          </div>
        </div>

        <div class="load-more" v-if="hasMore" @click="loadMore">查看更多</div>
      </div>

      <!-- 右侧：功能卡片 + 养生 -->
      <div class="sidebar-column">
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
            <h2 class="tips-title">今日养生</h2>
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
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { tipsApi } from '../api/tips'
import { articlesApi } from '../api/articles'

const username = ref(localStorage.getItem('username') || 'PlumYu')

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour >= 5 && hour < 12) return '早安'
  if (hour >= 12 && hour < 14) return '午安'
  if (hour >= 14 && hour < 18) return '下午好'
  if (hour >= 18 && hour < 22) return '晚上好'
  return '夜深了'
})

// ── 文章列表 ──
const articleList = ref([])
const articlesLoading = ref(true)
const articlePage = ref(1)
const articleTotal = ref(0)
const hasMore = computed(() => articleList.value.length < articleTotal.value)

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const loadArticles = async () => {
  try {
    const res = await articlesApi.getList({ page: articlePage.value, page_size: 8 })
    if (articlePage.value === 1) {
      articleList.value = res.data.items
    } else {
      articleList.value.push(...res.data.items)
    }
    articleTotal.value = res.data.total
  } catch (e) {
    console.error('Failed to load articles:', e)
  } finally {
    articlesLoading.value = false
  }
}

const loadMore = () => {
  articlePage.value++
  loadArticles()
}

// ── 养生 Tips ──
const tipsData = ref(null)
const currentTip = ref(0)
let tipTimer = null

onMounted(async () => {
  // 并行加载文章和养生数据
  loadArticles()

  try {
    const res = await tipsApi.getPersonalized()
    tipsData.value = res.data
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
.home-page {
  padding: 40px 40px;
  max-width: 1300px;
  margin: 0 auto;
}

.welcome-section {
  margin-bottom: 36px;
}

h1 {
  margin: 0 0 8px 0;
  color: var(--text-main);
  font-size: 2rem;
  font-weight: 700;
  letter-spacing: -0.5px;
}

.welcome-section p {
  color: var(--text-light);
  font-size: 1.05rem;
  margin: 0;
}

/* ── 两栏布局 ── */
.home-layout {
  display: grid;
  grid-template-columns: 1fr 380px;
  gap: 32px;
  align-items: start;
}

/* ── 左侧文章列表 ── */
.articles-column {
  min-width: 0;
}

.section-header {
  margin-bottom: 20px;
}

.section-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

.article-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  background: var(--border-light);
  border: 1px solid var(--border-color);
  border-radius: 16px;
  overflow: hidden;
}

.article-item {
  display: flex;
  gap: 20px;
  padding: 20px 24px;
  background: #fff;
  cursor: pointer;
  transition: background 0.2s;
}

.article-item:hover {
  background: #fafaf5;
}

.article-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.article-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-main);
  margin: 0 0 6px 0;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.article-summary {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin: 0 0 10px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.article-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-light);
}

.meta-dot {
  color: var(--border-color);
}

.article-cover {
  width: 120px;
  height: 80px;
  border-radius: 8px;
  object-fit: cover;
  flex-shrink: 0;
}

.load-more {
  text-align: center;
  padding: 16px;
  color: var(--primary-color);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: color 0.2s;
}

.load-more:hover {
  color: var(--primary-hover);
}

.articles-loading,
.articles-empty {
  text-align: center;
  padding: 60px 0;
  color: var(--text-light);
  font-size: 14px;
  background: #fff;
  border: 1px solid var(--border-color);
  border-radius: 16px;
}

/* ── 右侧边栏 ── */
.sidebar-column {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.cards-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card {
  background: #ffffff;
  padding: 24px;
  border-radius: 16px;
  border: 1px solid var(--border-color);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.03);
}

.card.interactive:hover {
  transform: translateY(-3px);
  box-shadow: 0 12px 20px -5px rgba(0, 0, 0, 0.08);
  border-color: var(--primary-color);
  cursor: pointer;
}

.icon-wrapper {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  background: var(--primary-light);
  border-radius: 12px;
  margin-bottom: 16px;
}

.icon { font-size: 24px; }

h3 {
  margin: 0 0 8px 0;
  font-size: 17px;
  color: var(--text-main);
  font-weight: 600;
}

.card p {
  color: var(--text-secondary);
  line-height: 1.5;
  font-size: 13px;
  margin: 0;
}

.link {
  display: inline-block;
  margin-top: 12px;
  color: var(--primary-color);
  font-weight: 600;
  font-size: 13px;
}

/* ── 今日养生 ── */
.tips-section {
  margin-top: 0;
}

.tips-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.tips-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

.tips-meta {
  display: flex;
  gap: 6px;
  align-items: center;
}

.season-tag {
  font-size: 12px;
  padding: 3px 10px;
  background: #ecfdf5;
  color: #059669;
  border-radius: 6px;
  font-weight: 600;
}

.constitution-tag {
  font-size: 12px;
  padding: 3px 10px;
  background: var(--primary-light);
  color: var(--primary-color);
  border-radius: 6px;
  font-weight: 500;
}

.tips-carousel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.tip-card {
  background: #ffffff;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.tip-card:hover,
.tip-card.active {
  border-color: #86efac;
  box-shadow: 0 4px 12px rgba(5, 150, 105, 0.08);
}

.tip-tag {
  display: inline-block;
  font-size: 11px;
  padding: 2px 8px;
  background: #f0fdf4;
  color: #16a34a;
  border-radius: 4px;
  font-weight: 600;
  margin-bottom: 8px;
}

.tip-card .tip-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 6px 0;
}

.tip-content {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin: 0;
}

.tip-constitution {
  display: inline-block;
  margin-top: 8px;
  font-size: 11px;
  padding: 2px 6px;
  background: #fef3c7;
  color: #b45309;
  border-radius: 4px;
  font-weight: 500;
}

.tips-dots {
  display: flex;
  justify-content: center;
  gap: 6px;
  margin-top: 12px;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--border-color);
  cursor: pointer;
  transition: all 0.2s;
}

.dot.active {
  background: #059669;
  width: 20px;
  border-radius: 3px;
}
</style>
