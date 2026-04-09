<script setup lang="ts">
/**
 * HerbIdentificationCard - Herb identification result display (MULT-01, D-26).
 *
 * Rendered inline in AI message flow. Shows confidence badge,
 * properties table when identified, and disclaimer when low confidence.
 */
import { computed } from 'vue'
import { Leaf, AlertTriangle } from 'lucide-vue-next'

interface HerbProperties {
  nature: string
  flavor: string
  meridian_tropism: string
  efficacy: string
}

const props = defineProps<{
  herbName: string
  confidence: number
  properties: HerbProperties
  identified: boolean
  disclaimer: string
  imageUrl: string
}>()

const confidencePercent = computed(() =>
  Math.round(props.confidence * 100)
)

const confidenceClass = computed(() => {
  if (props.confidence >= 0.8) return 'badge-high'
  if (props.confidence >= 0.5) return 'badge-medium'
  return 'badge-low'
})

const showProperties = computed(() =>
  props.identified && props.confidence >= 0.5
)
</script>

<template>
  <div
    class="herb-card"
    role="article"
    :aria-label="`药材识别结果: ${herbName}`"
  >
    <!-- Header -->
    <div class="herb-header">
      <div class="herb-title">
        <Leaf :size="16" class="herb-icon" />
        <span class="herb-heading">药材识别结果</span>
      </div>
      <span
        v-if="identified && confidence >= 0.5"
        class="confidence-badge"
        :class="confidenceClass"
      >
        {{ confidencePercent }}%
      </span>
    </div>

    <!-- Content area -->
    <div class="herb-body">
      <!-- Thumbnail if provided -->
      <img
        v-if="imageUrl"
        :src="imageUrl"
        :alt="herbName"
        class="herb-thumbnail"
      />

      <!-- Properties table when identified with sufficient confidence -->
      <div v-if="showProperties" class="herb-properties">
        <div class="prop-row">
          <span class="prop-key">药材名称</span>
          <span class="prop-value">{{ herbName }}</span>
        </div>
        <div class="prop-row">
          <span class="prop-key">性味</span>
          <span class="prop-value">{{ properties.nature }}，{{ properties.flavor }}</span>
        </div>
        <div class="prop-row">
          <span class="prop-key">归经</span>
          <span class="prop-value">{{ properties.meridian_tropism }}</span>
        </div>
        <div class="prop-row">
          <span class="prop-key">功效</span>
          <span class="prop-value">{{ properties.efficacy }}</span>
        </div>
      </div>

      <!-- Low confidence disclaimer -->
      <div v-else class="herb-disclaimer">
        <AlertTriangle :size="14" class="disclaimer-icon" />
        <span class="disclaimer-text">{{ disclaimer || '无法确认药材品种，请咨询专业药师' }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.herb-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 8px;
  animation: fadeIn 300ms ease-in;
}

.herb-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.herb-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.herb-icon {
  color: var(--brand);
}

.herb-heading {
  font-size: 15px;
  font-weight: 600;
  color: #1e293b;
}

.confidence-badge {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
  color: #ffffff;
}

.badge-high {
  background: #10a37f;
}

.badge-medium {
  background: #f59e0b;
}

.badge-low {
  background: #ef4444;
}

.herb-body {
  display: flex;
  gap: 12px;
}

.herb-thumbnail {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: 8px;
  flex-shrink: 0;
}

.herb-properties {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.prop-row {
  display: flex;
  gap: 8px;
  font-size: 13px;
  line-height: 1.6;
}

.prop-key {
  font-weight: 600;
  color: #475569;
  white-space: nowrap;
  min-width: 60px;
}

.prop-value {
  font-weight: 400;
  color: #334155;
}

.herb-disclaimer {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px;
  background: #fffbeb;
  border-left: 4px solid #f59e0b;
  border-radius: 4px;
  flex: 1;
}

.disclaimer-icon {
  color: var(--warning);
  flex-shrink: 0;
}

.disclaimer-text {
  font-size: 13px;
  color: #92400e;
  line-height: 1.5;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
