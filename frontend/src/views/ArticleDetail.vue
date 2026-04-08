<template>
  <div class="article-detail-page">
    <div class="article-header">
      <button class="back-btn" @click="$router.back()">← 返回</button>
    </div>

    <div v-if="loading" class="loading-state">加载中...</div>

    <article v-else-if="article" class="article-content">
      <div class="article-cover" v-if="article.cover_image">
        <img :src="article.cover_image" :alt="article.title" />
      </div>

      <h1 class="article-title">{{ article.title }}</h1>

      <div class="article-meta">
        <span class="author">{{ article.author_name }}</span>
        <span class="divider">·</span>
        <span class="date">{{ formatDate(article.published_at) }}</span>
        <span class="divider">·</span>
        <span class="views">{{ article.view_count }} 次阅读</span>
      </div>

      <div class="article-body" v-html="article.content"></div>
    </article>

    <div v-else class="empty-state">文章不存在或已被删除</div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { articlesApi } from '../api/articles'

const route = useRoute()
const article = ref(null)
const loading = ref(true)

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

onMounted(async () => {
  try {
    const res = await articlesApi.getDetail(route.params.id)
    article.value = res.data
  } catch (e) {
    console.error('Failed to load article:', e)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.article-detail-page {
  max-width: 820px;
  margin: 0 auto;
  padding: 40px 32px;
}

.article-header {
  margin-bottom: 24px;
}

.back-btn {
  background: none;
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
  padding: 8px 16px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.back-btn:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.article-cover {
  width: 100%;
  border-radius: 16px;
  overflow: hidden;
  margin-bottom: 32px;
}

.article-cover img {
  width: 100%;
  max-height: 400px;
  object-fit: cover;
}

.article-title {
  font-size: 2rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 16px 0;
  line-height: 1.4;
}

.article-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: var(--text-light);
  margin-bottom: 32px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--border-light);
}

.article-body {
  font-size: 16px;
  line-height: 1.8;
  color: var(--text-main);
  word-wrap: break-word;
}

.article-body :deep(img) {
  max-width: 100%;
  border-radius: 8px;
  margin: 16px 0;
}

.article-body :deep(video) {
  max-width: 100%;
  border-radius: 8px;
  margin: 16px 0;
}

.article-body :deep(p) {
  margin: 12px 0;
}

.article-body :deep(h2) {
  font-size: 1.5rem;
  margin: 32px 0 16px;
  color: var(--text-main);
}

.article-body :deep(h3) {
  font-size: 1.25rem;
  margin: 24px 0 12px;
  color: var(--text-main);
}

.article-body :deep(blockquote) {
  border-left: 4px solid var(--primary-color);
  padding: 12px 20px;
  margin: 16px 0;
  background: var(--primary-light);
  border-radius: 0 8px 8px 0;
  color: var(--text-secondary);
}

.loading-state,
.empty-state {
  text-align: center;
  padding: 80px 0;
  color: var(--text-light);
  font-size: 16px;
}
</style>
