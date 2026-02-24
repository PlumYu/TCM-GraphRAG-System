<template>
  <div class="chat-container">
    <div class="header">
      <div class="title">🌿 本草·循证 AI 助手</div>
      <div class="user-info">
        <span class="username">👤 {{ username }}</span>
        <button @click="logout" class="logout-btn">退出</button>
      </div>
    </div>

    <div class="messages" ref="messagesRef">
      <div v-for="(msg, index) in chatHistory" :key="index" :class="['message', msg.role]">
        <div class="avatar">{{ msg.role === 'user' ? '🙂' : '🤖' }}</div>
        <div class="content shadow-bubble">
          <MarkdownRenderer v-if="msg.role === 'ai'" :content="msg.content" />
          <div v-else>{{ msg.content }}</div>
        </div>
      </div>
      <div v-if="loading" class="message ai">
        <div class="avatar">🤖</div>
        <div class="content shadow-bubble typing-effect">小元正在翻阅医书...</div>
      </div>
    </div>

    <div class="input-area">
      <input 
        v-model="userInput" 
        @keyup.enter="sendMessage" 
        placeholder="问问小元中药功效，或者试试配伍禁忌（如：半夏和乌头能一起吃吗？）..." 
        :disabled="loading" 
      />
      <button @click="sendMessage" class="send-btn" :disabled="loading || !userInput">发送</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import MarkdownRenderer from '../components/MarkdownRenderer.vue'

const router = useRouter()
const userInput = ref('')
const chatHistory = ref([])
const loading = ref(false)
const messagesRef = ref(null)
const username = ref(localStorage.getItem('username') || 'PlumYu')

const logout = () => { localStorage.clear(); router.push('/') }
const scrollToBottom = () => { nextTick(() => { if (messagesRef.value) messagesRef.value.scrollTop = messagesRef.value.scrollHeight }) }

const sendMessage = async () => {
  if (!userInput.value.trim()) return
  const question = userInput.value
  chatHistory.value.push({ role: 'user', content: question })
  userInput.value = ''
  loading.value = true
  scrollToBottom()

  try {
    const token = localStorage.getItem('token')
    const res = await axios.post('/api/chat/chat', null, {
      params: { question: question },
      headers: { 'Authorization': `Bearer ${token}` }
    })
    chatHistory.value.push({ role: 'ai', content: res.data.ai_answer })
  } catch (error) {
    chatHistory.value.push({ role: 'ai', content: '❌ 请求失败' })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}
</script>

<style scoped>
/* ==========================================
   🌿 柔和护眼浅色布局
========================================== */
.chat-container { 
  height: 100vh; 
  display: flex; 
  flex-direction: column; 
  background-color: #f8fafc; 
  color: #334155; 
}

.header { 
  padding: 0 25px; 
  height: 65px; 
  display: flex; 
  justify-content: space-between; 
  align-items: center; 
  background: rgba(255, 255, 255, 0.9); 
  border-bottom: 1px solid #e2e8f0; 
  box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}

.title {
  font-weight: 600;
  font-size: 18px;
  color: #1e293b;
}

.username {
  color: #475569;
  font-weight: 500;
}

/* ==========================================
   💬 气泡与头像排版
========================================== */
.messages { 
  flex: 1; 
  overflow-y: auto; 
  padding: 25px; 
  display: flex; 
  flex-direction: column; 
  gap: 24px; 
}

.message { 
  display: flex; 
  max-width: 85%; 
  gap: 16px; 
  align-items: flex-start; 
}

.message.user { 
  align-self: flex-end; 
  flex-direction: row-reverse; 
}

/* 圆润大头像 */
.avatar {
  font-size: 24px;
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #ffffff;
  border-radius: 50%;
  flex-shrink: 0; 
  border: 1px solid #e2e8f0;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.05);
}

.shadow-bubble {
  padding: 14px 18px; 
  border-radius: 12px; 
  font-size: 15px; 
  line-height: 1.6;
}

/* 用户气泡：清爽的蓝色 */
.message.user .content { 
  background: #3b82f6; 
  color: #ffffff; 
  border-top-right-radius: 4px; 
  box-shadow: 0 4px 10px rgba(59, 130, 246, 0.2);
}

/* AI气泡：干净的纯白，深灰色文字 */
.message.ai .content { 
  background: #ffffff; 
  border: 1px solid #e2e8f0; 
  color: #334155; 
  border-top-left-radius: 4px; 
  box-shadow: 0 4px 10px rgba(0,0,0,0.03);
}

/* ==========================================
   🚨 彻底洗白并修复的 Markdown 样式
========================================== */
:deep(.message.ai .content p),
:deep(.message.ai .content h1),
:deep(.message.ai .content h2),
:deep(.message.ai .content h3),
:deep(.message.ai .content li),
:deep(.message.ai .content span),
:deep(.message.ai .content strong) {
  color: #334155 !important; 
  line-height: 1.6;
}

/* 🚨 终极表格修复：优雅自适应宽度，拒绝拉长 */
:deep(.message.ai .content table) {
  display: block !important; 
  max-width: 100%; 
  width: max-content; /* 关键：根据内容自动撑开，不再强制100% */
  overflow-x: auto; 
  border-collapse: collapse;
  margin: 15px 0;
  background-color: #ffffff; 
  border: 1px solid #e2e8f0;
  border-radius: 8px; /* 增加一点圆角，更精致 */
}

:deep(.message.ai .content th),
:deep(.message.ai .content td) {
  border: 1px solid #e2e8f0 !important;
  padding: 12px 20px; /* 左右边距稍微留大点，呼吸感更好 */
  color: #475569 !important;
  text-align: left; /* 强制靠左对齐，阅读更自然 */
}

:deep(.message.ai .content th) {
  background-color: #f8fafc;
  font-weight: 600;
  color: #1e293b !important;
}

/* 🚨 针对风控警告的引用框，改成浅红底色，醒目但不刺眼 */
:deep(.message.ai .content blockquote) {
  border-left: 4px solid #ef4444; 
  background: #fef2f2; 
  padding: 12px 16px;
  margin: 15px 0;
  border-radius: 0 8px 8px 0;
}
:deep(.message.ai .content blockquote p) {
  color: #991b1b !important; /* 警告文字用深红色 */
}

/* ==========================================
   ⌨️ 底部输入区域
========================================== */
.input-area { 
  padding: 20px 25px; 
  background: #ffffff; 
  display: flex; 
  gap: 15px; 
  border-top: 1px solid #e2e8f0; 
}

input { 
  flex: 1; 
  background: #f8fafc; 
  border: 1px solid #cbd5e1; 
  padding: 14px 20px; 
  color: #1e293b; 
  border-radius: 10px; 
  outline: none; 
  font-size: 15px;
  transition: all 0.3s;
}

input:focus {
  border-color: #3b82f6;
  background: #ffffff;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.send-btn { 
  padding: 0 30px; 
  background: #3b82f6; 
  color: white; 
  border-radius: 10px; 
  border: none; 
  cursor: pointer; 
  font-weight: bold; 
  font-size: 15px;
  transition: all 0.2s;
}

.send-btn:hover:not(:disabled) {
  background: #2563eb;
  transform: translateY(-1px);
}

.send-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.logout-btn { 
  background: #ffffff; 
  border: 1px solid #e2e8f0; 
  color: #64748b; 
  padding: 6px 14px; 
  border-radius: 6px; 
  cursor: pointer; 
  margin-left: 15px; 
  transition: all 0.2s;
  font-size: 13px;
}

.logout-btn:hover {
  background: #fee2e2;
  color: #ef4444;
  border-color: #fca5a5;
}

.typing-effect {
  color: #94a3b8 !important;
  font-style: italic;
}
</style>