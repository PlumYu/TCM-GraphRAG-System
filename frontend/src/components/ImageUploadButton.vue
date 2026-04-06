<script setup lang="ts">
/**
 * ImageUploadButton - Click-to-upload image button (MULT-01).
 *
 * Wraps a hidden file input, triggers on button click.
 * Emits selected file to parent for validation via useImageUpload.
 */
import { ref } from 'vue'

defineProps<{
  disabled: boolean
  accept?: string
}>()

const emit = defineEmits<{
  'file-selected': [file: File]
}>()

const fileInputRef = ref<HTMLInputElement | null>(null)

function triggerFileInput() {
  fileInputRef.value?.click()
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files && input.files.length > 0) {
    emit('file-selected', input.files[0])
  }
  // Reset input so same file can be re-selected
  input.value = ''
}
</script>

<template>
  <button
    class="upload-btn"
    :disabled="disabled"
    aria-label="上传图片"
    title="上传图片"
    @click="triggerFileInput"
  >
    <span class="camera-icon">📷</span>
  </button>

  <input
    ref="fileInputRef"
    type="file"
    :accept="accept || 'image/jpeg,image/png,image/webp'"
    class="hidden-input"
    @change="onFileChange"
  />
</template>

<style scoped>
.upload-btn {
  position: relative;
  width: 36px;
  height: 36px;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: transparent;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.2s ease;
  /* 44px tap target */
  box-sizing: content-box;
  margin: -4px;
  padding: 4px;
}

.upload-btn:hover:not(:disabled) {
  background: #f1f5f9;
}

.upload-btn:hover:not(:disabled) .camera-icon {
  filter: brightness(0) saturate(100%) invert(38%) sepia(93%) saturate(1352%) hue-rotate(196deg) brightness(100%) contrast(95%);
}

.upload-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.camera-icon {
  font-size: 18px;
  line-height: 1;
  transition: filter 0.2s;
}

.hidden-input {
  display: none;
}
</style>
