<template>
  <div class="chat-layout">
    <div class="session-sidebar">
      <div class="new-chat-btn-wrapper">
        <button class="new-chat-btn" @click="createNewSession">
          <Plus :size="14" /> 新建对话
        </button>
      </div>

      <div class="session-list">
        <div
          v-for="session in sessions"
          :key="session.id"
          :class="['session-item', { active: currentSessionId === session.id }]"
          @click="editingSessionId !== session.id && switchSession(session.id)"
        >
          <MessageSquare :size="14" class="chat-icon" />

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
            <Trash2 :size="14" />
          </button>
        </div>
      </div>
    </div>

    <div class="chat-main">
      <div class="header">
        <div class="title"><Leaf :size="16" class="title-icon" /> 本草·循证 AI 助手</div>
        <div class="user-info">
          <span class="username"><User :size="14" /> {{ username }}</span>
        </div>
      </div>

      <div class="messages" ref="messagesRef">
        <div v-if="currentMessages.length === 0" class="empty-state">
          <div class="empty-icon"><Sparkles :size="40" /></div>
          <h2>有什么我可以帮你的？</h2>
          <p>试试问我："半夏和乌头能一起吃吗？" 或者 "帮我查一下枸杞的功效"，也可以拍照识别中药材</p>
        </div>

        <div
          v-for="(msg, index) in currentMessages"
          :key="index"
          :class="['message', msg.role]"
        >
          <div class="avatar">
            <span v-if="msg.role === 'user'" class="user-avatar-icon"><User :size="18" /></span>
            <img v-else :src="aiAvatar" alt="小元" class="ai-avatar-img" />
          </div>

          <div class="message-body">
            <!-- Tool call panel for AI messages -->
            <details
              v-if="msg.role === 'ai' && msg.toolCalls && msg.toolCalls.length > 0"
              class="tool-panel gemini-thoughts"
            >
              <summary><Search :size="13" class="summary-icon" /> 小元的推理过程 ({{ msg.toolCalls.length }} 步)</summary>
              <div class="tool-list">
                <div
                  v-for="call in msg.toolCalls"
                  :key="call.id"
                  class="tool-item thought-item"
                >
                  <span v-if="call.status === 'pending'" class="pending"><Loader :size="12" class="spin" /> 正在查询图谱: {{ call.name }}</span>
                  <span v-else class="done"><Check :size="12" /> 查询完成: {{ call.name }}</span>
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
                <Sparkles :size="13" class="summary-icon" />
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
            <Send :size="16" />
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
import { Plus, MessageSquare, Trash2, Leaf, User, Sparkles, Search, Loader, Check, Send } from "lucide-vue-next"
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
  background-color: var(--bg-card);
  overflow: hidden;
}

/* Session Sidebar */
.session-sidebar {
  width: 240px;
  background-color: var(--bg-page);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
}

.new-chat-btn-wrapper {
  padding: 16px 12px;
}

.new-chat-btn {
  width: 100%;
  padding: 10px;
  background-color: var(--brand);
  color: #ffffff;
  border: none;
  border-radius: var(--radius);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  transition: all var(--transition);
}

.new-chat-btn:hover {
  background-color: var(--brand-hover);
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px 16px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.session-item {
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  transition: all var(--transition);
}

.session-item:hover {
  background-color: var(--gray-200);
}

.session-item.active {
  background-color: var(--brand-bg);
  color: var(--brand);
  font-weight: 600;
}

.chat-icon {
  color: var(--text-muted);
  flex-shrink: 0;
}

.session-item.active .chat-icon {
  color: var(--brand);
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
  border: 1px solid var(--accent);
  border-radius: 4px;
  padding: 4px 8px;
  font-size: 13px;
  background: white;
  outline: none;
}

.delete-btn {
  opacity: 0;
  transition: opacity var(--transition);
  border: none;
  background: none;
  cursor: pointer;
  font-size: 13px;
  padding: 4px;
}

.session-item:hover .delete-btn {
  opacity: 0.5;
}

.delete-btn:hover {
  opacity: 1;
}

/* Chat Main */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background-color: var(--bg-card);
  color: var(--text-primary);
  position: relative;
}

.header {
  padding: 0 24px;
  height: var(--header-height);
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: var(--bg-card);
  border-bottom: 1px solid var(--gray-100);
  z-index: 10;
}

.title {
  font-weight: 600;
  font-size: 15px;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 8px;
}

.title-icon {
  color: var(--brand);
}

.username {
  color: var(--text-muted);
  font-weight: 500;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 24px 120px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.empty-state {
  margin: auto;
  text-align: center;
  color: var(--text-muted);
  transform: translateY(-20px);
}

.empty-icon {
  color: var(--brand);
  margin-bottom: 16px;
}

.user-avatar-icon {
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
}

.summary-icon {
  margin-right: 4px;
  vertical-align: middle;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  100% { transform: rotate(360deg); }
}

.empty-state h2 {
  color: var(--text-primary);
  margin-bottom: 8px;
  font-weight: 600;
  font-size: 20px;
}

.empty-state p {
  max-width: 400px;
  line-height: 1.6;
  font-size: 14px;
}

/* Message layout */
.message {
  display: flex;
  gap: 14px;
  align-items: flex-start;
  margin: 0 auto;
  width: 100%;
  max-width: 760px;
}

.message.user {
  flex-direction: row-reverse;
}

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
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--gray-50);
  border-radius: 50%;
  flex-shrink: 0;
  border: 1px solid var(--border);
  overflow: hidden;
}

.ai-avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

/* User bubble */
.shadow-bubble {
  padding: 10px 16px;
  border-radius: var(--radius-lg);
  font-size: 14px;
  line-height: 1.6;
  max-width: 80%;
  word-break: break-word;
  background: var(--accent);
  color: #ffffff;
  border-top-right-radius: 4px;
}

/* AI content */
.ai-content {
  font-size: 14px;
  line-height: 1.7;
  color: var(--text-primary);
  width: 100%;
  overflow-x: auto;
  padding-top: 2px;
}

:deep(.ai-content > *:first-child) {
  margin-top: 0 !important;
}

:deep(.ai-content > *:last-child) {
  margin-bottom: 0 !important;
}

:deep(.ai-content p) {
  color: var(--text-primary) !important;
  margin-bottom: 8px;
}

/* Tool calls / thoughts panel */
.gemini-thoughts {
  width: fit-content;
  background: var(--gray-50);
  border-radius: var(--radius);
  border: 1px solid var(--border);
  overflow: hidden;
  transition: all var(--transition-slow);
}

.gemini-thoughts summary {
  font-size: 12px;
  color: var(--text-muted);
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

.gemini-thoughts summary::after {
  content: "▼";
  font-size: 9px;
  margin-left: 6px;
  transform: rotate(-90deg);
  transition: transform var(--transition);
}

.gemini-thoughts[open] summary::after {
  transform: rotate(0deg);
}

.thought-list,
.tool-list {
  padding: 8px 12px 10px;
  border-top: 1px dashed var(--border);
  background: var(--gray-100);
}

.thought-item,
.tool-item {
  font-size: 12px;
  color: var(--text-secondary);
  font-family: 'SF Mono', 'Fira Code', monospace;
  margin-bottom: 4px;
  animation: fadeIn 0.3s ease-in;
}

.thought-item:last-child,
.tool-item:last-child {
  margin-bottom: 0;
}

.pending {
  color: var(--accent);
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.done {
  color: var(--brand);
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(4px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Typing animation */
.typing-cursor {
  font-size: 13px;
  color: var(--text-muted);
  font-style: italic;
  animation: pulse 1.5s infinite;
  padding-top: 4px;
}

@keyframes pulse {
  0%, 100% { opacity: 0.4; }
  50% { opacity: 1; }
}

/* Input area */
.input-area {
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  padding: 20px 0 28px;
  background: linear-gradient(180deg, transparent 0%, var(--bg-card) 40%);
  display: flex;
  justify-content: center;
}

.input-wrapper {
  width: 100%;
  max-width: 760px;
  display: flex;
  gap: 10px;
  padding: 0 24px;
  position: relative;
}

input {
  flex: 1;
  background: var(--bg-card);
  border: 1px solid var(--border);
  padding: 12px 16px;
  color: var(--text-primary);
  border-radius: var(--radius-lg);
  outline: none;
  font-size: 14px;
  box-shadow: var(--shadow);
  transition: all var(--transition);
}

input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.send-btn {
  padding: 0 16px;
  background: var(--brand);
  color: white;
  border-radius: var(--radius-lg);
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--transition);
}

.send-btn:hover:not(:disabled) {
  background: var(--brand-hover);
}

.send-btn:disabled {
  background: var(--gray-300);
  cursor: not-allowed;
}

/* Drag-and-drop */
.input-wrapper.drag-over {
  border: 2px dashed var(--accent);
  background: var(--accent-bg);
  border-radius: var(--radius-lg);
}

/* User image thumbnail */
.user-image-thumb {
  max-width: 120px;
  border-radius: var(--radius);
  margin-bottom: 4px;
}
</style>