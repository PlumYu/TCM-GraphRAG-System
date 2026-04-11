<template>
  <div class="inline-graph-wrapper" v-if="hasData" ref="wrapperRef">
    <div class="graph-header" @click="expanded = !expanded">
      <span class="graph-icon">🕸️</span>
      <span class="graph-title">{{ title || '知识图谱关联' }}</span>
      <span class="graph-toggle">{{ expanded ? '▲ 收起' : '▼ 展开' }}</span>
    </div>
    <div v-show="expanded" class="graph-container" ref="chartRef"></div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  graphData: {
    type: Object,
    default: () => ({ nodes: [], links: [] })
  },
  title: {
    type: String,
    default: ''
  }
})

const chartRef = ref(null)
const wrapperRef = ref(null)
const expanded = ref(false)
let chartInstance = null

const categoryColors = {
  Drug: '#8B4513',
  Ingredient: '#16a34a',
  Symptom: '#ea580c',
  Syndrome: '#7c3aed'
}

const categoryNames = {
  Drug: '药品',
  Ingredient: '成分',
  Symptom: '症状',
  Syndrome: '证候'
}

const hasData = computed(() => {
  return props.graphData?.nodes?.length > 0
})

const categories = computed(() => {
  const seen = new Set()
  const cats = []
  for (const node of (props.graphData?.nodes || [])) {
    if (!seen.has(node.category)) {
      seen.add(node.category)
      cats.push({
        name: categoryNames[node.category] || node.category,
        itemStyle: { color: categoryColors[node.category] || 'var(--text-light)' }
      })
    }
  }
  return cats
})

const renderChart = () => {
  if (!chartRef.value || !hasData.value) return

  if (chartInstance) {
    chartInstance.dispose()
  }

  chartInstance = echarts.init(chartRef.value)

  const categoryIndexMap = {}
  categories.value.forEach((cat, idx) => {
    categoryIndexMap[cat.name] = idx
  })

  const nodes = (props.graphData?.nodes || []).map(n => ({
    id: n.id,
    name: n.name,
    symbolSize: n.category === 'Drug' ? 45 : 22,
    category: categoryIndexMap[categoryNames[n.category] || n.category] ?? 0,
    label: {
      show: true,
      fontSize: n.category === 'Drug' ? 13 : 11,
      fontWeight: n.category === 'Drug' ? 'bold' : 'normal'
    }
  }))

  const relMap = {
    CONTAINS: '含',
    TREATS: '治',
    CONFLICTS_WITH: '禁忌',
    INDICATES: '证候',
    TREATS_SYNDROME: '对证'
  }

  const links = (props.graphData?.links || []).map(l => ({
    source: l.source,
    target: l.target,
    label: {
      show: true,
      formatter: relMap[l.value] || l.value,
      fontSize: 9,
      color: 'var(--text-light)'
    },
    lineStyle: { width: 1.5, curveness: 0.1 }
  }))

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        if (params.dataType === 'node') {
          const cat = categories.value[params.data.category]
          return `${cat?.name || ''}：${params.name}`
        }
        return params.data.label?.formatter || ''
      }
    },
    legend: {
      data: categories.value.map(c => c.name),
      bottom: 0,
      textStyle: { fontSize: 11, color: 'var(--text-light)' }
    },
    series: [{
      type: 'graph',
      layout: 'force',
      roam: true,
      draggable: true,
      categories: categories.value,
      data: nodes,
      links: links,
      force: {
        repulsion: 200,
        edgeLength: [80, 160],
        gravity: 0.1
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: { width: 3 }
      }
    }]
  }

  chartInstance.setOption(option)
}

watch(expanded, async (val) => {
  if (val) {
    await nextTick()
    renderChart()
    // 展开后把图谱滚动到可视区域
    await nextTick()
    wrapperRef.value?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }
})

watch(() => props.graphData, () => {
  if (expanded.value) {
    nextTick(() => renderChart())
  }
}, { deep: true })

onMounted(() => {
  window.addEventListener('resize', () => chartInstance?.resize())
})

onUnmounted(() => {
  chartInstance?.dispose()
  window.removeEventListener('resize', () => chartInstance?.resize())
})
</script>

<style scoped>
.inline-graph-wrapper {
  margin-top: 12px;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  overflow: hidden;
  background: var(--bg-color);
}

.graph-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  cursor: pointer;
  user-select: none;
  font-size: 13px;
  color: var(--text-secondary);
  transition: background 0.2s;
}

.graph-header:hover {
  background: var(--border-light);
}

.graph-icon {
  font-size: 16px;
}

.graph-title {
  font-weight: 600;
  flex: 1;
}

.graph-toggle {
  font-size: 12px;
  color: var(--text-light);
}

.graph-container {
  width: 100%;
  height: 300px;
  border-top: 1px solid var(--border-color);
}
</style>
