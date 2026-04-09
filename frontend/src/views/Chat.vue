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
          @click="switchSession(session.id)"
        >
          <span class="chat-icon">💬</span>
          <span class="session-title">{{ session.title }}</span>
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
        <div v-if="chatHistory.length === 0" class="empty-state">
          <div class="empty-icon">✨</div>
          <h2>有什么我可以帮你的？</h2>
          <p>试试问我：“半夏和乌头能一起吃吗？” 或者 “帮我查一下枸杞的功效”</p>
        </div>

        <div
          v-for="(msg, index) in chatHistory"
          :key="index"
          :class="['message', msg.role]"
        >
          <div class="avatar">
            <span v-if="msg.role === 'user'" style="font-size: 20px">🙂</span>
            <img v-else :src="aiAvatar" alt="小元" class="ai-avatar-img" />
          </div>

          <div class="message-body">
            <details
              v-if="
                msg.role === 'ai' && msg.statuses && msg.statuses.length > 0
              "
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
              <div v-if="msg.role === 'user' && msg.imageUrls && msg.imageUrls.length" class="msg-images">
                <img v-for="(imgUrl, iIdx) in msg.imageUrls" :key="iIdx" :src="imgUrl" class="msg-image-thumb" />
              </div>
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
                  msg.statuses && msg.statuses.length > 0
                    ? "正在组织语言..."
                    : "正在思考..."
                }}
              </div>
            </div>

            <InlineGraph
              v-if="msg.role === 'ai' && msg.graphData"
              :graphData="msg.graphData"
            />

            <div v-if="msg.role === 'ai' && msg.alternatives" class="alternatives-card">
              <div class="alt-header">💊 平替药推荐</div>
              <div v-for="(drugs, entity) in msg.alternatives" :key="entity" class="alt-group">
                <div class="alt-entity">{{ entity }} 的相似药品：</div>
                <div v-for="drug in drugs" :key="drug.name" class="alt-item" @click="$router.push('/drugs?keyword=' + drug.name)">
                  <span class="alt-name">{{ drug.name }}</span>
                  <span class="alt-sim">相似度 {{ drug.similarity }}%</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="input-area">
        <div v-if="tongueResult" class="tongue-result-bar">
          <span>📋 已附带舌诊结果</span>
          <button class="tongue-clear-btn" @click="tongueResult = ''">✕</button>
        </div>
        <div class="input-box">
          <div v-if="pendingImages.length" class="image-preview-list">
            <div v-for="(img, idx) in pendingImages" :key="idx" class="image-preview-item">
              <img :src="img.url" class="preview-thumb" />
              <button class="preview-remove" @click="removePendingImage(idx)">✕</button>
            </div>
          </div>
          <textarea
            v-model="userInput"
            @keydown.enter.exact.prevent="sendMessage"
            placeholder="给小元发送消息..."
            :disabled="loadingSessions.has(currentSessionId)"
            rows="1"
            ref="textareaRef"
            @input="autoResize"
          ></textarea>
          <div class="input-toolbar">
            <div class="toolbar-left">
              <button class="tool-btn" @click="$refs.tongueInput.click()" title="上传图片">📷</button>
              <input
                ref="tongueInput"
                type="file"
                accept="image/*"
                multiple
                style="display: none"
                @change="handleImageSelect"
              />
              <button class="tool-btn" :class="{ recording: isRecording }" @click="toggleRecording" title="语音输入">
                {{ isRecording ? '⏹️' : '🎙️' }}
              </button>
              <span v-if="isRecording" class="recording-timer">{{ recordingTime }}s 录音中...</span>
            </div>
            <button
              @click="sendMessage"
              class="send-btn"
              :disabled="loadingSessions.has(currentSessionId) || (!userInput && !pendingImages.length)"
            >
              ➤
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, computed } from "vue";
import { chatApi } from "../api/chat";
import { tongueApi } from "../api/tongue";
import { speechApi } from "../api/speech";
import MarkdownRenderer from "../components/MarkdownRenderer.vue";
import InlineGraph from "../components/InlineGraph.vue";
import aiAvatar from "../assets/xiaoyuan.svg";

const username = ref(localStorage.getItem("username") || "PlumYu");
const userInput = ref("");
const messagesRef = ref(null);
const sessions = ref([]);
const currentSessionId = ref("");
const chatData = ref({}); // 💡 新增：字典结构存所有会话
const loadingSessions = ref(new Set()); // 💡 新增：锁定正在生成的会话
const tongueResult = ref(""); // 舌诊分析结果
const isRecording = ref(false);
const recordingTime = ref(0);
const pendingImages = ref([]);
const textareaRef = ref(null);
let mediaRecorder = null;
let audioChunks = [];
let recordingTimer = null;
// 💡 新增：动态计算当前该显示的聊天记录
const chatHistory = computed(
  () => chatData.value[currentSessionId.value] || [],
);

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTo({
        top: messagesRef.value.scrollHeight,
        behavior: "smooth",
      });
    }
  });
};

const generateSessionId = () =>
  "sess_" + Math.random().toString(36).substr(2, 9);

const createNewSession = () => {
  const newId = generateSessionId();
  currentSessionId.value = newId;
  chatData.value[newId] = [];
  sessions.value.unshift({ id: newId, title: "新对话..." });
};

const switchSession = async (sessionId) => {
  if (currentSessionId.value === sessionId) return;
  currentSessionId.value = sessionId;

  // 💡 只有当这个会话在内存里没数据时，才去后端拉取（切走不打断的核心）
  if (!chatData.value[sessionId] || chatData.value[sessionId].length === 0) {
    try {
      const res = await chatApi.getHistory(sessionId);
      // 给历史记录补上 statuses 字段防报错
      chatData.value[sessionId] = res.map((m) => ({ ...m, statuses: [], graphData: null }));
      scrollToBottom();
    } catch (error) {
      console.warn("历史记录拉取失败");
    }
  } else {
    scrollToBottom();
  }
};

const toggleRecording = async () => {
  if (isRecording.value) {
    isRecording.value = false;
    clearInterval(recordingTimer);
    recordingTime.value = 0;
    if (mediaRecorder && mediaRecorder.state !== "inactive") {
      mediaRecorder.stop();
    }
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunks = [];
    mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) audioChunks.push(e.data);
    };
    mediaRecorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(audioChunks, { type: "audio/webm" });
      try {
        const res = await speechApi.recognize(blob);
        if (res.success && res.text) {
          userInput.value += res.text;
        }
      } catch {
        console.error("语音识别请求失败");
      }
    };
    mediaRecorder.start();
    isRecording.value = true;
    recordingTime.value = 0;
    recordingTimer = setInterval(() => {
      recordingTime.value++;
    }, 1000);
  } catch {
    console.error("无法获取麦克风权限");
  }
};

const handleImageSelect = (e) => {
  const files = Array.from(e.target.files);
  if (!files.length) return;
  e.target.value = "";
  for (const file of files) {
    if (file.size > 10 * 1024 * 1024) {
      chatData.value[currentSessionId.value]?.push({
        role: "ai", content: `❌ 图片 ${file.name} 大小超过 10MB，已跳过`, statuses: [], graphData: null,
      });
      continue;
    }
    if (pendingImages.value.length >= 5) {
      chatData.value[currentSessionId.value]?.push({
        role: "ai", content: "❌ 最多同时上传 5 张图片", statuses: [], graphData: null,
      });
      break;
    }
    pendingImages.value.push({ file, url: URL.createObjectURL(file) });
  }
};

const removePendingImage = (idx) => {
  const removed = pendingImages.value.splice(idx, 1);
  if (removed[0]?.url) URL.revokeObjectURL(removed[0].url);
};

const clearAllPendingImages = () => {
  pendingImages.value.forEach((img) => URL.revokeObjectURL(img.url));
  pendingImages.value = [];
};

const autoResize = () => {
  const el = textareaRef.value;
  if (!el) return;
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 120) + "px";
};

const fileToBase64 = (file) => new Promise((resolve) => {
  const reader = new FileReader();
  reader.onload = () => resolve(reader.result);
  reader.readAsDataURL(file);
});

const sendMessage = async () => {
  const hasText = userInput.value.trim();
  const hasImages = pendingImages.value.length > 0;
  if (!hasText && !hasImages) return;

  const reqSessionId = currentSessionId.value;
  if (!chatData.value[reqSessionId]) chatData.value[reqSessionId] = [];

  // 收集图片 base64 用于聊天记录展示
  let imageUrls = [];
  let imageFiles = [];
  if (hasImages) {
    imageFiles = pendingImages.value.map((img) => img.file);
    imageUrls = await Promise.all(imageFiles.map(fileToBase64));
    clearAllPendingImages();
  }

  // 用户消息：包含图片缩略图 + 文字
  const userContent = hasText ? userInput.value : "📷 图片分析";
  chatData.value[reqSessionId].push({
    role: "user",
    content: userContent,
    imageUrls: imageUrls.length ? imageUrls : undefined,
    statuses: [],
  });
  scrollToBottom();

  // 如果有图片，先逐张调 Qwen-VL 识别
  let imageAnalysisResults = [];
  if (imageFiles.length) {
    const aiIdx = chatData.value[reqSessionId].push({
      role: "ai", content: "", statuses: ["正在调用 Qwen-VL 视觉模型识别图片..."], graphData: null,
    }) - 1;
    loadingSessions.value.add(reqSessionId);
    scrollToBottom();

    for (const file of imageFiles) {
      try {
        const res = await tongueApi.analyze(file);
        if (res.success) {
          const isTongue = /舌色|苔质|舌形|润燥|舌象/.test(res.analysis);
          if (isTongue) {
            tongueResult.value = res.analysis;
            imageAnalysisResults.push("[舌诊] " + res.analysis);
          } else {
            imageAnalysisResults.push(res.analysis);
          }
        } else {
          imageAnalysisResults.push("识别失败: " + res.analysis);
        }
      } catch {
        imageAnalysisResults.push("图片分析失败，请检查网络连接");
      }
    }

    // 展示图片识别结果
    const allAnalysis = imageAnalysisResults.join("\n\n---\n\n");
    const hasTongue = imageAnalysisResults.some((r) => r.startsWith("[舌诊]"));
    if (!hasText) {
      // 仅图片无文字
      if (hasTongue) {
        chatData.value[reqSessionId][aiIdx].content =
          "📋 **舌诊分析结果**\n\n" + allAnalysis.replace(/\[舌诊\] /g, "") + "\n\n> 该结果已自动附带到下次问诊中";
        loadingSessions.value.delete(reqSessionId);
        scrollToBottom();
        return;
      }
      // 非舌头图片：展示结果后自动传给 Agent
      chatData.value[reqSessionId][aiIdx].content =
        "📋 **图片识别结果**\n\n" + allAnalysis + "\n\n> 正在为您进一步分析...";
      loadingSessions.value.delete(reqSessionId);
      scrollToBottom();
      // 把识别结果作为问题发给 Agent
      userInput.value = "根据以下图片识别结果，给出中医相关建议：\n" + allAnalysis;
      await sendMessage();
      return;
    }

    // 有图片也有文字：展示识别结果，继续用文字+识别结果一起发给 Agent
    chatData.value[reqSessionId][aiIdx].content =
      "📋 **图片识别结果**\n\n" + allAnalysis.replace(/\[舌诊\] /g, "");
    loadingSessions.value.delete(reqSessionId);
    scrollToBottom();
  }

  // 文字消息发送（合并图片识别结果）
  let question = userInput.value;
  if (imageAnalysisResults.length) {
    const cleanResults = imageAnalysisResults.map((r) => r.replace(/^\[舌诊\] /, "")).join("\n");
    question = question + "\n\n[附带图片识别结果]\n" + cleanResults;
  }

  const aiMsgIndex =
    chatData.value[reqSessionId].push({
      role: "ai",
      content: "",
      statuses: [],
      graphData: null,
      alternatives: null,
    }) - 1;

  userInput.value = "";
  // 🚨 3. 给当前房间独立上锁，不再使用全局的 loading.value
  loadingSessions.value.add(reqSessionId);
  scrollToBottom();

  try {
    const token = localStorage.getItem("token");

    // 🚨 4. 彻底移除了 signal: currentAbortController.signal，让请求在后台一直飞！
    let streamUrl = `/api/chat/stream?question=${encodeURIComponent(question)}&session_id=${reqSessionId}`;
    if (tongueResult.value) {
      streamUrl += `&tongue_analysis=${encodeURIComponent(tongueResult.value)}`;
      tongueResult.value = "";
    }
    const response = await fetch(
      streamUrl,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      },
    );

    if (!response.ok) throw new Error("网络响应异常");

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = ""; // 🚨 修复 1：专门对付网络切断的半截数据包

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      // { stream: true } 保证中文字符如果被劈成两半，也不会乱码
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");

      // 🚨 修复 2：把最后一行弹出来留在 buffer 里！因为它极有可能是被网络砍断的半截 JSON
      buffer = lines.pop();

      for (const line of lines) {
        if (line.trim().startsWith("data: ")) {
          const content = line.trim().substring(6).trim();
          if (content === "[DONE]") break;

          try {
            const parsed = JSON.parse(content);

            if (parsed.type === "status") {
              chatData.value[reqSessionId][aiMsgIndex].statuses.push(
                parsed.msg,
              );
            } else if (parsed.type === "graph") {
              chatData.value[reqSessionId][aiMsgIndex].graphData = parsed.data;
            } else if (parsed.type === "alternatives") {
              chatData.value[reqSessionId][aiMsgIndex].alternatives = parsed.data;
            } else if (parsed.type === "content") {
              chatData.value[reqSessionId][aiMsgIndex].content += parsed.delta;
            } else if (parsed.delta) {
              chatData.value[reqSessionId][aiMsgIndex].content += parsed.delta;
            }

            if (currentSessionId.value === reqSessionId) {
              scrollToBottom();
            }
          } catch (e) {
            console.error("流式解析出错:", content, e);
          }
        }
      }
    }
  } catch (error) {
    // 🚨 7. 异常处理：因为去掉了主动掐断，这里直接报后端错误即可
    chatData.value[reqSessionId][aiMsgIndex].content =
      "❌ 系统开小差了，请检查后端服务。";
  } finally {
    // 🚨 8. 任务结束，解除当前房间的锁
    loadingSessions.value.delete(reqSessionId);
    if (currentSessionId.value === reqSessionId) {
      scrollToBottom();
    }
  }
};

onMounted(async () => {
  try {
    const res = await chatApi.getSessions();
    if (res && res.length > 0) {
      sessions.value = res;
      switchSession(res[0].id);
    } else {
      createNewSession();
    }
  } catch (error) {
    createNewSession();
  }
});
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
  background-color: var(--bg-color);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
}
.new-chat-btn-wrapper {
  padding: 20px 16px;
}
.new-chat-btn {
  width: 100%;
  padding: 12px;
  background-color: var(--primary-color);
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
  box-shadow: 0 4px 12px rgba(139, 69, 19, 0.2);
}
.new-chat-btn:hover {
  background-color: var(--primary-hover);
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
  color: var(--text-secondary);
  font-size: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 10px;
  transition: all 0.2s;
}
.session-item:hover {
  background-color: var(--border-color);
}
.session-item.active {
  background-color: #e0e7ff;
  color: var(--primary-hover);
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
}
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background-color: #ffffff;
  color: var(--text-main);
  position: relative;
}
.header {
  padding: 0 25px;
  height: 65px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(255, 255, 255, 0.9);
  border-bottom: 1px solid var(--border-light);
  z-index: 10;
}
.title {
  font-weight: 600;
  font-size: 16px;
  color: var(--text-main);
}
.username {
  color: var(--text-secondary);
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
  color: var(--text-light);
  transform: translateY(-20px);
}
.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}
.empty-state h2 {
  color: var(--text-main);
  margin-bottom: 12px;
  font-weight: 600;
}

/* 🚨 消息布局控制 */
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

/* 🚨 新增：右侧内容区，让思维链和正文上下排列 */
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
  background: var(--bg-color);
  border-radius: 50%;
  flex-shrink: 0;
  border: 1px solid var(--border-color);
  overflow: hidden;
}
.ai-avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  image-rendering: pixelated;
}

/* 🚨 用户气泡样式（保留蓝色底框） */
.shadow-bubble {
  padding: 12px 18px;
  border-radius: 12px;
  font-size: 15px;
  line-height: 1.6;
  max-width: 80%;
  word-break: break-word;
  background: var(--primary-color);
  color: #ffffff;
  border-top-right-radius: 2px;
}
.msg-images {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}
.msg-image-thumb {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.3);
  cursor: pointer;
}

/* 🚨 AI 正文样式（Gemini 风格：无背景框，直接白底黑字展开） */
.ai-content {
  font-size: 15px;
  line-height: 1.7;
  color: var(--text-main);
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
  color: var(--text-main) !important;
  margin-bottom: 8px;
}

/* 🚨 Gemini 风格的折叠思维链面板 */
.gemini-thoughts {
  width: fit-content;
  background: var(--bg-color);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  overflow: hidden;
  transition: all 0.3s ease;
}
.gemini-thoughts summary {
  font-size: 13px;
  color: var(--text-light);
  font-weight: 500;
  padding: 6px 12px;
  cursor: pointer;
  user-select: none;
  list-style: none; /* 隐藏默认的三角形 */
  display: flex;
  align-items: center;
}
.gemini-thoughts summary::-webkit-details-marker {
  display: none; /* 兼容部分浏览器隐藏默认三角形 */
}
/* 自定义折叠小箭头 */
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
.thought-list {
  padding: 8px 12px 12px 12px;
  border-top: 1px dashed var(--border-color);
  background: var(--border-light);
}
.thought-item {
  font-size: 12.5px;
  color: var(--text-secondary);
  font-family: monospace;
  margin-bottom: 6px;
  animation: fadeIn 0.3s ease-in;
}
.thought-item:last-child {
  margin-bottom: 0;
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

/* 光标动画 */
.typing-cursor {
  font-size: 14px;
  color: var(--text-light);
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

/* 底部输入框 - Gemini 风格 */
.input-area {
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  padding: 16px 0 24px 0;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0) 0%, #ffffff 30%);
  display: flex;
  flex-direction: column;
  align-items: center;
}
.input-box {
  width: 100%;
  max-width: 800px;
  margin: 0 24px;
  background: #ffffff;
  border: 1px solid var(--border-color);
  border-radius: 24px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
  overflow: hidden;
  transition: border-color 0.3s, box-shadow 0.3s;
}
.input-box:focus-within {
  border-color: var(--primary-color);
  box-shadow: 0 4px 20px rgba(139, 69, 19, 0.15);
}
.image-preview-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 10px 16px;
  background: var(--bg-color);
  border-bottom: 1px solid var(--border-light);
}
.image-preview-item {
  position: relative;
  width: 56px;
  height: 56px;
}
.image-preview-item .preview-thumb {
  width: 56px;
  height: 56px;
  object-fit: cover;
  border-radius: 8px;
  border: 1px solid var(--border-color);
}
.image-preview-item .preview-remove {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: rgba(0,0,0,0.55);
  color: #fff;
  border: none;
  font-size: 11px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}
.image-preview-item .preview-remove:hover { background: #ef4444; }
.input-box textarea {
  width: 100%;
  border: none;
  outline: none;
  padding: 14px 18px;
  font-size: 15px;
  color: var(--text-main);
  resize: none;
  line-height: 1.5;
  min-height: 24px;
  max-height: 120px;
  background: transparent;
  font-family: inherit;
}
.input-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 10px;
}
.toolbar-left {
  display: flex;
  gap: 4px;
}
.tool-btn {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 50%;
  background: transparent;
  cursor: pointer;
  font-size: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s;
}
.tool-btn:hover {
  background: var(--bg-color);
}
.tool-btn.recording {
  background: #fef2f2;
  animation: pulse-record 1s infinite;
}
.recording-timer {
  font-size: 13px;
  color: #ef4444;
  font-weight: 500;
  animation: pulse 1.5s infinite;
  white-space: nowrap;
}
.send-btn {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--primary-color);
  color: white;
  border: none;
  cursor: pointer;
  font-size: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(139, 69, 19, 0.2);
  transition: all 0.2s;
}
.send-btn:hover { background: var(--primary-hover); }
.send-btn:disabled {
  background: var(--text-light);
  cursor: not-allowed;
  box-shadow: none;
}
@keyframes pulse-record {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.3); }
  50% { box-shadow: 0 0 0 6px rgba(239, 68, 68, 0); }
}
.tongue-result-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 6px 16px;
  font-size: 12px;
  color: var(--primary-color);
  background: var(--primary-light);
  border-radius: 8px;
  margin: 0 auto 8px auto;
  max-width: 800px;
  width: calc(100% - 48px);
}
.tongue-clear-btn {
  background: none;
  border: none;
  color: var(--text-light);
  cursor: pointer;
  font-size: 14px;
}
.alternatives-card {
  margin-top: 12px;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  overflow: hidden;
  background: var(--bg-color);
}
.alt-header {
  padding: 10px 14px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border-color);
}
.alt-group { padding: 8px 14px; }
.alt-entity { font-size: 12px; color: var(--text-light); margin-bottom: 6px; }
.alt-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  margin-bottom: 4px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}
.alt-item:hover { background: var(--border-color); }
.alt-name { font-size: 13px; color: var(--text-main); font-weight: 500; }
.alt-sim { font-size: 12px; color: var(--primary-color); }
</style>
