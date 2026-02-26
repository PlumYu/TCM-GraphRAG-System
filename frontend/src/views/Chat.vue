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

        <div v-for="(msg, index) in chatHistory" :key="index" :class="['message', msg.role]">
          <div class="avatar">
          <span v-if="msg.role === 'user'" style="font-size: 20px;">🙂</span>
          <img v-else :src="aiAvatar" alt="小元" class="ai-avatar-img" />
        </div>
          <div class="content shadow-bubble">
            <MarkdownRenderer v-if="msg.role === 'ai'" :content="msg.content" />
            <div v-else>{{ msg.content }}</div>
          </div>
        </div>
      </div>

      <div class="input-area">
        <div class="input-wrapper">
          <input 
            v-model="userInput" 
            @keyup.enter="sendMessage" 
            placeholder="给小元发送消息..." 
            :disabled="loading" 
          />
          <button @click="sendMessage" class="send-btn" :disabled="loading || !userInput">发送</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { chatApi } from '../api/chat' 
import MarkdownRenderer from '../components/MarkdownRenderer.vue'
import aiAvatar from '../assets/xiaoyuan.svg'

// 🚨 1. 新增全局变量，用于存储当前的请求控制器
let currentAbortController = null

const username = ref(localStorage.getItem('username') || 'PlumYu')
const userInput = ref('')
const chatHistory = ref([])
const loading = ref(false)
const messagesRef = ref(null)
const sessions = ref([])
const currentSessionId = ref('')

const scrollToBottom = () => { 
  nextTick(() => { 
    if (messagesRef.value) {
      messagesRef.value.scrollTo({
        top: messagesRef.value.scrollHeight,
        behavior: 'smooth' 
      })
    }
  }) 
}

const generateSessionId = () => 'sess_' + Math.random().toString(36).substr(2, 9)

const createNewSession = () => {
  const newId = generateSessionId()
  currentSessionId.value = newId
  chatHistory.value = [] 
  sessions.value.unshift({ id: newId, title: '新对话...' })
}

const switchSession = async (sessionId) => {
  if (currentSessionId.value === sessionId) return

  // 🚨 2. 核心拦截：如果上一个流式请求还没结束，立刻发送中止信号！
  if (currentAbortController) {
    currentAbortController.abort()
    currentAbortController = null
  }

  currentSessionId.value = sessionId
  chatHistory.value = [] 
  
  try {
    const res = await chatApi.getHistory(sessionId)
    chatHistory.value = res 
    scrollToBottom()
  } catch (error) {
    console.warn("历史记录拉取失败")
  }
}

const sendMessage = async () => {
  if (!userInput.value.trim()) return
  const question = userInput.value
  
  chatHistory.value.push({ role: 'user', content: question })
  
  const aiMsgIndex = chatHistory.value.push({ 
    role: 'ai', 
    content: '✨ 小元正在翻阅医书...' 
  }) - 1
  
  userInput.value = ''
  loading.value = true
  scrollToBottom()

  // 🚨 3. 每次发请求前，实例化一个新的 AbortController
  currentAbortController = new AbortController()


  try {
    const token = localStorage.getItem('token')
    
    // 🚨 4. 把控制器的 signal 传入 fetch 的配置项中
    const response = await fetch(`/api/chat/chat/stream?question=${encodeURIComponent(question)}&session_id=${currentSessionId.value}`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${token}` },
      signal: currentAbortController.signal 
    })

    if (!response.ok) throw new Error('网络响应异常')

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let isFirstChunk = true

    while (true) {
      const { done, value } = await reader.read()
      if (done) break 
      
      const chunk = decoder.decode(value)
      const lines = chunk.split('\n')
      
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const content = line.replace('data: ', '').trim()
          if (content === '[DONE]') break
          
          try {
            const parsed = JSON.parse(content)
            
            if (isFirstChunk) {
              chatHistory.value[aiMsgIndex].content = ''
              isFirstChunk = false
            }
            
            chatHistory.value[aiMsgIndex].content += parsed.delta
            scrollToBottom()
          } catch (e) {
            console.error("流式解析出错", e)
          }
        }
      }
    }
  } catch (error) {
    // 🚨 5. 优雅处理异常：区别是主动掐断还是真报错，如果是掐断就不显示报错信息
    if (error.name === 'AbortError') {
      console.log('🔄 前端流式输出已被主动中断（因为用户切换了会话）')
    } else {
      chatHistory.value[aiMsgIndex].content = '❌ 系统开小差了，请检查后端服务。'
    }
  } finally {
    loading.value = false
    currentAbortController = null // 释放内存
    scrollToBottom()
  }
}

onMounted(async () => {
  try {
    const res = await chatApi.getSessions()
    if (res && res.length > 0) {
      sessions.value = res
      switchSession(res[0].id)
    } else {
      createNewSession()
    }
  } catch (error) {
    createNewSession()
  }
})
</script>

<style scoped>
.chat-layout { display: flex; height: 100vh; width: 100%; background-color: #ffffff; overflow: hidden; }
.session-sidebar { width: 260px; background-color: #f8fafc; border-right: 1px solid #e2e8f0; display: flex; flex-direction: column; }
.new-chat-btn-wrapper { padding: 20px 16px; }
.new-chat-btn { width: 100%; padding: 12px; background-color: #3b82f6; color: #ffffff; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 8px; transition: all 0.2s; box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2); }
.new-chat-btn:hover { background-color: #2563eb; transform: translateY(-1px); }
.session-list { flex: 1; overflow-y: auto; padding: 0 12px 20px 12px; display: flex; flex-direction: column; gap: 4px; }
.session-item { padding: 12px 14px; border-radius: 8px; color: #475569; font-size: 14px; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.2s; }
.session-item:hover { background-color: #e2e8f0; }
.session-item.active { background-color: #e0e7ff; color: #1e40af; font-weight: 600; }
.chat-icon { font-size: 14px; opacity: 0.7; }
.session-title { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1; }
.chat-main { flex: 1; display: flex; flex-direction: column; background-color: #ffffff; color: #334155; position: relative; }
.header { padding: 0 25px; height: 65px; display: flex; justify-content: space-between; align-items: center; background: rgba(255, 255, 255, 0.9); border-bottom: 1px solid #f1f5f9; z-index: 10; }
.title { font-weight: 600; font-size: 16px; color: #1e293b; }
.username { color: #475569; font-weight: 500; font-size: 14px;}
.messages { flex: 1; overflow-y: auto; padding: 25px 25px 120px 25px; display: flex; flex-direction: column; gap: 24px; }
.empty-state { margin: auto; text-align: center; color: #64748b; transform: translateY(-20px); }
.empty-icon { font-size: 48px; margin-bottom: 16px; }
.empty-state h2 { color: #1e293b; margin-bottom: 12px; font-weight: 600;}

/* 🚨 修改点 1：消息容器的布局控制 */
.message { 
  display: flex; 
  gap: 16px; 
  align-items: flex-start; /* 确保头像和文字气泡顶部对齐 */
  margin: 0 auto; 
  width: 100%; 
  max-width: 800px; 
}
.message.user { 
  flex-direction: row-reverse; /* 用户消息靠右对齐 */
}

.avatar { 
  font-size: 20px; 
  width: 36px; 
  height: 36px; 
  display: flex; 
  align-items: center; 
  justify-content: center; 
  background: #f8fafc; 
  border-radius: 50%; /* 圆形裁切 */
  flex-shrink: 0; 
  border: 1px solid #e2e8f0; 
  overflow: hidden; /* 👇 这句最关键，超出的角会被切掉，变成完美的圆头像 */
}

/* 👇 新增控制 SVG 图片的样式 */
.ai-avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover; /* 保证图片不变形铺满 */
  image-rendering: pixelated; /* 💡 极客小妙招：这能让像素画放大缩小时保持边缘硬朗，不发虚 */
}
/* 🚨 修改点 2：控制气泡的宽高与断行 */
.shadow-bubble { 
  padding: 12px 18px; 
  border-radius: 12px; 
  font-size: 15px; 
  line-height: 1.6; 
  max-width: 80%; /* 防止气泡过长撑破外框 */
  word-break: break-word; /* 核心：防止长文本/英文冲出气泡边界 */
}

/* 气泡小角样式优化 */
.message.user .content { background: #3b82f6; color: #ffffff; border-top-right-radius: 2px; }
.message.ai .content { background: #f8fafc; border: 1px solid #e2e8f0; color: #334155; border-top-left-radius: 2px; overflow-x: auto; }

/* 🚨 修改点 3：强杀 Markdown 的默认边距（解决文字在头像下面的 Bug） */
:deep(.message.ai .content > *:first-child) { margin-top: 0 !important; }
:deep(.message.ai .content > *:last-child) { margin-bottom: 0 !important; }
:deep(.message.ai .content p) { color: #334155 !important; margin-bottom: 8px; }

.input-area { position: absolute; bottom: 0; left: 0; width: 100%; padding: 24px 0 32px 0; background: linear-gradient(180deg, rgba(255,255,255,0) 0%, #ffffff 30%); display: flex; justify-content: center; }
.input-wrapper { width: 100%; max-width: 800px; display: flex; gap: 12px; padding: 0 24px; }
input { flex: 1; background: #ffffff; border: 1px solid #e2e8f0; padding: 16px 20px; color: #1e293b; border-radius: 16px; outline: none; font-size: 15px; box-shadow: 0 4px 20px rgba(0,0,0,0.06); transition: all 0.3s; }
input:focus { border-color: #3b82f6; box-shadow: 0 4px 20px rgba(59, 130, 246, 0.15); }
.send-btn { padding: 0 28px; background: #3b82f6; color: white; border-radius: 16px; border: none; cursor: pointer; font-weight: bold; font-size: 15px; box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2); }
</style>