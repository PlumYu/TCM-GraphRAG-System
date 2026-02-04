<template>
  <button :class="['btn', type]" :disabled="loading || disabled">
    <span v-if="loading" class="spinner">↻</span>
    <slot v-else></slot>
  </button>
</template>

<script setup>
defineProps({
  loading: Boolean,
  disabled: Boolean,
  type: { type: String, default: 'primary' } // primary, text
})
</script>

<style scoped>
.btn {
  width: 100%; padding: 12px; border: none; border-radius: var(--radius);
  font-size: 14px; font-weight: 600; cursor: pointer;
  display: flex; justify-content: center; align-items: center; gap: 8px;
  transition: all 0.2s;
}
.btn:disabled { opacity: 0.6; cursor: not-allowed; }

/* 样式变体 */
.primary { background-color: var(--primary-color); color: white; }
.primary:hover:not(:disabled) { background-color: var(--primary-hover); }

.text { background: transparent; color: var(--primary-color); }
.text:hover { text-decoration: underline; }

.spinner { animation: spin 1s linear infinite; }
@keyframes spin { 100% { transform: rotate(360deg); } }
</style>