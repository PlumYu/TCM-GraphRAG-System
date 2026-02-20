<template>
  <div class="graph-container">
    <div class="header-area">
      <h2>🕸️ 本草·循证 - 知识图谱星空</h2>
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

const categories = [
  { name: '中药', itemStyle: { color: '#ff7875' } },
  { name: '成分', itemStyle: { color: '#69c0ff' } },
  { name: '症状', itemStyle: { color: '#95de64' } }
]

const fetchGraphData = async () => {
  if (!searchKeyword.value) return
  try {
    chartInstance.value?.showLoading({ color: '#69c0ff', textColor: '#fff', maskColor: 'rgba(0, 0, 0, 0.1)' })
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
      symbolSize: node.category === 'Drug' ? 60 : 32,
      label: { show: true, position: 'right', color: '#fff', distance: 10 },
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
      backgroundColor: 'rgba(15, 23, 42, 0.9)',
      borderColor: '#3b82f6',
      textStyle: { color: '#fff' },
      formatter: (p) => {
        if (p.dataType === 'edge') {
          // ✅ 修正逻辑：[源节点] -> [关系] -> [目标节点]
          return `<b>${p.data.source}</b> <span style="color:#69c0ff">${p.data.value}</span> <b>${p.data.target}</b>`;
        }
        return `${categories[p.data.category].name}: <b>${p.name}</b>`;
      }
    },
    series: [{
      type: 'graph',
      layout: 'force',
      data: formattedNodes,
      links: formattedLinks,
      categories: categories,
      roam: true,
      force: {
        repulsion: 2500,
        edgeLength: 180,
        friction: 0.6,
        containProp: true // ✅ 强制限制节点不飞出边框
      },
      emphasis: {
        focus: 'adjacency',
        edgeLabel: {
          show: true,
          // ✅ 修正连线文字显示顺序
          formatter: (p) => `${p.data.source} ${p.data.value} ${p.data.target}`,
          color: '#69c0ff',
          backgroundColor: 'rgba(0,0,0,0.8)',
          padding: [4, 8],
          borderRadius: 4
        }
      },
      lineStyle: { color: 'source', curveness: 0.25, opacity: 0.3, width: 2 }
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
  background: linear-gradient(135deg, #141e30 0%, #243b55 100%);
  box-sizing: border-box;
}
.header-area h2 { color: #fff; text-align: center; font-weight: 300; letter-spacing: 1px; }
.search-box { display: flex; justify-content: center; gap: 12px; margin: 20px 0; }
.custom-input { 
  width: 320px; padding: 12px 20px; 
  background: rgba(255,255,255,0.1); 
  border: 1px solid rgba(255,255,255,0.2); 
  color: #fff; border-radius: 25px; outline: none; 
}
.custom-button { 
  padding: 10px 25px; background: #42b983; color: white; 
  border-radius: 25px; border: none; cursor: pointer; transition: 0.3s;
}
.custom-button:hover { background: #36a372; transform: scale(1.05); }

/* ✅ 增强后的卡片阴影 */
.chart-wrapper {
  flex: 1;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 
    0 15px 35px rgba(0, 0, 0, 0.5), 
    0 0 15px rgba(59, 130, 246, 0.2) inset; /* 内发光 */
  overflow: hidden;
  display: flex;
}
.echarts-canvas { flex: 1; }
</style>