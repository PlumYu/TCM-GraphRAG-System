<template>
  <div class="dashboard-page">
    <!-- 标题栏 -->
    <div class="dash-header">
      <h1 class="dash-title">数据驾驶舱</h1>
      <div class="dash-time">{{ currentTime }}</div>
    </div>

    <!-- 第一行：核心指标卡片 -->
    <div class="stat-cards">
      <div class="stat-card" v-for="card in statCards" :key="card.label">
        <div class="card-icon" :style="{ background: card.bg }">{{ card.icon }}</div>
        <div class="card-body">
          <div class="card-value">
            <CountUp :end="card.value" :duration="1.5" />
          </div>
          <div class="card-label">{{ card.label }}</div>
        </div>
      </div>
    </div>

    <!-- 第二行：体质分布 / 知识图谱结构 / 用药安全 -->
    <div class="chart-row">
      <div class="chart-box">
        <h3 class="chart-title">体质分布画像</h3>
        <v-chart class="chart" :option="constitutionOpt" autoresize />
      </div>
      <div class="chart-box">
        <h3 class="chart-title">知识图谱结构</h3>
        <v-chart class="chart" :option="graphOpt" autoresize />
      </div>
      <div class="chart-box">
        <h3 class="chart-title">用药安全警告</h3>
        <v-chart class="chart" :option="warningOpt" autoresize />
      </div>
    </div>

    <!-- 第三行：聊天趋势 / 性别分布 -->
    <div class="chart-row">
      <div class="chart-box wide">
        <h3 class="chart-title">近7日问诊趋势</h3>
        <v-chart class="chart" :option="trendOpt" autoresize />
      </div>
      <div class="chart-box narrow">
        <h3 class="chart-title">用户性别分布</h3>
        <v-chart class="chart" :option="genderOpt" autoresize />
      </div>
    </div>

    <!-- 第四行：热门文章排行 -->
    <div class="chart-row">
      <div class="chart-box full">
        <h3 class="chart-title">热门文章 TOP5</h3>
        <v-chart class="chart" :option="articlesOpt" autoresize />
      </div>
    </div>

    <!-- 加载遮罩 -->
    <div class="loading-mask" v-if="loading">
      <div class="loading-spinner"></div>
      <p>数据加载中...</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { PieChart, BarChart, LineChart, RadarChart } from "echarts/charts";
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  RadarComponent,
} from "echarts/components";
import VChart from "vue-echarts";
import { statsApi } from "../api/stats";

use([
  CanvasRenderer,
  PieChart,
  BarChart,
  LineChart,
  RadarChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  RadarComponent,
]);

// ---------- CountUp 组件 ----------
const CountUp = {
  props: { end: { type: Number, default: 0 }, duration: { type: Number, default: 1.5 } },
  setup(props) {
    const display = ref(0);
    const animate = () => {
      const range = props.end;
      const startTime = performance.now();
      const step = (now) => {
        const elapsed = (now - startTime) / (props.duration * 1000);
        if (elapsed >= 1) { display.value = props.end; return; }
        display.value = Math.round(range * elapsed);
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
    onMounted(animate);
    return { display };
  },
  template: `<span>{{ display.toLocaleString() }}</span>`,
};

// ---------- 状态 ----------
const loading = ref(true);
const data = ref(null);
const currentTime = ref("");
let timer = null;

function updateTime() {
  const now = new Date();
  currentTime.value = now.toLocaleString("zh-CN", {
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit",
  });
}

onMounted(async () => {
  updateTime();
  timer = setInterval(updateTime, 1000);
  try {
    const res = await statsApi.getDashboard();
    data.value = res;
  } catch (e) {
    console.error("统计数据加载失败:", e);
  } finally {
    loading.value = false;
  }
});

onUnmounted(() => { if (timer) clearInterval(timer); });

// ---------- 中医药主题色 ----------
const TCM = {
  brown: "#8B4513",
  brownLight: "#a0522d",
  gold: "#B8860B",
  goldLight: "#d4a017",
  green: "#2D5F2D",
  greenLight: "#4a8c4a",
  red: "#c0392b",
  redLight: "#e74c3c",
  text: "#3b2f2f",
  textSub: "#6b5b4f",
  border: "#e0d5c5",
  gridLine: "rgba(139,69,19,0.08)",
};
const COLORS = [TCM.brown, TCM.gold, TCM.green, TCM.red, "#5b7fa5", TCM.brownLight, TCM.goldLight, TCM.greenLight, "#8e7cc3"];

// ---------- 指标卡片 ----------
const statCards = computed(() => {
  if (!data.value) return [];
  const o = data.value.overview;
  return [
    { icon: "💊", label: "中成药数", value: o.drug_count, bg: "rgba(139,69,19,0.1)" },
    { icon: "🔗", label: "图谱节点", value: o.graph_nodes, bg: "rgba(45,95,45,0.1)" },
    { icon: "🌐", label: "图谱关系", value: o.graph_edges, bg: "rgba(184,134,11,0.1)" },
    { icon: "📰", label: "知识文章", value: o.article_count, bg: "rgba(91,127,165,0.1)" },
    { icon: "👥", label: "注册用户", value: o.user_count, bg: "rgba(139,69,19,0.1)" },
    { icon: "💬", label: "累计问诊", value: o.chat_count, bg: "rgba(45,95,45,0.1)" },
  ];
});

// ---------- 体质分布（雷达图）----------
const constitutionOpt = computed(() => {
  if (!data.value) return {};
  const dist = data.value.constitution_dist;
  const keys = Object.keys(dist);
  if (!keys.length) return { graphic: { type: "text", left: "center", top: "middle", style: { text: "暂无体质数据", fill: TCM.textSub, fontSize: 14 } } };
  const maxVal = Math.max(...Object.values(dist), 1);
  return {
    tooltip: {},
    radar: {
      indicator: keys.map(k => ({ name: k, max: maxVal })),
      shape: "polygon",
      splitNumber: 4,
      axisName: { color: TCM.textSub, fontSize: 11 },
      splitLine: { lineStyle: { color: TCM.border } },
      splitArea: { areaStyle: { color: ["rgba(184,134,11,0.03)", "rgba(184,134,11,0.08)"] } },
      axisLine: { lineStyle: { color: TCM.border } },
    },
    series: [{
      type: "radar",
      data: [{ value: keys.map(k => dist[k]), name: "人数" }],
      areaStyle: { color: "rgba(184,134,11,0.2)" },
      lineStyle: { color: TCM.gold, width: 2 },
      itemStyle: { color: TCM.gold },
    }],
  };
});

// ---------- 图谱结构（饼图）----------
const graphOpt = computed(() => {
  if (!data.value) return {};
  const gs = data.value.graph_stats;
  const nodeData = Object.entries(gs.node_labels).map(([k, v]) => ({ name: `${k}`, value: v }));
  const relData = Object.entries(gs.rel_types).map(([k, v]) => ({ name: k, value: v }));
  return {
    tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
    legend: { bottom: 0, textStyle: { color: TCM.textSub, fontSize: 11 }, itemWidth: 12, itemHeight: 8 },
    series: [
      {
        name: "节点", type: "pie", radius: ["0%", "35%"], center: ["50%", "45%"],
        label: { show: false },
        data: nodeData,
        itemStyle: { borderColor: "#fff", borderWidth: 2 },
      },
      {
        name: "关系", type: "pie", radius: ["45%", "65%"], center: ["50%", "45%"],
        label: { color: TCM.textSub, fontSize: 11, formatter: "{b}\n{d}%" },
        data: relData,
        itemStyle: { borderColor: "#fff", borderWidth: 2 },
      },
    ],
    color: COLORS,
  };
});

// ---------- 用药安全警告（横向柱状图）----------
const warningOpt = computed(() => {
  if (!data.value) return {};
  const w = data.value.drug_warnings;
  const keys = Object.keys(w);
  const values = Object.values(w);
  return {
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    grid: { left: 90, right: 40, top: 10, bottom: 20 },
    xAxis: { type: "value", axisLabel: { color: TCM.textSub }, splitLine: { lineStyle: { color: TCM.gridLine } } },
    yAxis: { type: "category", data: keys, axisLabel: { color: TCM.text, fontSize: 12 }, axisLine: { lineStyle: { color: TCM.border } } },
    series: [{
      type: "bar", data: values, barWidth: 18,
      itemStyle: {
        borderRadius: [0, 4, 4, 0],
        color: { type: "linear", x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: TCM.red }, { offset: 1, color: TCM.gold }] },
      },
      label: { show: true, position: "right", color: TCM.brown, fontSize: 13, fontWeight: 600 },
    }],
  };
});

// ---------- 问诊趋势（折线图）----------
const trendOpt = computed(() => {
  if (!data.value) return {};
  const trend = data.value.chat_trend;
  const dates = trend.map(t => t.date.slice(5));
  const counts = trend.map(t => t.count);
  return {
    tooltip: { trigger: "axis" },
    grid: { left: 50, right: 20, top: 15, bottom: 30 },
    xAxis: { type: "category", data: dates, axisLabel: { color: TCM.textSub }, axisLine: { lineStyle: { color: TCM.border } } },
    yAxis: { type: "value", axisLabel: { color: TCM.textSub }, splitLine: { lineStyle: { color: TCM.gridLine } }, minInterval: 1 },
    series: [{
      type: "line", data: counts, smooth: true,
      lineStyle: { color: TCM.green, width: 3 },
      areaStyle: { color: { type: "linear", x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: "rgba(45,95,45,0.25)" }, { offset: 1, color: "rgba(45,95,45,0)" }] } },
      itemStyle: { color: TCM.green, borderColor: "#fff", borderWidth: 2 },
      symbol: "circle", symbolSize: 8,
    }],
  };
});

// ---------- 性别分布（饼图）----------
const genderOpt = computed(() => {
  if (!data.value) return {};
  const g = data.value.gender_dist;
  const pieData = Object.entries(g).map(([k, v]) => ({ name: k, value: v }));
  return {
    tooltip: { trigger: "item" },
    legend: { bottom: 0, textStyle: { color: TCM.textSub }, itemWidth: 12, itemHeight: 8 },
    series: [{
      type: "pie", radius: ["40%", "70%"], center: ["50%", "42%"],
      label: { color: TCM.text, formatter: "{b}\n{d}%" },
      data: pieData,
      itemStyle: { borderColor: "#fff", borderWidth: 2 },
      emphasis: { itemStyle: { shadowBlur: 15, shadowColor: "rgba(139,69,19,0.3)" } },
    }],
    color: ["#5b7fa5", TCM.red, TCM.gold],
  };
});

// ---------- 热门文章（横向柱状图）----------
const articlesOpt = computed(() => {
  if (!data.value) return {};
  const arts = data.value.top_articles.slice().reverse();
  if (!arts.length) return { graphic: { type: "text", left: "center", top: "middle", style: { text: "暂无文章数据", fill: TCM.textSub, fontSize: 14 } } };
  return {
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    grid: { left: 160, right: 50, top: 10, bottom: 20 },
    xAxis: { type: "value", axisLabel: { color: TCM.textSub }, splitLine: { lineStyle: { color: TCM.gridLine } } },
    yAxis: {
      type: "category",
      data: arts.map(a => a.title.length > 12 ? a.title.slice(0, 12) + "..." : a.title),
      axisLabel: { color: TCM.text, fontSize: 12 },
      axisLine: { lineStyle: { color: TCM.border } },
    },
    series: [{
      type: "bar", data: arts.map(a => a.views), barWidth: 16,
      itemStyle: {
        borderRadius: [0, 4, 4, 0],
        color: { type: "linear", x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: TCM.brown }, { offset: 1, color: TCM.gold }] },
      },
      label: { show: true, position: "right", color: TCM.brown, fontSize: 12, fontWeight: 600 },
    }],
  };
});
</script>

<style scoped>
.dashboard-page {
  position: relative;
  min-height: 100vh;
  background: var(--bg-color);
  padding: 24px 28px;
  color: var(--text-main);
  overflow-y: auto;
}

/* 标题栏 */
.dash-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 22px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-color);
}
.dash-title {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  letter-spacing: 2px;
}
.dash-time {
  font-size: 14px;
  color: var(--text-light);
  font-family: "Courier New", monospace;
}

/* 指标卡片 */
.stat-cards {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 14px;
  margin-bottom: 18px;
}
.stat-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 18px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: all 0.3s;
  box-shadow: var(--shadow);
}
.stat-card:hover {
  border-color: var(--tcm-accent);
  box-shadow: var(--shadow-lg);
  transform: translateY(-2px);
}
.card-icon {
  font-size: 26px;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
}
.card-value {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.2;
}
.card-label {
  font-size: 12px;
  color: var(--text-light);
  margin-top: 2px;
}

/* 图表行 */
.chart-row {
  display: flex;
  gap: 14px;
  margin-bottom: 14px;
}
.chart-box {
  flex: 1;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 16px;
  min-height: 280px;
  box-shadow: var(--shadow);
}
.chart-box.wide { flex: 2; }
.chart-box.narrow { flex: 1; }
.chart-box.full { flex: 1; min-height: 220px; }

.chart-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-main);
  margin: 0 0 10px 0;
  padding-left: 10px;
  border-left: 3px solid var(--tcm-accent);
}
.chart {
  width: 100%;
  height: calc(100% - 32px);
  min-height: 220px;
}
.chart-box.full .chart { min-height: 160px; }

/* 加载遮罩 */
.loading-mask {
  position: absolute;
  inset: 0;
  background: rgba(255, 254, 245, 0.85);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  z-index: 100;
  color: var(--tcm-accent);
  font-size: 15px;
}
.loading-spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--border-color);
  border-top-color: var(--tcm-accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 16px;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
