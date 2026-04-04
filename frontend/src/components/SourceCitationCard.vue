<script setup lang="ts">
import type { SourceCitation } from '../stores/chatStore'

defineProps<{
  citations: SourceCitation[]
}>()

function sourceTypeClass(sourceType: string): string {
  switch (sourceType) {
    case 'graph': return 'bg-blue-100 text-blue-700'
    case 'vector': return 'bg-green-100 text-green-700'
    case 'database': return 'bg-purple-100 text-purple-700'
    default: return 'bg-gray-100 text-gray-700'
  }
}
</script>

<template>
  <div v-if="citations.length > 0" class="mt-3 border rounded-lg border-gray-200">
    <details>
      <summary class="px-4 py-2 cursor-pointer text-sm text-gray-600 hover:bg-gray-50">
        来源引用 ({{ citations.length }}条)
      </summary>
      <div class="px-4 pb-3 space-y-2">
        <div
          v-for="(citation, index) in citations"
          :key="index"
          class="flex items-center justify-between text-sm p-2 bg-gray-50 rounded"
        >
          <div class="flex items-center gap-2">
            <span
              class="px-2 py-0.5 rounded text-xs font-medium"
              :class="sourceTypeClass(citation.source_type)"
            >
              {{ citation.source_name }}
            </span>
            <span class="text-gray-800">{{ citation.entry_name }}</span>
          </div>
          <span
            v-if="citation.relevance_score != null"
            class="text-gray-400 text-xs"
          >
            {{ (citation.relevance_score * 100).toFixed(1) }}%
          </span>
        </div>
      </div>
    </details>
  </div>
</template>
