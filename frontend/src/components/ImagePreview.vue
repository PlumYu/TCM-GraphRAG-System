<script setup lang="ts">
/**
 * ImagePreview - Floating card above input area with thumbnail + confirm/cancel (MULT-01).
 *
 * Shows image thumbnail, filename, and action buttons.
 * Focus trap with Escape to dismiss.
 */
import { onMounted, onUnmounted, ref } from 'vue'

defineProps<{
  src: string
  fileName: string
}>()

const emit = defineEmits<{
  confirm: []
  cancel: []
}>()

const cardRef = ref<HTMLDivElement | null>(null)

function onKeyDown(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    emit('cancel')
  }
}

onMounted(() => {
  document.addEventListener('keydown', onKeyDown)
  // Focus the card for accessibility
  cardRef.value?.focus()
})

onUnmounted(() => {
  document.removeEventListener('keydown', onKeyDown)
})
</script>

<template>
  <div
    ref="cardRef"
    class="image-preview-card"
    role="dialog"
    aria-label="图片预览"
    tabindex="-1"
  >
    <div class="preview-content">
      <img :src="src" :alt="fileName" class="preview-thumbnail" />
      <span class="preview-filename">{{ fileName }}</span>
    </div>
    <div class="preview-actions">
      <button class="confirm-btn" @click="emit('confirm')">
        发送此图片
      </button>
      <button class="cancel-btn" @click="emit('cancel')">
        取消
      </button>
    </div>
  </div>
</template>

<style scoped>
.image-preview-card {
  position: absolute;
  bottom: 100%;
  left: 0;
  width: 100%;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  animation: slideUp 200ms ease-out;
  z-index: 10;
  outline: none;
}

.preview-content {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.preview-thumbnail {
  max-width: 200px;
  max-height: 120px;
  border-radius: 8px;
  object-fit: cover;
}

.preview-filename {
  font-size: 13px;
  color: #64748b;
  word-break: break-all;
}

.preview-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.confirm-btn {
  padding: 8px 16px;
  background: #3b82f6;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s;
}

.confirm-btn:hover {
  background: #2563eb;
}

.cancel-btn {
  padding: 8px 16px;
  background: transparent;
  color: #64748b;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}

.cancel-btn:hover {
  background: #f8fafc;
  border-color: #cbd5e1;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
