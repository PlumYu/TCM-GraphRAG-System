<template>
  <div class="graph-container">
    <div class="header-area">
      <h2><Network :size="20" class="header-icon" /> 本草·循证 - 知识图谱探索</h2>
      <div class="search-box">
        <input
          type="text"
          v-model="searchKeyword"
          placeholder="搜索中药、成分或症状（如：山药）"
          @keyup.enter="fetchGraphData"
          class="custom-input"
        />
        <button @click="fetchGraphData" class="custom-button">
          <Search :size="14" /> 探索图谱
        </button>
      </div>
    </div>

    <div class="chart-wrapper">
      <div ref="chartRef" class="echarts-canvas"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, shallowRef } from 'vue'
import * as echarts from 'echarts'
import { graphApi } from '../api/graph'
import { Network, Search } from 'lucide-vue-next'

const searchKeyword = ref('六味地黄丸')
const chartRef = ref(null)
const chartInstance = shallowRef(null)

const categories = [
  { name: '中药', itemStyle: { color: '#3b82f6' } },
  { name: '成分', itemStyle: { color: '#10b981' } },
  { name: '症状', itemStyle: { color: '#f59e0b' } }
]

const fetchGraphData = async () => {
  if (!searchKeyword.value) return
  try {
    chartInstance.value?.showLoading({
      color: '#3b82f6',
      textColor: '#64748b',
      maskColor: 'rgba(255, 255, 255, 0.6)'
    })

    const res = await graphApi.getVisualizeData(searchKeyword.value)

    if (res.code === 200) {
      renderGraph(res.data.nodes, res.data.links)
    }
  } catch (error) {
    console.error("图谱加载失败")
  } finally {
    chartInstance.value?.hideLoading()
  }
}

const renderGraph = (nodes, links) => {
  const formattedNodes = nodes.map(node => {
    let cat = node.category === 'Drug' ? '中药' : (node.category === 'Ingredient' ? '成分' : '症状')
    return {
      ...node,
      symbolSize: node.category === 'Drug' ? 55 : 30,
      label: {
        show: true,
        position: 'bottom',
        color: '#475569',
        fontSize: 12,
        distance: 8
      },
      category: categories.findIndex(c => c.name === cat)
    }
  })

  const formattedLinks = links.map(link => {
    let rel = link.value === 'CONTAINS' ? '包含成分' : (link.value === 'TREATS' ? '主治症状' : link.value)
    return { ...link, value: rel, label: { show: false } }
  })

  const option = {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e2e8f0',
      borderWidth: 1,
      padding: [10, 15],
      textStyle: { color: '#1e293b', fontSize: 13 },
      extraCssText: 'box-shadow: 0 4px 12px rgba(0,0,0,0.1);',
      formatter: (p) => {
        if (p.dataType === 'edge') {
          return `<div style="color:#64748b; font-size:12px">关系：</div><b>${p.data.source}</b> <span style="color:#3b82f6;margin:0 4px;">${p.data.value}</span> <b>${p.data.target}</b>`;
        }
        return `<div style="color:#64748b; font-size:12px">节点类型：${categories[p.data.category].name}</div><b>${p.name}</b>`;
      }
    },
    legend: {
      show: true,
      data: categories.map(c => c.name),
      bottom: 20,
      textStyle: { color: '#64748b' }
    },
    series: [{
      type: 'graph',
      layout: 'force',
      data: formattedNodes,
      links: formattedLinks,
      categories: categories,
      roam: true,
      draggable: true,
      force: { repulsion: 2000, edgeLength: 150, friction: 0.4, containProp: true },
      emphasis: { focus: 'adjacency', lineStyle: { width: 4 } },
      lineStyle: { color: '#cbd5e1', curveness: 0.1, opacity: 0.6, width: 1.5 }
    }]
  }
  chartInstance.value.setOption(option)
}

onMounted(() => {
  chartInstance.value = echarts.init(chartRef.value)
  window.addEventListener('resize', () => chartInstance.value?.resize())
  fetchGraphData()
})
</script>

<style scoped>
.graph-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 25px;
  background-color: var(--bg-page);
  box-sizing: border-box;
}

.header-area h2 {
  color: var(--text-primary);
  text-align: center;
  font-weight: 600;
  letter-spacing: 0.5px;
  margin-top: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.header-icon {
  color: var(--accent);
}

.search-box {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin: 25px 0;
}

.custom-input {
  width: 350px;
  padding: 12px 24px;
  background: var(--bg-card);
  border: 1px solid var(--gray-300);
  color: var(--text-primary);
  border-radius: 25px;
  outline: none;
  box-shadow: var(--shadow-sm);
  transition: all var(--transition-slow);
}

.custom-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.1);
}

.custom-button {
  padding: 10px 30px;
  background: var(--accent);
  color: white;
  border-radius: 25px;
  border: none;
  cursor: pointer;
  font-weight: 600;
  transition: all var(--transition-slow);
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.custom-button:hover {
  background: var(--accent-hover);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2);
}

.chart-wrapper {
  flex: 1;
  background: var(--bg-card);
  border-radius: var(--radius-xl);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-lg);
  overflow: hidden;
  display: flex;
}

.echarts-canvas {
  flex: 1;
}
</style>
