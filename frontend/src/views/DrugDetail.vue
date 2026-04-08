<template>
  <div class="drug-detail" v-if="drug">
    <!-- 顶部返回 -->
    <div class="detail-header">
      <button class="back-btn" @click="$router.back()">← 返回</button>
      <h2 class="detail-title">{{ drug.name }}</h2>
    </div>

    <!-- 警告标签 -->
    <div class="warning-tags" v-if="hasWarnings">
      <span v-if="drug.pregnancy_warning" class="tag tag-danger">孕妇慎用/禁用</span>
      <span v-if="drug.children_warning" class="tag tag-warning">儿童慎用</span>
      <span v-if="drug.elderly_warning" class="tag tag-info">老年人慎用</span>
      <span v-if="drug.lactation_warning" class="tag tag-warning">哺乳期慎用/禁用</span>
    </div>

    <!-- 说明书 -->
    <div class="info-card">
      <div class="info-section" v-if="drug.functions">
        <h4 class="info-label">功能主治</h4>
        <p class="info-value">{{ drug.functions }}</p>
      </div>
      <div class="info-section" v-if="drug.ingredients">
        <h4 class="info-label">主要成分</h4>
        <p class="info-value">{{ drug.ingredients }}</p>
      </div>
      <div class="info-section" v-if="drug.specification">
        <h4 class="info-label">规格</h4>
        <p class="info-value">{{ drug.specification }}</p>
      </div>
      <div class="info-section" v-if="drug.character">
        <h4 class="info-label">性状</h4>
        <p class="info-value">{{ drug.character }}</p>
      </div>
      <div class="info-section" v-if="drug.adverse_reactions">
        <h4 class="info-label">不良反应</h4>
        <p class="info-value">{{ drug.adverse_reactions }}</p>
      </div>
      <div class="info-section" v-if="drug.precautions">
        <h4 class="info-label">注意事项</h4>
        <p class="info-value">{{ drug.precautions }}</p>
      </div>
    </div>

    <!-- 底部来源 + 操作 -->
    <div class="source-note">
      数据来源：中国医药信息查询平台
    </div>
    <div class="action-bar">
      <button class="action-btn primary" @click="goToGraph">查看知识图谱</button>
      <button class="action-btn secondary" @click="goToChat">AI 问诊</button>
      <button class="action-btn tertiary" @click="goToCompare">加入对比</button>
    </div>
  </div>

  <div v-else-if="loading" class="loading-state">加载中...</div>
  <div v-else class="empty-state">药品不存在</div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { drugsApi } from "../api/drugs";

const route = useRoute();
const router = useRouter();
const drug = ref(null);
const loading = ref(true);

const hasWarnings = computed(() => {
  if (!drug.value) return false;
  return (
    drug.value.pregnancy_warning ||
    drug.value.children_warning ||
    drug.value.elderly_warning ||
    drug.value.lactation_warning
  );
});

function goToGraph() {
  router.push({ path: "/graph", query: { keyword: drug.value.name } });
}

function goToChat() {
  router.push({
    path: "/chat",
    query: { question: `请介绍一下${drug.value.name}的功效和用法` },
  });
}

function goToCompare() {
  router.push({
    path: "/compare",
    query: { drugId: drug.value.id, drugName: drug.value.name },
  });
}

onMounted(async () => {
  try {
    const res = await drugsApi.getDetail(route.params.id);
    drug.value = res;
  } catch (e) {
    console.error("Failed to load drug detail:", e);
  } finally {
    loading.value = false;
  }
});
</script>

<style scoped>
.drug-detail {
  padding: 24px 32px;
  max-width: 800px;
  margin: 0 auto;
}

.detail-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.back-btn {
  padding: 6px 12px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: white;
  cursor: pointer;
  font-size: 14px;
  color: var(--text-secondary);
  transition: all 0.2s;
}

.back-btn:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.detail-title {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-main);
}

.warning-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 20px;
}

.tag {
  font-size: 13px;
  padding: 4px 12px;
  border-radius: 6px;
  font-weight: 500;
}

.tag-danger { background: #fef2f2; color: #dc2626; }
.tag-warning { background: #fffbeb; color: #d97706; }
.tag-info { background: #f0f9ff; color: var(--info-color); }

.info-card {
  background: white;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 24px;
}

.info-section {
  margin-bottom: 20px;
}

.info-section:last-child {
  margin-bottom: 0;
}

.info-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--primary-color);
  margin-bottom: 6px;
}

.info-value {
  font-size: 14px;
  color: var(--text-main);
  line-height: 1.7;
}

.source-note {
  margin-top: 16px;
  padding: 10px 16px;
  background: #f0f9ff;
  border-left: 3px solid var(--primary-color);
  border-radius: 0 8px 8px 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.action-bar {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

.action-btn {
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
}

.action-btn.primary {
  background: var(--primary-color);
  color: white;
}

.action-btn.primary:hover {
  background: var(--primary-hover);
}

.action-btn.secondary {
  background: white;
  color: var(--primary-color);
  border: 1px solid var(--primary-color);
}

.action-btn.secondary:hover {
  background: var(--primary-light);
}

.action-btn.tertiary {
  background: white;
  color: #f59e0b;
  border: 1px solid #f59e0b;
}

.action-btn.tertiary:hover {
  background: #fffbeb;
}

.loading-state,
.empty-state {
  text-align: center;
  padding: 60px 0;
  color: var(--text-light);
  font-size: 15px;
}
</style>
