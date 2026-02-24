<template>
  <div class="graph-container">
    <div class="header-area">
      <h2>🕸️ 本草·循证 - 知识图谱探索</h2>
      <div class="search-box">
        <input 
          type="text" 
          v-model="searchKeyword" 
          placeholder="搜索中药、成分或症状（如：山药）" 
          @keyup.enter="fetchGraphData"
          class="custom-input"
        />
        <button @click="fetchGraphData" class="custom-button">探索图谱</button>
      </div>
    </div>
    
    <div class="chart-wrapper">
      <div ref="chartRef" class="echarts-canvas"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, shallowRef } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'

const searchKeyword = ref('六味地黄丸')
const chartRef = ref(null)
const chartInstance = shallowRef(null)

// ✅ 调色盘：使用更高级、更柔和的莫兰迪色系
const categories = [
  { name: '中药', itemStyle: { color: '#3b82f6' } }, // 科技蓝
  { name: '成分', itemStyle: { color: '#10b981' } }, // 森林绿
  { name: '症状', itemStyle: { color: '#f59e0b' } }  // 琥珀黄
]

const fetchGraphData = async () => {
  if (!searchKeyword.value) return
  try {
    chartInstance.value?.showLoading({ 
      color: '#3b82f6', 
      textColor: '#64748b', 
      maskColor: 'rgba(255, 255, 255, 0.6)' 
    })
    const token = localStorage.getItem('token')
    const url = `/api/graph/graph/visualize?keyword=${searchKeyword.value}`
    const res = await axios.get(url, { headers: { 'Authorization': `Bearer ${token}` } })
    if (res.data.code === 200) {
      renderGraph(res.data.data.nodes, res.data.data.links)
    }
  } catch (error) {
    console.error("检索失败:", error)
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
        color: '#475569', // 深灰色标签
        fontSize: 12,
        distance: 8 
      },
      category: categories.findIndex(c => c.name === cat)
    }
  })

  const formattedLinks = links.map(link => {
    let rel = link.value === 'CONTAINS' ? '包含成分' : (link.value === 'TREATS' ? '主治症状' : link.value)
    return { 
      ...link, 
      value: rel, 
      label: { show: false } 
    }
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
      force: {
        repulsion: 2000,
        edgeLength: 150,
        friction: 0.4,
        containProp: true 
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: { width: 4 }
      },
      lineStyle: { 
        color: '#cbd5e1', // 浅灰色连线
        curveness: 0.1, 
        opacity: 0.6, 
        width: 1.5 
      }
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
/* ==========================================
   🌿 柔和浅色背景排版
========================================== */
.graph-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 25px;
  background-color: #f8fafc; /* 统一底色 */
  box-sizing: border-box;
}

.header-area h2 { 
  color: #1e293b; 
  text-align: center; 
  font-weight: 600; 
  letter-spacing: 0.5px; 
  margin-top: 10px;
}

.search-box { 
  display: flex; 
  justify-content: center; 
  gap: 12px; 
  margin: 25px 0; 
}

/* 输入框改为 Slate 风格 */
.custom-input { 
  width: 350px; 
  padding: 12px 24px; 
  background: #ffffff; 
  border: 1px solid #cbd5e1; 
  color: #1e293b; 
  border-radius: 25px; 
  outline: none; 
  box-shadow: 0 2px 4px rgba(0,0,0,0.02);
  transition: all 0.3s;
}

.custom-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.1);
}

.custom-button { 
  padding: 10px 30px; 
  background: #3b82f6; 
  color: white; 
  border-radius: 25px; 
  border: none; 
  cursor: pointer; 
  font-weight: 600;
  transition: all 0.3s;
}

.custom-button:hover { 
  background: #2563eb; 
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2);
}

/* ==========================================
   📉 图谱区域：实体白面板 + 细腻阴影
========================================== */
.chart-wrapper {
  flex: 1;
  background: #ffffff;
  border-radius: 24px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05);
  overflow: hidden;
  display: flex;
}

.echarts-canvas { 
  flex: 1; 
}
</style>