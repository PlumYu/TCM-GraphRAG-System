<template>
  <div class="drug-database">
    <!-- 顶部搜索栏 -->
    <div class="search-header">
      <h2 class="page-title">中成药数据库</h2>
      <p class="page-desc">收录 4000+ 中成药，支持名称、成分、功效检索</p>
      <div class="search-bar">
        <input
          v-model="keyword"
          type="text"
          placeholder="搜索药品名称、成分或功效..."
          class="search-input"
          @keyup.enter="handleSearch"
        />
        <button class="search-btn" @click="handleSearch">搜索</button>
      </div>
      <div class="filter-bar">
        <label class="filter-item">
          <input type="checkbox" v-model="pregnancySafe" @change="handleSearch" />
          <span>孕妇可用</span>
        </label>
        <label class="filter-item">
          <input type="checkbox" v-model="childrenSafe" @change="handleSearch" />
          <span>儿童可用</span>
        </label>
      </div>
    </div>

    <!-- 药品卡片网格 -->
    <div v-if="loading" class="loading-state">加载中...</div>
    <div v-else-if="drugs.length === 0" class="empty-state">
      <p>未找到相关药品</p>
    </div>
    <div v-else class="drug-grid">
      <div
        v-for="drug in drugs"
        :key="drug.id"
        class="drug-card"
        @click="$router.push(`/drugs/${drug.id}`)"
      >
        <h3 class="drug-name">{{ drug.name }}</h3>
        <p class="drug-func">{{ truncate(drug.functions, 60) }}</p>
        <div class="drug-tags">
          <span v-if="drug.pregnancy_warning" class="tag tag-danger">孕妇慎用</span>
          <span v-if="drug.children_warning" class="tag tag-warning">儿童慎用</span>
          <span v-if="drug.elderly_warning" class="tag tag-info">老人慎用</span>
          <span v-if="drug.lactation_warning" class="tag tag-warning">哺乳期慎用</span>
        </div>
      </div>
    </div>

    <!-- 分页 -->
    <div v-if="total > pageSize" class="pagination">
      <button :disabled="page <= 1" @click="changePage(page - 1)">上一页</button>
      <span class="page-info">第 {{ page }} / {{ totalPages }} 页（共 {{ total }} 条）</span>
      <button :disabled="page >= totalPages" @click="changePage(page + 1)">下一页</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { drugsApi } from "../api/drugs";

const keyword = ref("");
const pregnancySafe = ref(false);
const childrenSafe = ref(false);
const drugs = ref([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);
const loading = ref(false);

const totalPages = computed(() => Math.ceil(total.value / pageSize.value));

function truncate(text, len) {
  if (!text) return "";
  return text.length > len ? text.slice(0, len) + "..." : text;
}

async function fetchDrugs() {
  loading.value = true;
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
    };
    if (keyword.value) params.keyword = keyword.value;
    if (pregnancySafe.value) params.pregnancy_safe = true;
    if (childrenSafe.value) params.children_safe = true;

    const res = await drugsApi.list(params);
    drugs.value = res.data;
    total.value = res.total;
  } catch (e) {
    console.error("Failed to fetch drugs:", e);
  } finally {
    loading.value = false;
  }
}

function handleSearch() {
  page.value = 1;
  fetchDrugs();
}

function changePage(p) {
  page.value = p;
  fetchDrugs();
}

onMounted(() => {
  fetchDrugs();
});
</script>

<style scoped>
.drug-database {
  padding: 24px 32px;
  max-width: 1200px;
  margin: 0 auto;
}

.search-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-main);
  margin-bottom: 4px;
}

.page-desc {
  color: var(--text-light);
  font-size: 14px;
  margin-bottom: 16px;
}

.search-bar {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.search-input {
  flex: 1;
  padding: 10px 16px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 15px;
  outline: none;
  transition: border-color 0.2s;
}

.search-input:focus {
  border-color: var(--primary-color);
  box-shadow: 0 0 0 3px rgba(139, 69, 19, 0.1);
}

.search-btn {
  padding: 10px 24px;
  background: var(--primary-color);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 15px;
  cursor: pointer;
  transition: background 0.2s;
}

.search-btn:hover {
  background: var(--primary-hover);
}

.filter-bar {
  display: flex;
  gap: 16px;
}

.filter-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
  color: var(--text-secondary);
  cursor: pointer;
}

.drug-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.drug-card {
  background: white;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.2s;
}

.drug-card:hover {
  border-color: var(--primary-color);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.drug-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-main);
  margin-bottom: 8px;
}

.drug-func {
  font-size: 13px;
  color: var(--text-light);
  line-height: 1.5;
  margin-bottom: 12px;
}

.drug-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 500;
}

.tag-danger {
  background: #fef2f2;
  color: #dc2626;
}

.tag-warning {
  background: #fffbeb;
  color: #d97706;
}

.tag-info {
  background: #f0f9ff;
  color: var(--info-color);
}

.loading-state,
.empty-state {
  text-align: center;
  padding: 60px 0;
  color: var(--text-light);
  font-size: 15px;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-top: 24px;
  padding: 16px 0;
}

.pagination button {
  padding: 8px 16px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: white;
  cursor: pointer;
  font-size: 14px;
  color: var(--text-secondary);
  transition: all 0.2s;
}

.pagination button:hover:not(:disabled) {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.pagination button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.page-info {
  font-size: 14px;
  color: var(--text-light);
}
</style>
