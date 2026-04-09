<template>
  <div class="home-page">
    <div class="welcome-section">
      <h1>{{ greeting }}，{{ username }}</h1>
      <p>准备好探索中医药的知识海洋了吗？</p>
    </div>

    <!-- 第一排：今日养生轮播 -->
    <div class="tips-banner" v-if="tipsData && tipsData.tips && tipsData.tips.length">
      <div class="tips-banner-header">
        <h2 class="section-title">今日养生</h2>
        <div class="tips-meta">
          <span class="season-tag">{{ tipsData.season }}</span>
          <span v-for="c in tipsData.constitutions" :key="c" class="constitution-tag">{{ c }}</span>
        </div>
      </div>
      <div class="carousel-viewport">
        <transition name="fade" mode="out-in">
          <div class="carousel-slide" :key="currentTip">
              <div class="slide-tag" v-if="activeTip.tag">{{ activeTip.tag }}</div>
              <h4 class="slide-title">{{ activeTip.title }}</h4>
              <p class="slide-content">{{ activeTip.content }}</p>
              <span class="slide-constitution" v-if="activeTip.constitution">{{ activeTip.constitution }}</span>
            </div>
          </transition>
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

    <!-- 第二排：功能入口 -->
    <div class="features-section">
      <div class="section-header">
        <h2 class="section-title">功能入口</h2>
      </div>
      <div class="features-row">
      <div class="feature-card" @click="$router.push('/chat')">
        <span class="feature-icon">🤖</span>
        <div class="feature-body">
          <h3>AI 问答助手</h3>
          <p>基于 RAG 技术，精准回答中医药问题</p>
        </div>
        <span class="feature-arrow">&rarr;</span>
      </div>

      <div class="feature-card" @click="$router.push('/graph')">
        <span class="feature-icon">🕸️</span>
        <div class="feature-body">
          <h3>知识图谱</h3>
          <p>可视化中药、成分、功效的关联</p>
        </div>
        <span class="feature-arrow">&rarr;</span>
      </div>

      <div class="feature-card" @click="$router.push('/drugs')">
        <span class="feature-icon">💊</span>
        <div class="feature-body">
          <h3>中成药库</h3>
          <p>4000+ 中成药说明书检索</p>
        </div>
        <span class="feature-arrow">&rarr;</span>
      </div>
      </div>
    </div>

    <!-- 第三排：文章推荐 -->
    <div class="articles-section">
      <div class="section-header">
        <h2 class="section-title">健康资讯推荐</h2>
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
            <div class="article-title-row">
              <h4 class="article-title">{{ item.title }}</h4>
              <span v-if="item.is_recommended" class="recommend-badge">为你推荐</span>
            </div>
            <p class="article-summary" v-if="item.summary">{{ item.summary }}</p>
            <div class="article-tags" v-if="item.tags && item.tags.length">
              <span
                v-for="tag in item.tags"
                :key="tag"
                class="article-tag"
                :class="{ matched: item.matched_tags && item.matched_tags.includes(tag) }"
              >{{ tag }}</span>
            </div>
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
    const res = await articlesApi.getRecommended({ page: articlePage.value, page_size: 8 })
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

const activeTip = computed(() => {
  if (!tipsData.value || !tipsData.value.tips) return {}
  return tipsData.value.tips[currentTip.value] || {}
})

const nextTip = () => {
  if (!tipsData.value) return
  currentTip.value = (currentTip.value + 1) % tipsData.value.tips.length
}

const prevTip = () => {
  if (!tipsData.value) return
  currentTip.value = (currentTip.value - 1 + tipsData.value.tips.length) % tipsData.value.tips.length
}

onMounted(async () => {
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
  max-width: 1200px;
  margin: 0 auto;
}

.welcome-section {
  margin-bottom: 32px;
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

.section-header {
  margin-bottom: 16px;
}

.section-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

/* ── 今日养生轮播 ── */
.tips-banner {
  margin-bottom: 28px;
}

.tips-banner-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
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

.carousel-viewport {
  overflow: hidden;
}

.carousel-slide {
  background: linear-gradient(135deg, #f0fdf4, #ecfdf5);
  border: 1px solid #bbf7d0;
  border-radius: 14px;
  padding: 24px 28px;
  min-height: 110px;
}

.slide-tag {
  display: inline-block;
  font-size: 11px;
  padding: 2px 8px;
  background: #dcfce7;
  color: #16a34a;
  border-radius: 4px;
  font-weight: 600;
  margin-bottom: 10px;
}

.slide-title {
  font-size: 17px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 8px 0;
}

.slide-content {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.7;
  margin: 0;
}

.slide-constitution {
  display: inline-block;
  margin-top: 12px;
  font-size: 11px;
  padding: 2px 6px;
  background: #fef3c7;
  color: #b45309;
  border-radius: 4px;
  font-weight: 500;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.35s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.tips-dots {
  display: flex;
  justify-content: center;
  gap: 6px;
  margin-top: 14px;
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

/* ── 功能入口横排 ── */
.features-section {
  margin-bottom: 36px;
}

.features-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.feature-card {
  display: flex;
  align-items: center;
  gap: 14px;
  background: #ffffff;
  padding: 18px 20px;
  border-radius: 14px;
  border: 1px solid var(--border-color);
  cursor: pointer;
  transition: all 0.2s;
}

.feature-card:hover {
  border-color: var(--primary-color);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}

.feature-icon {
  font-size: 26px;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--primary-light);
  border-radius: 12px;
  flex-shrink: 0;
}

.feature-body {
  flex: 1;
  min-width: 0;
}

.feature-body h3 {
  margin: 0 0 3px 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-main);
}

.feature-body p {
  margin: 0;
  font-size: 12px;
  color: var(--text-light);
  line-height: 1.4;
}

.feature-arrow {
  font-size: 16px;
  color: var(--text-light);
  flex-shrink: 0;
  transition: color 0.2s;
}

.feature-card:hover .feature-arrow {
  color: var(--primary-color);
}

/* ── 文章推荐 ── */
.articles-section {
  /* full width */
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

.article-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.article-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-main);
  margin: 0;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.recommend-badge {
  flex-shrink: 0;
  font-size: 11px;
  padding: 2px 8px;
  background: linear-gradient(135deg, #059669, #10b981);
  color: #fff;
  border-radius: 4px;
  font-weight: 600;
  white-space: nowrap;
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

.article-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}

.article-tag {
  font-size: 11px;
  padding: 2px 8px;
  background: #f5f5f0;
  color: var(--text-light);
  border-radius: 4px;
  font-weight: 500;
}

.article-tag.matched {
  background: var(--primary-light);
  color: var(--primary-color);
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
</style>
