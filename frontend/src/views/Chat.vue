<template>
  <div class="chat-layout">
    <div class="session-sidebar">
      <div class="new-chat-btn-wrapper">
        <button class="new-chat-btn" @click="createNewSession">
          <span class="icon">➕</span> 新建对话
        </button>
      </div>

      <div class="session-list">
        <div
          v-for="session in sessions"
          :key="session.id"
          :class="['session-item', { active: currentSessionId === session.id }]"
          @click="editingSessionId !== session.id && switchSession(session.id)"
        >
          <span class="chat-icon">💬</span>

          <!-- Inline edit mode -->
          <template v-if="editingSessionId === session.id">
            <input
              ref="editInputRef"
              v-model="editTitle"
              class="edit-input"
              @keyup.enter="saveEdit(session.id)"
              @keyup.escape="cancelEdit"
              @blur="cancelEdit"
            />
          </template>

          <!-- Normal display mode -->
          <template v-else>
            <span
              class="session-title"
              @click.stop="startEdit(session.id, session.title)"
              title="点击编辑标题"
            >
              {{ session.title }}
            </span>
          </template>

          <!-- Delete button -->
          <button
            v-if="editingSessionId !== session.id"
            class="delete-btn"
            @click.stop="handleDeleteSession(session.id)"
            title="删除对话"
          >
            🗑️
          </button>
        </div>
      </div>
    </div>

    <div class="chat-main">
      <div class="header">
        <div class="title">🌿 本草·循证 AI 助手</div>
        <div class="user-info">
          <span class="username">👤 {{ username }}</span>
        </div>
      </div>

      <div class="messages" ref="messagesRef">
        <div v-if="currentMessages.length === 0" class="empty-state">
          <div class="empty-icon">✨</div>
          <h2>有什么我可以帮你的？</h2>
          <p>试试问我："半夏和乌头能一起吃吗？" 或者 "帮我查一下枸杞的功效"，也可以拍照识别中药材</p>
        </div>

        <div
          v-for="(msg, index) in currentMessages"
          :key="index"
          :class="['message', msg.role]"
        >
          <div class="avatar">
            <span v-if="msg.role === 'user'" style="font-size: 20px">🙂</span>
            <img v-else :src="aiAvatar" alt="小元" class="ai-avatar-img" />
          </div>

          <div class="message-body">
            <!-- Tool call panel for AI messages -->
            <details
              v-if="msg.role === 'ai' && msg.toolCalls && msg.toolCalls.length > 0"
              class="tool-panel gemini-thoughts"
            >
              <summary>🔍 小元的推理过程 ({{ msg.toolCalls.length }} 步)</summary>
              <div class="tool-list">
                <div
                  v-for="call in msg.toolCalls"
                  :key="call.id"
                  class="tool-item thought-item"
                >
                  <span v-if="call.status === 'pending'" class="pending">⏳ 正在查询图谱: {{ call.name }}</span>
                  <span v-else class="done">✓ 查询完成: {{ call.name }}</span>
                </div>
              </div>
            </details>

            <!-- Conflict warnings above content -->
            <ConflictWarningCard
              v-for="(warning, wIdx) in msg.conflictWarnings"
              :key="wIdx"
              :severity="warning.severity"
              :pairs="warning.pairs"
              :reasons="warning.reasons"
            />

            <!-- Herb identification result (MULT-01) -->
            <HerbIdentificationCard
              v-if="msg.herbIdentification"
              :herb-name="msg.herbIdentification.herb_name"
              :confidence="msg.herbIdentification.confidence"
              :properties="msg.herbIdentification.properties"
              :identified="msg.herbIdentification.identified"
              :disclaimer="msg.herbIdentification.disclaimer"
              :image-url="msg.herbIdentification.imageUrl || ''"
            />

            <!-- Tongue diagnosis result (MULT-03) -->
            <TongueDiagnosisCard
              v-if="msg.tongueDiagnosis"
              :features="msg.tongueDiagnosis.features"
              :syndromes="msg.tongueDiagnosis.syndromes"
              :disclaimer="msg.tongueDiagnosis.disclaimer"
            />

            <!-- User message image thumbnail -->
            <img
              v-if="msg.role === 'user' && msg.imageUrl"
              :src="msg.imageUrl"
              class="user-image-thumb"
              alt="上传的图片"
            />

            <!-- Legacy thought panel (for backward compatibility with statuses) -->
            <details
              v-if="msg.role === 'ai' && msg.statuses && msg.statuses.length > 0 && !msg.toolCalls"
              class="gemini-thoughts"
            >
              <summary>
                ✨
                {{
                  msg.content
                    ? "小元的思考过程"
                    : msg.statuses[msg.statuses.length - 1]
                }}
              </summary>
              <div class="thought-list">
                <div
                  v-for="(status, sIdx) in msg.statuses"
                  :key="sIdx"
                  class="thought-item"
                >
                  {{ status }}
                </div>
              </div>
            </details>

            <div
              :class="[
                'content',
                msg.role === 'user' ? 'shadow-bubble' : 'ai-content',
              ]"
            >
              <MarkdownRenderer
                v-if="msg.role === 'ai' && msg.content"
                :content="msg.content"
              />
              <div v-else-if="msg.role === 'user'">{{ msg.content }}</div>

              <div
                v-if="msg.role === 'ai' && !msg.content"
                class="typing-cursor"
              >
                {{
                  msg.toolCalls && msg.toolCalls.length > 0
                    ? "正在查询图谱..."
                    : msg.statuses && msg.statuses.length > 0
                    ? "正在组织语言..."
                    : "正在思考..."
                }}
              </div>
            </div>

            <!-- Source citations after AI answer (STAB-01) -->
            <SourceCitationCard
              v-if="msg.role === 'ai' && msg.sourceCitations && msg.sourceCitations.length > 0"
              :citations="msg.sourceCitations"
            />
          </div>
        </div>
        <div
          class="input-wrapper"
          :class="{ 'drag-over': isDragOver }"
          @dragover.prevent="handleDragOver"
          @dragleave="isDragOver = false"
          @drop.prevent="handleDrop"
        >
          <!-- Image preview overlay -->
          <ImagePreview
            v-if="previewUrl"
            :src="previewUrl"
            :file-name="selectedFile?.name || ''"
            @confirm="handleImageConfirm"
            @cancel="clearFile"
          />

          <ImageUploadButton
            :disabled="isStreaming || isUploading"
            @file-selected="handleFileSelected"
          />
          <input
            v-model="userInput"
            @keyup.enter="sendMessage"
            placeholder="给小元发送消息..."
            :disabled="isStreaming"
          />
          <VoiceRecordButton
            :disabled="isStreaming"
            @transcript="handleVoiceTranscript"
          />
          <button
            @click="sendMessage"
            class="send-btn"
            :disabled="isStreaming || !userInput"
          >
            发送
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, watch } from "vue"
import { storeToRefs } from "pinia"
import { ElMessageBox, ElMessage } from "element-plus"
import { useChatStore } from "../stores/chatStore"
import { useAuthStore } from "../stores/authStore"
import { useSSEStream } from "../composables/useSSEStream"
import { useImageUpload } from "../composables/useImageUpload"
import MarkdownRenderer from "../components/MarkdownRenderer.vue"
import ConflictWarningCard from "../components/ConflictWarningCard.vue"
import SourceCitationCard from "../components/SourceCitationCard.vue"
import VoiceRecordButton from "../components/VoiceRecordButton.vue"
import ImageUploadButton from "../components/ImageUploadButton.vue"
import ImagePreview from "../components/ImagePreview.vue"
import HerbIdentificationCard from "../components/HerbIdentificationCard.vue"
import TongueDiagnosisCard from "../components/TongueDiagnosisCard.vue"
import aiAvatar from "../assets/xiaoyuan.svg"

const chatStore = useChatStore()
const authStore = useAuthStore()
const { sessions, currentSessionId, currentMessages, isStreaming, activeToolCalls, activeConflictWarnings, activeCitations, activeHerbIdentification, activeTongueDiagnosis } = storeToRefs(chatStore)
const { username } = storeToRefs(authStore)

const userInput = ref("")
const messagesRef = ref<HTMLElement | null>(null)
const { content: streamContent, streamChat } = useSSEStream()
const { selectedFile, previewUrl, isUploading, error: imageError, selectFile, clearFile, getBase64 } = useImageUpload()
const isDragOver = ref(false)

// Inline edit state for session rename
const editingSessionId = ref<string | null>(null)
const editTitle = ref("")
const editInputRef = ref<HTMLInputElement | null>(null)

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTo({
        top: messagesRef.value.scrollHeight,
        behavior: "smooth",
      })
    }
  })
}

const createNewSession = () => {
  chatStore.createSession()
  scrollToBottom()
}

const switchSession = (sessionId: string) => {
  chatStore.switchSession(sessionId)
  scrollToBottom()
}

// --- Multimodal handlers ---

function handleFileSelected(file: File) {
  const valid = selectFile(file)
  if (!valid && imageError.value) {
    ElMessage.error(imageError.value)
  }
}

async function handleImageConfirm() {
  if (!selectedFile.value) return
  const reqSessionId = currentSessionId.value
  const imagePreviewUrl = previewUrl.value

  // Add user message with image thumbnail
  chatStore.addMessage(reqSessionId, {
    role: "user",
    content: "识别此药材",
    imageUrl: imagePreviewUrl,
    statuses: [],
    toolCalls: [],
    conflictWarnings: [],
  })

  // Add AI placeholder message
  chatStore.addMessage(reqSessionId, {
    role: "ai",
    content: "",
    toolCalls: [],
    conflictWarnings: [],
    statuses: ["正在识别图片..."],
  })

  scrollToBottom()
  isUploading.value = true

  try {
    const formData = new FormData()
    formData.append("image", selectedFile.value)

    const token = localStorage.getItem("token")
    const response = await fetch("/api/multimodal/identify-herb", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    })

    if (!response.ok) {
      throw new Error("图片识别失败，请确认图片清晰且为中药材照片后重试")
    }

    const result = await response.json()
    const messages = chatStore.messages[reqSessionId]
    if (messages) {
      const lastIdx = messages.length - 1
      messages[lastIdx].herbIdentification = {
        ...result,
        imageUrl: imagePreviewUrl,
      }
      messages[lastIdx].content = result.identified
        ? `识别到药材：${result.herb_name}`
        : "未能识别药材"
      messages[lastIdx].statuses = []
    }
  } catch (err) {
    const messages = chatStore.messages[reqSessionId]
    if (messages) {
      const lastIdx = messages.length - 1
      messages[lastIdx].content = err instanceof Error
        ? err.message
        : "图片识别失败，请确认图片清晰且为中药材照片后重试"
      messages[lastIdx].statuses = []
    }
  } finally {
    isUploading.value = false
    clearFile()
    scrollToBottom()
  }
}

function handleVoiceTranscript(text: string) {
  userInput.value = text
}

function handleDragOver(e: DragEvent) {
  e.preventDefault()
  isDragOver.value = true
}

function handleDrop(e: DragEvent) {
  e.preventDefault()
  isDragOver.value = false
  const files = e.dataTransfer?.files
  if (files && files.length > 0) {
    handleFileSelected(files[0])
  }
}

const sendMessage = async () => {
  if (!userInput.value.trim()) return
  const question = userInput.value
  const reqSessionId = currentSessionId.value

  // Add user message via store action
  chatStore.addMessage(reqSessionId, {
    role: "user",
    content: question,
    statuses: [],
    toolCalls: [],
    conflictWarnings: []
  })

  // Add AI placeholder message
  chatStore.addMessage(reqSessionId, {
    role: "ai",
    content: "",
    toolCalls: [],
    conflictWarnings: [],
    statuses: []
  })

  userInput.value = ""
  scrollToBottom()

  try {
    // Watch streamContent for real-time updates during streaming
    const stopWatch = watch(streamContent, (newVal) => {
      const msgs = chatStore.messages[reqSessionId]
      if (msgs) {
        const lastIdx = msgs.length - 1
        msgs[lastIdx].content = newVal
        msgs[lastIdx].toolCalls = [...activeToolCalls.value]
        msgs[lastIdx].conflictWarnings = [...activeConflictWarnings.value]
        msgs[lastIdx].sourceCitations = [...activeCitations.value]
        msgs[lastIdx].herbIdentification = activeHerbIdentification.value || undefined
        msgs[lastIdx].tongueDiagnosis = activeTongueDiagnosis.value || undefined
      }
      scrollToBottom()
    })

    await streamChat(question, reqSessionId)
    stopWatch()

    // Final sync after stream completes
    const messages = chatStore.messages[reqSessionId]
    if (messages) {
      const lastIdx = messages.length - 1
      messages[lastIdx].content = streamContent.value
      messages[lastIdx].toolCalls = [...activeToolCalls.value]
      messages[lastIdx].conflictWarnings = [...activeConflictWarnings.value]
      messages[lastIdx].sourceCitations = [...activeCitations.value]
      messages[lastIdx].herbIdentification = activeHerbIdentification.value || undefined
      messages[lastIdx].tongueDiagnosis = activeTongueDiagnosis.value || undefined
    }
  } catch (error) {
    const messages = chatStore.messages[reqSessionId]
    if (messages) {
      const lastIdx = messages.length - 1
      messages[lastIdx].content = "系统开小差了，请检查后端服务。"
    }
  }

  scrollToBottom()
}

const startEdit = (sessionId: string, currentTitle: string) => {
  editingSessionId.value = sessionId
  editTitle.value = currentTitle.replace("...", "").trim()
  nextTick(() => {
    editInputRef.value?.focus()
  })
}

const saveEdit = async (sessionId: string) => {
  if (!editTitle.value.trim()) return
  try {
    await chatStore.renameSession(sessionId, editTitle.value.trim())
  } catch (error) {
    console.error("Rename failed:", error)
  }
  editingSessionId.value = null
}

const cancelEdit = () => {
  editingSessionId.value = null
}

const handleDeleteSession = async (sessionId: string) => {
  try {
    await ElMessageBox.confirm(
      "删除后无法恢复，对话记录将永久清除。",
      "确定删除此对话？",
      {
        confirmButtonText: "确定删除",
        cancelButtonText: "取消",
        type: "warning",
      }
    )

    // User confirmed - call store action
    await chatStore.deleteSession(sessionId)
    ElMessage.success("对话已删除")
  } catch {
    // User cancelled or closed
    ElMessage.info("已取消删除")
  }
}

onMounted(async () => {
  await chatStore.loadSessions()
  if (sessions.value.length > 0) {
    chatStore.switchSession(sessions.value[0].id)
  } else {
    createNewSession()
  }
})
</script>

<style scoped>
.chat-layout {
  display: flex;
  height: 100vh;
  width: 100%;
  background-color: #ffffff;
  overflow: hidden;
}
.session-sidebar {
  width: 260px;
  background-color: #f8fafc;
  border-right: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
}
.new-chat-btn-wrapper {
  padding: 20px 16px;
}
.new-chat-btn {
  width: 100%;
  padding: 12px;
  background-color: #3b82f6;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.2s;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2);
}
.new-chat-btn:hover {
  background-color: #2563eb;
  transform: translateY(-1px);
}
.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 12px 20px 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.session-item {
  padding: 12px 14px;
  border-radius: 8px;
  color: #475569;
  font-size: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 10px;
  transition: all 0.2s;
}
.session-item:hover {
  background-color: #e2e8f0;
}
.session-item.active {
  background-color: #e0e7ff;
  color: #1e40af;
  font-weight: 600;
}
.chat-icon {
  font-size: 14px;
  opacity: 0.7;
}
.session-title {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
  cursor: text;
}
.edit-input {
  flex: 1;
  border: 1px solid #3b82f6;
  border-radius: 4px;
  padding: 4px 8px;
  font-size: 14px;
  background: white;
  outline: none;
}
.delete-btn {
  opacity: 0;
  transition: opacity 0.2s;
  border: none;
  background: none;
  cursor: pointer;
  font-size: 14px;
  padding: 4px;
}
.session-item:hover .delete-btn {
  opacity: 0.6;
}
.delete-btn:hover {
  opacity: 1;
}
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background-color: #ffffff;
  color: #334155;
  position: relative;
}
.header {
  padding: 0 25px;
  height: 65px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(255, 255, 255, 0.9);
  border-bottom: 1px solid #f1f5f9;
  z-index: 10;
}
.title {
  font-weight: 600;
  font-size: 16px;
  color: #1e293b;
}
.username {
  color: #475569;
  font-weight: 500;
  font-size: 14px;
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 25px 25px 120px 25px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.empty-state {
  margin: auto;
  text-align: center;
  color: #64748b;
  transform: translateY(-20px);
}
.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}
.empty-state h2 {
  color: #1e293b;
  margin-bottom: 12px;
  font-weight: 600;
}

/* Message layout control */
.message {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  margin: 0 auto;
  width: 100%;
  max-width: 800px;
}
.message.user {
  flex-direction: row-reverse;
}

/* Message-body: content area stacked vertically */
.message-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
  min-width: 0;
}
.message.user .message-body {
  align-items: flex-end;
}
.avatar {
  font-size: 20px;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f8fafc;
  border-radius: 50%;
  flex-shrink: 0;
  border: 1px solid #e2e8f0;
  overflow: hidden;
}
.ai-avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  image-rendering: pixelated;
}

/* User bubble style */
.shadow-bubble {
  padding: 12px 18px;
  border-radius: 12px;
  font-size: 15px;
  line-height: 1.6;
  max-width: 80%;
  word-break: break-word;
  background: #3b82f6;
  color: #ffffff;
  border-top-right-radius: 2px;
}

/* AI content style */
.ai-content {
  font-size: 15px;
  line-height: 1.7;
  color: #334155;
  width: 100%;
  overflow-x: auto;
  padding-top: 4px;
}
:deep(.ai-content > *:first-child) {
  margin-top: 0 !important;
}
:deep(.ai-content > *:last-child) {
  margin-bottom: 0 !important;
}
:deep(.ai-content p) {
  color: #334155 !important;
  margin-bottom: 8px;
}

/* Collapsible panel for thoughts and tool calls */
.gemini-thoughts {
  width: fit-content;
  background: #f8fafc;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  overflow: hidden;
  transition: all 0.3s ease;
}
.gemini-thoughts summary {
  font-size: 13px;
  color: #64748b;
  font-weight: 500;
  padding: 6px 12px;
  cursor: pointer;
  user-select: none;
  list-style: none;
  display: flex;
  align-items: center;
}
.gemini-thoughts summary::-webkit-details-marker {
  display: none;
}
/* Custom fold arrow */
.gemini-thoughts summary::after {
  content: "▼";
  font-size: 10px;
  margin-left: 8px;
  transform: rotate(-90deg);
  transition: transform 0.2s;
}
.gemini-thoughts[open] summary::after {
  transform: rotate(0deg);
}
.thought-list,
.tool-list {
  padding: 8px 12px 12px 12px;
  border-top: 1px dashed #e2e8f0;
  background: #f1f5f9;
}
.thought-item,
.tool-item {
  font-size: 12.5px;
  color: #475569;
  font-family: monospace;
  margin-bottom: 6px;
  animation: fadeIn 0.3s ease-in;
}
.thought-item:last-child,
.tool-item:last-child {
  margin-bottom: 0;
}
.pending {
  color: #3b82f6;
}
.done {
  color: #10a37f;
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

/* Typing cursor animation */
.typing-cursor {
  font-size: 14px;
  color: #94a3b8;
  font-style: italic;
  animation: pulse 1.5s infinite;
  padding-top: 4px;
}
@keyframes pulse {
  0%,
  100% {
    opacity: 0.5;
  }
  50% {
    opacity: 1;
  }
}

/* Bottom input area */
.input-area {
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  padding: 24px 0 32px 0;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0) 0%, #ffffff 30%);
  display: flex;
  justify-content: center;
}
.input-wrapper {
  width: 100%;
  max-width: 800px;
  display: flex;
  gap: 12px;
  padding: 0 24px;
}
input {
  flex: 1;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  padding: 16px 20px;
  color: #1e293b;
  border-radius: 16px;
  outline: none;
  font-size: 15px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
  transition: all 0.3s;
}
input:focus {
  border-color: #3b82f6;
  box-shadow: 0 4px 20px rgba(59, 130, 246, 0.15);
}
.send-btn {
  padding: 0 28px;
  background: #3b82f6;
  color: white;
  border-radius: 16px;
  border: none;
  cursor: pointer;
  font-weight: bold;
  font-size: 15px;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2);
}
.send-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
  box-shadow: none;
}

/* Drag-and-drop highlight */
.input-wrapper.drag-over {
  border: 2px dashed #3b82f6;
  background: rgba(59, 130, 246, 0.02);
}

/* User image thumbnail in message */
.user-image-thumb {
  max-width: 120px;
  border-radius: 8px;
  margin-bottom: 4px;
}

/* Input wrapper needs relative positioning for ImagePreview overlay */
.input-wrapper {
  position: relative;
}
</style>