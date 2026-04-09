<script setup lang="ts">
/**
 * TongueDiagnosisCard - Tongue diagnosis result display (MULT-03, D-23, D-26).
 *
 * Rendered inline in AI message flow. Shows structured features,
 * syndrome tags, and always-visible disclaimer banner.
 */
import { Eye, AlertTriangle } from 'lucide-vue-next'

interface TongueFeatures {
  tongue_color: string
  coating: string
  tooth_marks: string
  shape: string
}

defineProps<{
  features: TongueFeatures
  syndromes: string[]
  disclaimer: string
}>()
</script>

<template>
  <div
    class="tongue-card"
    role="article"
    aria-label="舌诊分析结果"
  >
    <!-- Header -->
    <div class="tongue-header">
      <Eye :size="16" class="tongue-icon" />
      <span class="tongue-heading">舌诊分析结果</span>
    </div>

    <!-- Features section: 2-column grid -->
    <div class="features-grid">
      <div class="feature-item">
        <span class="feature-key">舌色</span>
        <span class="feature-value">{{ features.tongue_color }}</span>
      </div>
      <div class="feature-item">
        <span class="feature-key">舌苔</span>
        <span class="feature-value">{{ features.coating }}</span>
      </div>
      <div class="feature-item">
        <span class="feature-key">齿痕</span>
        <span class="feature-value">{{ features.tooth_marks }}</span>
      </div>
      <div class="feature-item">
        <span class="feature-key">舌形</span>
        <span class="feature-value">{{ features.shape }}</span>
      </div>
    </div>

    <!-- Syndromes section -->
    <div v-if="syndromes.length > 0" class="syndromes-section">
      <span class="syndromes-label">证型参考：</span>
      <span
        v-for="(syndrome, idx) in syndromes"
        :key="idx"
        class="syndrome-tag"
      >
        {{ syndrome }}
      </span>
    </div>

    <!-- Disclaimer banner - ALWAYS visible per D-23, non-dismissable -->
    <div class="disclaimer-banner" role="alert">
      <AlertTriangle :size="14" class="disclaimer-icon" />
      <span class="disclaimer-text">{{ disclaimer || '仅供参考，不作为诊断依据' }}</span>
    </div>
  </div>
</template>

<style scoped>
.tongue-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 8px;
  animation: fadeIn 300ms ease-in;
}

.tongue-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.tongue-icon {
  color: var(--accent);
}

.tongue-heading {
  font-size: 15px;
  font-weight: 600;
  color: #1e293b;
}

.features-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f1f5f9;
}

.feature-item {
  display: flex;
  gap: 8px;
  font-size: 13px;
  line-height: 1.6;
}

.feature-key {
  font-weight: 600;
  color: #475569;
  white-space: nowrap;
}

.feature-value {
  font-weight: 400;
  color: #334155;
}

.syndromes-section {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 12px;
}

.syndromes-label {
  font-size: 13px;
  font-weight: 600;
  color: #475569;
}

.syndrome-tag {
  display: inline-block;
  padding: 2px 8px;
  background: #eff6ff;
  color: #3b82f6;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.disclaimer-banner {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  background: #fffbeb;
  border-left: 4px solid #f59e0b;
  border-radius: 4px;
}

.disclaimer-icon {
  color: var(--warning);
  flex-shrink: 0;
}

.disclaimer-text {
  font-size: 13px;
  color: #92400e;
  line-height: 1.4;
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
