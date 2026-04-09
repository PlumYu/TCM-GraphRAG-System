<script setup lang="ts">
/**
 * VoiceRecordButton - Press-and-hold microphone button with recording animation (MULT-02).
 *
 * Uses useVoiceInput composable internally. Emits transcript to parent
 * for insertion into input field (D-20: no auto-submit).
 */
import { watch } from 'vue'
import { useVoiceInput } from '../composables/useVoiceInput'
import { Mic } from 'lucide-vue-next'

defineProps<{
  disabled: boolean
}>()

const emit = defineEmits<{
  transcript: [text: string]
}>()

const {
  isRecording,
  transcript,
  interimTranscript,
  isSupported,
  error,
  startRecording,
  stopRecording,
} = useVoiceInput()

// Emit final transcript to parent when it changes
watch(transcript, (newVal) => {
  if (newVal) {
    emit('transcript', newVal)
  }
})
</script>

<template>
  <div class="voice-record-wrapper">
    <!-- Recording indicator label -->
    <span v-if="isRecording" class="recording-label">
      正在录音...
    </span>

    <button
      class="voice-btn"
      :class="{
        recording: isRecording,
        unsupported: !isSupported,
      }"
      :disabled="disabled || !isSupported"
      :title="!isSupported ? '当前浏览器不支持语音输入，请使用 Chrome 或 Edge 浏览器' : '长按说话'"
      aria-label="语音输入"
      :aria-pressed="isRecording"
      @mousedown.prevent="startRecording"
      @mouseup.prevent="stopRecording"
      @mouseleave="isRecording && stopRecording()"
      @touchstart.prevent="startRecording"
      @touchend.prevent="stopRecording"
    >
      <Mic :size="18" class="mic-icon" />
      <!-- Pulsing ring animation during recording -->
      <span v-if="isRecording" class="pulse-ring"></span>
    </button>
  </div>
</template>

<style scoped>
.voice-record-wrapper {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.recording-label {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: 12px;
  color: #3b82f6;
  margin-bottom: 4px;
  animation: fadeIn 0.2s ease-out;
}

.voice-btn {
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
  /* 44px tap target via padding */
  box-sizing: content-box;
  margin: -4px;
  padding: 4px;
}

.voice-btn:hover:not(:disabled) {
  background: #f1f5f9;
}

.voice-btn.recording {
  background: #eff6ff;
}

.voice-btn.unsupported,
.voice-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.mic-icon {
  color: var(--text-muted);
  z-index: 1;
  transition: color 0.2s;
}

.voice-btn:hover:not(:disabled) .mic-icon {
  color: var(--accent);
}

.voice-btn.recording .mic-icon {
  color: var(--danger);
}

.pulse-ring {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 36px;
  height: 36px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  border: 2px solid rgba(59, 130, 246, 0.4);
  animation: pulse-ring 1.5s ease-out infinite;
}

@keyframes pulse-ring {
  0% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.4;
  }
  100% {
    transform: translate(-50%, -50%) scale(1.3);
    opacity: 0;
  }
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateX(-50%) translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
}
</style>
