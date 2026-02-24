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
import { chatApi } from '../api/chat' // ✅ 引入封装好的 API
import MarkdownRenderer from '../components/MarkdownRenderer.vue'

const username = ref(localStorage.getItem('username') || 'PlumYu')
const userInput = ref('')
const chatHistory = ref([])
const loading = ref(false)
const messagesRef = ref(null)
const sessions = ref([])
const currentSessionId = ref('')

const scrollToBottom = () => { nextTick(() => { if (messagesRef.value) messagesRef.value.scrollTop = messagesRef.value.scrollHeight }) }
const generateSessionId = () => 'sess_' + Math.random().toString(36).substr(2, 9)

const createNewSession = () => {
  const newId = generateSessionId()
  currentSessionId.value = newId
  chatHistory.value = [] 
  sessions.value.unshift({ id: newId, title: '新对话...' })
}

// ✅ 切换会话：变得极其清爽
const switchSession = async (sessionId) => {
  if (currentSessionId.value === sessionId) return
  currentSessionId.value = sessionId
  chatHistory.value = [] // 切换时先清空，防止看到上个对话的残影
  
  try {
    // ✅ 直接获取后端已经反转好的正确顺序数据
    const res = await chatApi.getHistory(sessionId)
    
    // 🚨 检查这里！千万不要写成 res.reverse()
    // 直接赋值即可，因为后端已经帮你转过了
    chatHistory.value = res 
    
    scrollToBottom()
  } catch (error) {
    console.warn("历史记录拉取失败")
  }
}

const sendMessage = async () => {
  if (!userInput.value.trim()) return
  const question = userInput.value
  
  // 1. 先把用户的提问推入数组
  chatHistory.value.push({ role: 'user', content: question })
  
  // 2. 预推一个空的 AI 消息容器，用来承接“蹦”出来的文字
  const aiMsgIndex = chatHistory.value.push({ role: 'ai', content: '' }) - 1
  
  userInput.value = ''
  loading.value = true
  scrollToBottom()

  try {
    const token = localStorage.getItem('token')
    
    // 🚨 核心：使用 fetch 开启流式连接
    const response = await fetch(`/api/chat/chat/stream?question=${encodeURIComponent(question)}&session_id=${currentSessionId.value}`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${token}` }
    })

    if (!response.ok) throw new Error('网络异常')

    // 获取流读取器
    const reader = response.body.getReader()
    const decoder = new TextDecoder()

    while (true) {
      const { done, value } = await reader.read()
      if (done) break // 读取完毕，退出循环
      
      const chunk = decoder.decode(value)
      // 处理 SSE 格式 (data: {"delta": "x"}\n\n)
      const lines = chunk.split('\n')
      
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const content = line.replace('data: ', '').trim()
          
          if (content === '[DONE]') break
          
          try {
            const parsed = JSON.parse(content)
            // ✅ 关键：一个字一个字地追加到对应的消息 content 里
            chatHistory.value[aiMsgIndex].content += parsed.delta
            
            // 每出一个字就滚一次屏，体验极佳
            scrollToBottom()
          } catch (e) {
            console.error("JSON解析失败", content)
          }
        }
      }
    }
  } catch (error) {
    chatHistory.value[aiMsgIndex].content = '❌ 系统开小差了，请检查后端。'
    console.error("流式读取错误:", error)
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

// ✅ 挂载时加载列表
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
/* ==========================================
   🌌 整体双栏布局
========================================== */
.chat-layout {
  display: flex;
  height: 100vh;
  width: 100%;
  background-color: #ffffff; /* 最底层底色 */
  overflow: hidden;
}

/* ==========================================
   📂 左侧会话边栏 (浅灰底色，制造层次感)
========================================== */
.session-sidebar {
  width: 260px;
  background-color: #f8fafc; /* 核心：用极浅的灰色与左侧全白菜单栏区分开 */
  border-right: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
}

.new-chat-btn-wrapper {
  padding: 20px 16px;
}

/* 变成醒目的蓝色主按钮 */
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

/* 激活状态更加高级 */
.session-item.active {
  background-color: #e0e7ff; /* 极浅的蓝色 */
  color: #1e40af; /* 深蓝色文字 */
  font-weight: 600;
}

.chat-icon { font-size: 14px; opacity: 0.7; }
.session-title { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1; }

/* ==========================================
   💬 右侧主聊天区域 (纯白底色)
========================================== */
.chat-main { 
  flex: 1;
  display: flex; 
  flex-direction: column; 
  background-color: #ffffff; /* 聊天区用纯白，干净 */
  color: #334155; 
  position: relative; /* 为底部输入框悬浮做准备 */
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

.title { font-weight: 600; font-size: 16px; color: #1e293b; }
.username { color: #475569; font-weight: 500; font-size: 14px;}

.messages { 
  flex: 1; 
  overflow-y: auto; 
  padding: 25px 25px 120px 25px; /* 底部留出大片空间给输入框 */
  display: flex; 
  flex-direction: column; 
  gap: 24px; 
}

/* 空状态欢迎语全新排版 */
.empty-state {
  margin: auto;
  text-align: center;
  color: #64748b;
  transform: translateY(-20px);
}
.empty-icon { font-size: 48px; margin-bottom: 16px; }
.empty-state h2 { color: #1e293b; margin-bottom: 12px; font-weight: 600;}

.message { display: flex; max-width: 85%; gap: 16px; align-items: flex-start; margin: 0 auto; width: 100%; max-width: 800px; /* 聊天内容也居中对齐 */}
.message.user { align-self: center; flex-direction: row-reverse; }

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
}

.shadow-bubble {
  padding: 12px 18px; 
  border-radius: 12px; 
  font-size: 15px; 
  line-height: 1.6;
}

.message.user .content { 
  background: #3b82f6; 
  color: #ffffff; 
  border-top-right-radius: 4px; 
}

.message.ai .content { 
  background: #f8fafc; 
  border: 1px solid #e2e8f0; 
  color: #334155; 
  border-top-left-radius: 4px; 
}

/* Markdown 与表格样式继承 */
:deep(.message.ai .content p),
:deep(.message.ai .content h1),
:deep(.message.ai .content h2),
:deep(.message.ai .content h3),
:deep(.message.ai .content li),
:deep(.message.ai .content span),
:deep(.message.ai .content strong) { color: #334155 !important; line-height: 1.6; }

:deep(.message.ai .content table) { display: block !important; max-width: 100%; width: max-content; overflow-x: auto; border-collapse: collapse; margin: 15px 0; background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; }
:deep(.message.ai .content th),
:deep(.message.ai .content td) { border: 1px solid #e2e8f0 !important; padding: 12px 20px; color: #475569 !important; text-align: left; }
:deep(.message.ai .content th) { background-color: #f8fafc; font-weight: 600; color: #1e293b !important; }
:deep(.message.ai .content blockquote) { border-left: 4px solid #ef4444; background: #fef2f2; padding: 12px 16px; margin: 15px 0; border-radius: 0 8px 8px 0; }
:deep(.message.ai .content blockquote p) { color: #991b1b !important; }

/* ==========================================
   ⌨️ 底部输入区域 (核心重构：悬浮居中)
========================================== */
.input-area { 
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  padding: 24px 0 32px 0; 
  /* 制作一个从透明到白色的渐变遮罩，盖住底下滚动的聊天记录 */
  background: linear-gradient(180deg, rgba(255,255,255,0) 0%, #ffffff 30%); 
  display: flex; 
  justify-content: center; /* 居中 */
}

.input-wrapper {
  width: 100%;
  max-width: 800px; /* 限制最大宽度 */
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
  border-radius: 16px; /* 更加圆润 */
  outline: none; 
  font-size: 15px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.06); /* 高级悬浮阴影 */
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

.send-btn:hover:not(:disabled) { background: #2563eb; }
.send-btn:disabled { background: #94a3b8; cursor: not-allowed; box-shadow: none;}
.typing-effect { color: #94a3b8 !important; font-style: italic; }
</style>