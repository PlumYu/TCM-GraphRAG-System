<template>
  <div class="compare-page">
    <!-- Header -->
    <div class="compare-header">
      <h1 class="compare-title">方剂对比分析</h1>
      <p class="compare-subtitle">选择 2-3 种药品，通过雷达图与详细表格进行多维对比</p>
    </div>

    <!-- Drug Selector -->
    <div class="selector-section">
      <div class="selector-cards">
        <div
          v-for="(slot, idx) in slots"
          :key="idx"
          class="selector-card"
          :class="{ filled: slot.drug, pulse: !slot.drug && idx === nextEmptySlot }"
        >
          <template v-if="slot.drug">
            <div class="selected-drug">
              <span class="drug-name">{{ slot.drug.name }}</span>
              <button class="remove-btn" @click="removeDrug(idx)" title="移除">×</button>
            </div>
            <div class="drug-meta">
              <span v-if="slot.drug.pregnancy_warning" class="micro-tag danger">孕妇慎用</span>
              <span v-if="slot.drug.children_warning" class="micro-tag warning">儿童慎用</span>
            </div>
          </template>
          <template v-else>
            <div class="empty-slot">
              <span class="slot-icon">+</span>
              <span class="slot-label">药品 {{ idx + 1 }}</span>
            </div>
          </template>
        </div>
      </div>

      <!-- Search Bar -->
      <div class="search-area">
        <div class="search-box">
          <span class="search-icon">&#128269;</span>
          <input
            v-model="searchKeyword"
            type="text"
            placeholder="搜索药品名称、成分或功效..."
            @input="handleSearch"
            @focus="showDropdown = true"
          />
        </div>
        <div v-if="showDropdown && searchResults.length" class="search-dropdown">
          <div
            v-for="item in searchResults"
            :key="item.id"
            class="search-item"
            :class="{ disabled: isAlreadySelected(item.id) }"
            @click="addDrug(item)"
          >
            <span class="item-name">{{ item.name }}</span>
            <span class="item-func">{{ truncate(item.functions, 30) }}</span>
            <span v-if="isAlreadySelected(item.id)" class="item-badge">已选</span>
          </div>
        </div>
      </div>

      <button
        class="compare-btn"
        :disabled="selectedCount < 2 || comparing"
        @click="doCompare"
      >
        <span v-if="comparing" class="spinner"></span>
        {{ comparing ? '对比分析中...' : '开始对比' }}
      </button>
    </div>

    <!-- Results -->
    <div v-if="compareResult" class="results-section">
      <!-- Radar + Similarity Row -->
      <div class="chart-row">
        <div class="radar-card">
          <h3 class="card-title">多维雷达图</h3>
          <div ref="radarChartRef" class="radar-chart"></div>
        </div>
        <div class="similarity-card">
          <h3 class="card-title">成分相似度</h3>
          <div v-for="(sim, key) in compareResult.similarity" :key="key" class="sim-item">
            <div class="sim-pair">
              {{ getDrugNameById(key.split('-')[0]) }}
              <span class="sim-vs">VS</span>
              {{ getDrugNameById(key.split('-')[1]) }}
            </div>
            <div class="sim-bar-wrap">
              <div class="sim-bar" :style="{ width: sim.jaccard + '%' }"></div>
              <span class="sim-value">{{ sim.jaccard }}%</span>
            </div>
            <div v-if="sim.shared_ingredients.length" class="shared-tags">
              <span v-for="ing in sim.shared_ingredients.slice(0, 6)" :key="ing" class="shared-tag">
                {{ ing }}
              </span>
              <span v-if="sim.shared_ingredients.length > 6" class="shared-tag more">
                +{{ sim.shared_ingredients.length - 6 }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Comparison Table -->
      <div class="table-card">
        <h3 class="card-title">详细对比表</h3>
        <div class="table-scroll">
          <table class="compare-table">
            <thead>
              <tr>
                <th class="th-label">对比维度</th>
                <th v-for="d in compareResult.table" :key="d.id">{{ d.name }}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td class="td-label">功能主治</td>
                <td v-for="d in compareResult.table" :key="d.id + '-func'">
                  <span class="cell-text">{{ d.functions || '-' }}</span>
                </td>
              </tr>
              <tr>
                <td class="td-label">主要成分</td>
                <td v-for="d in compareResult.table" :key="d.id + '-ing'">
                  <span class="cell-text">{{ d.ingredients || '-' }}</span>
                </td>
              </tr>
              <tr>
                <td class="td-label">成分数量</td>
                <td v-for="d in compareResult.table" :key="d.id + '-ic'">
                  <span class="cell-num">{{ d.ingredient_count }}</span>
                </td>
              </tr>
              <tr>
                <td class="td-label">适应症广度</td>
                <td v-for="d in compareResult.table" :key="d.id + '-ib'">
                  <span class="cell-num">{{ d.indication_breadth }}</span>
                </td>
              </tr>
              <tr>
                <td class="td-label">安全评分</td>
                <td v-for="d in compareResult.table" :key="d.id + '-ss'">
                  <span class="safety-badge" :class="safetyClass(d.safety_score)">
                    {{ d.safety_score }}
                  </span>
                </td>
              </tr>
              <tr>
                <td class="td-label">特殊人群</td>
                <td v-for="d in compareResult.table" :key="d.id + '-warn'">
                  <div class="warn-list">
                    <span v-if="d.pregnancy_warning" class="micro-tag danger">孕妇</span>
                    <span v-if="d.children_warning" class="micro-tag warning">儿童</span>
                    <span v-if="d.elderly_warning" class="micro-tag info">老年人</span>
                    <span v-if="d.lactation_warning" class="micro-tag warning">哺乳期</span>
                    <span v-if="!d.pregnancy_warning && !d.children_warning && !d.elderly_warning && !d.lactation_warning" class="micro-tag safe">无特殊警告</span>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else class="empty-state">
      <div class="empty-icon">&#9878;</div>
      <p>选择药品后点击"开始对比"查看分析结果</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, onUnmounted } from "vue";
import { useRoute } from "vue-router";
import { drugsApi } from "../api/drugs";
import { comparisonApi } from "../api/comparison";
import * as echarts from "echarts";

const route = useRoute();
const slots = ref([{ drug: null }, { drug: null }, { drug: null }]);
const searchKeyword = ref("");
const searchResults = ref([]);
const showDropdown = ref(false);
const comparing = ref(false);
const compareResult = ref(null);
const radarChartRef = ref(null);
let radarChart = null;
let searchTimer = null;

const selectedCount = computed(() => slots.value.filter((s) => s.drug).length);
const nextEmptySlot = computed(() => slots.value.findIndex((s) => !s.drug));

function truncate(text, len) {
  if (!text) return "";
  return text.length > len ? text.slice(0, len) + "..." : text;
}

function isAlreadySelected(id) {
  return slots.value.some((s) => s.drug && s.drug.id === id);
}

function handleSearch() {
  if (searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    if (!searchKeyword.value.trim()) {
      searchResults.value = [];
      return;
    }
    try {
      const res = await drugsApi.list({
        keyword: searchKeyword.value,
        page: 1,
        page_size: 10,
      });
      searchResults.value = res.data || [];
    } catch {
      searchResults.value = [];
    }
  }, 300);
}

function addDrug(drug) {
  if (isAlreadySelected(drug.id)) return;
  const idx = nextEmptySlot.value;
  if (idx === -1) return;
  slots.value[idx].drug = drug;
  searchKeyword.value = "";
  searchResults.value = [];
  showDropdown.value = false;
}

function removeDrug(idx) {
  slots.value[idx].drug = null;
  compareResult.value = null;
}

async function doCompare() {
  const ids = slots.value.filter((s) => s.drug).map((s) => s.drug.id);
  if (ids.length < 2) return;
  comparing.value = true;
  try {
    const res = await comparisonApi.compare(ids);
    compareResult.value = res;
    await nextTick();
    renderRadar(res.radar);
  } catch (e) {
    console.error("对比失败:", e);
  } finally {
    comparing.value = false;
  }
}

function getDrugNameById(idStr) {
  const id = parseInt(idStr);
  const slot = slots.value.find((s) => s.drug && s.drug.id === id);
  return slot ? slot.drug.name : idStr;
}

function safetyClass(score) {
  if (score >= 75) return "safe";
  if (score >= 50) return "mid";
  return "low";
}

const RADAR_COLORS = ["#8B4513", "#B8860B", "#2D5F2D"];

function renderRadar(radarData) {
  if (!radarChartRef.value) return;
  if (radarChart) radarChart.dispose();
  radarChart = echarts.init(radarChartRef.value);
  radarChart.setOption({
    tooltip: {},
    legend: {
      bottom: 0,
      textStyle: { color: "#6b5b4f", fontSize: 13 },
    },
    radar: {
      indicator: radarData.indicators,
      shape: "polygon",
      splitNumber: 4,
      axisName: { color: "#3b2f2f", fontSize: 13 },
      splitArea: { areaStyle: { color: ["#FFFEF5", "#f5ebe0", "#ede0d0", "#e5d5c0"] } },
      splitLine: { lineStyle: { color: "#e0d5c5" } },
      axisLine: { lineStyle: { color: "#e0d5c5" } },
    },
    series: [
      {
        type: "radar",
        data: radarData.data.map((d, i) => ({
          name: d.name,
          value: d.value,
          areaStyle: { color: RADAR_COLORS[i] + "22" },
          lineStyle: { color: RADAR_COLORS[i], width: 2 },
          itemStyle: { color: RADAR_COLORS[i] },
        })),
      },
    ],
  });
}

// Click outside to close dropdown
function onDocClick(e) {
  if (!e.target.closest(".search-area")) {
    showDropdown.value = false;
  }
}
document.addEventListener("click", onDocClick);

// 从 URL query 自动加载药品（从详情页"加入对比"跳转过来时）
onMounted(async () => {
  const drugId = route.query.drugId;
  const drugName = route.query.drugName;
  if (drugId && drugName) {
    try {
      const detail = await drugsApi.getDetail(drugId);
      if (detail) {
        slots.value[0].drug = detail;
      }
    } catch {
      // fallback：用 name 作为基本信息
      slots.value[0].drug = { id: parseInt(drugId), name: drugName };
    }
  }
});

onUnmounted(() => {
  document.removeEventListener("click", onDocClick);
  if (radarChart) radarChart.dispose();
});
</script>

<style scoped>
.compare-page {
  padding: 32px 40px;
  max-width: 1100px;
  margin: 0 auto;
}

.compare-header {
  margin-bottom: 32px;
}

.compare-title {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 8px 0;
}

.compare-subtitle {
  color: var(--text-light);
  font-size: 15px;
  margin: 0;
}

/* Selector Section */
.selector-section {
  background: #ffffff;
  border: 1px solid var(--border-color);
  border-radius: 16px;
  padding: 28px;
  margin-bottom: 28px;
}

.selector-cards {
  display: flex;
  gap: 16px;
  margin-bottom: 20px;
}

.selector-card {
  flex: 1;
  min-height: 80px;
  border: 2px dashed var(--border-color);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 16px;
  transition: all 0.3s;
}

.selector-card.filled {
  border: 2px solid var(--primary-color);
  background: var(--primary-light);
}

.selector-card.pulse {
  animation: pulse-border 2s infinite;
}

@keyframes pulse-border {
  0%, 100% { border-color: var(--border-color); }
  50% { border-color: var(--tcm-accent); }
}

.selected-drug {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.drug-name {
  flex: 1;
  font-weight: 600;
  color: var(--text-main);
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.remove-btn {
  width: 24px;
  height: 24px;
  border: none;
  background: #fee2e2;
  color: #dc2626;
  border-radius: 50%;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  transition: background 0.2s;
}

.remove-btn:hover {
  background: #fecaca;
}

.drug-meta {
  display: flex;
  gap: 4px;
  margin-top: 6px;
  width: 100%;
}

.empty-slot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: var(--text-light);
}

.slot-icon {
  font-size: 24px;
  font-weight: 300;
}

.slot-label {
  font-size: 13px;
}

/* Search */
.search-area {
  position: relative;
  margin-bottom: 20px;
}

.search-box {
  display: flex;
  align-items: center;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 0 14px;
  background: var(--bg-color);
  transition: border-color 0.2s;
}

.search-box:focus-within {
  border-color: var(--primary-color);
  background: #fff;
}

.search-icon {
  font-size: 16px;
  margin-right: 8px;
  color: var(--text-light);
}

.search-box input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  padding: 12px 0;
  font-size: 14px;
  color: var(--text-main);
}

.search-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: #fff;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  max-height: 260px;
  overflow-y: auto;
  z-index: 20;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  margin-top: 4px;
}

.search-item {
  padding: 10px 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  transition: background 0.15s;
}

.search-item:hover:not(.disabled) {
  background: var(--primary-light);
}

.search-item.disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.item-name {
  font-weight: 600;
  color: var(--text-main);
  font-size: 14px;
  white-space: nowrap;
}

.item-func {
  flex: 1;
  color: var(--text-light);
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-badge {
  font-size: 12px;
  color: var(--text-light);
  background: var(--border-light);
  padding: 2px 8px;
  border-radius: 4px;
}

.compare-btn {
  width: 100%;
  padding: 13px;
  font-size: 15px;
  font-weight: 600;
  color: #fff;
  background: var(--primary-color);
  border: none;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.compare-btn:hover:not(:disabled) {
  background: var(--primary-hover);
}

.compare-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Results */
.results-section {
  animation: fadeUp 0.4s ease;
}

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(16px); }
  to { opacity: 1; transform: translateY(0); }
}

.chart-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 20px;
}

.radar-card,
.similarity-card,
.table-card {
  background: #ffffff;
  border: 1px solid var(--border-color);
  border-radius: 14px;
  padding: 24px;
}

.card-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 16px 0;
}

.radar-chart {
  width: 100%;
  height: 320px;
}

/* Similarity */
.sim-item {
  margin-bottom: 18px;
}

.sim-item:last-child {
  margin-bottom: 0;
}

.sim-pair {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-main);
  margin-bottom: 6px;
}

.sim-vs {
  display: inline-block;
  font-size: 11px;
  font-weight: 700;
  color: var(--text-light);
  background: var(--border-light);
  padding: 1px 6px;
  border-radius: 4px;
  margin: 0 6px;
  vertical-align: middle;
}

.sim-bar-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.sim-bar-wrap::before {
  content: '';
  flex: 1;
  height: 8px;
  background: var(--border-light);
  border-radius: 4px;
  position: relative;
}

.sim-bar-wrap {
  position: relative;
  height: 8px;
  background: var(--border-light);
  border-radius: 4px;
  overflow: visible;
  margin-bottom: 10px;
}

.sim-bar {
  height: 100%;
  background: linear-gradient(90deg, var(--primary-color), var(--tcm-accent));
  border-radius: 4px;
  transition: width 0.6s ease;
}

.sim-value {
  position: absolute;
  right: 0;
  top: -20px;
  font-size: 13px;
  font-weight: 700;
  color: var(--primary-color);
}

.shared-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
}

.shared-tag {
  font-size: 12px;
  padding: 2px 8px;
  background: var(--primary-light);
  color: var(--primary-color);
  border-radius: 4px;
}

.shared-tag.more {
  background: var(--border-light);
  color: var(--text-light);
}

/* Table */
.table-card {
  margin-bottom: 20px;
}

.table-scroll {
  overflow-x: auto;
}

.compare-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.compare-table th,
.compare-table td {
  padding: 14px 16px;
  text-align: left;
  border-bottom: 1px solid var(--border-light);
  vertical-align: top;
}

.compare-table thead th {
  background: var(--bg-color);
  font-weight: 700;
  color: var(--text-main);
  position: sticky;
  top: 0;
}

.th-label,
.td-label {
  font-weight: 600;
  color: var(--text-secondary);
  white-space: nowrap;
  min-width: 100px;
}

.cell-text {
  color: var(--text-main);
  line-height: 1.6;
  display: block;
}

.cell-num {
  font-weight: 700;
  color: var(--text-main);
  font-size: 18px;
}

.safety-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 6px;
  font-weight: 700;
  font-size: 15px;
}

.safety-badge.safe {
  background: #ecfdf5;
  color: #059669;
}

.safety-badge.mid {
  background: #fffbeb;
  color: #d97706;
}

.safety-badge.low {
  background: #fef2f2;
  color: #dc2626;
}

.warn-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

/* Micro Tags */
.micro-tag {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 500;
  white-space: nowrap;
}

.micro-tag.danger { background: #fef2f2; color: #dc2626; }
.micro-tag.warning { background: #fffbeb; color: #d97706; }
.micro-tag.info { background: #f0f9ff; color: var(--info-color); }
.micro-tag.safe { background: #ecfdf5; color: #059669; }

/* Empty State */
.empty-state {
  text-align: center;
  padding: 60px 0;
  color: var(--text-light);
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-state p {
  font-size: 15px;
}
</style>
