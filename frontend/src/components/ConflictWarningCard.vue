<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  severity: 'CRITICAL' | 'WARNING' | 'INFO'
  pairs: string[]
  reasons: string[]
}

const props = defineProps<Props>()

const severityClasses = computed(() => {
  switch (props.severity) {
    case 'CRITICAL':
      return 'border-red-500 bg-red-50 text-red-800'
    case 'WARNING':
      return 'border-yellow-500 bg-yellow-50 text-yellow-800'
    case 'INFO':
      return 'border-blue-500 bg-blue-50 text-blue-800'
    default:
      return 'border-slate-200 bg-slate-50 text-slate-800'
  }
})

const severityIcon = computed(() => {
  switch (props.severity) {
    case 'CRITICAL':
      return '🔴'
    case 'WARNING':
      return '⚠️'
    case 'INFO':
      return 'ℹ️'
    default:
      return '⚠️'
  }
})
</script>

<template>
  <div 
    class="warning-card border-l-4 rounded-lg p-4 mb-3"
    :class="severityClasses"
  >
    <div class="font-semibold flex items-center gap-2 mb-2">
      <span>{{ severityIcon }}</span>
      <span>配伍禁忌提醒</span>
    </div>
    <div class="text-sm">
      <div class="mb-1">
        <span class="font-medium">冲突组合：</span>
        <span v-for="(pair, idx) in pairs" :key="idx">{{ pair }}{{ idx < pairs.length - 1 ? '、' : '' }}</span>
      </div>
      <div>
        <span class="font-medium">原因：</span>
        <span v-for="(reason, idx) in reasons" :key="idx">{{ reason }}{{ idx < reasons.length - 1 ? '；' : '' }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.warning-card {
  transition: all 0.2s ease;
}
</style>
