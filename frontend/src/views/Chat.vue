<template>
  <div class="chat-container">
    <div class="header">
      <div class="title">🌿 本草·循证 AI</div>
      <div class="user-info">
        <span>👤 {{ username }}</span>
        <button @click="logout" class="logout-btn">退出</button>
      </div>
    </div>

    <div class="messages" ref="messagesRef">
      <div v-for="(msg, index) in chatHistory" :key="index" :class="['message', msg.role]">
        <div class="avatar">{{ msg.role === 'user' ? '🙂' : '🤖' }}</div>
        
        <div class="content">
          <MarkdownRenderer v-if="msg.role === 'ai'" :content="msg.content" />
          
          <div v-else>{{ msg.content }}</div>
        </div>

      </div>
      <div v-if="loading" class="message ai">
        <div class="avatar">🤖</div>
        <div class="content">正在思考中... 🧠</div>
      </div>
    </div>

    <div class="input-area">
      <input 
        v-model="userInput" 
        @keyup.enter="sendMessage"
        placeholder="输入症状或中药名称（例如：人参的功效）..." 
        :disabled="loading"
      />
      <button @click="sendMessage" :disabled="loading || !userInput">发送</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import MarkdownRenderer from '../components/MarkdownRenderer.vue'
import axios from 'axios'
import { useRouter } from 'vue-router'

const router = useRouter()
const userInput = ref('')
const chatHistory = ref([])
const loading = ref(false)
const messagesRef = ref(null)
const username = ref('')

// 页面加载时执行
onMounted(() => {
  // 1. 获取用户名显示
  username.value = localStorage.getItem('username') || '用户'
  
  // 2. 可以在这里加一个“加载历史记录”的逻辑（下一步再做）
})

// 退出登录
const logout = () => {
  localStorage.removeItem('token')
  localStorage.removeItem('username')
  router.push('/')
}

// 滚动到底部
const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

const sendMessage = async () => {
  if (!userInput.value.trim()) return

  // 1. 先把用户的话显示在屏幕上
  const question = userInput.value
  chatHistory.value.push({ role: 'user', content: question })
  userInput.value = ''
  loading.value = true
  scrollToBottom()

  try {
    // 2. 准备 Token
    const token = localStorage.getItem('token')
    if (!token) {
      alert('登录已过期，请重新登录')
      router.push('/')
      return
    }

    // 3. 发送请求 (关键修改：添加 headers)
    // 注意路径：/api/chat/chat (根据你的后端路由前缀 /api/chat + 接口 /chat)
    const res = await axios.post('/api/chat/chat', null, {
      params: { question: question }, // FastAPI 默认把参数当 query 处理
      headers: {
        'Authorization': `Bearer ${token}` // ✅ 亮出证件！
      }
    })

    // 4. 接收 AI 回复
    chatHistory.value.push({ role: 'ai', content: res.data.ai_answer })

  } catch (error) {
    console.error(error)
    // 👮‍♀️ 如果被拦截 (401)，说明 Token 过期或无效
    if (error.response && error.response.status === 401) {
      alert('登录身份已失效，请重新登录')
      logout()
    } else {
      chatHistory.value.push({ role: 'ai', content: '❌ 出错了：' + (error.response?.data?.detail || '网络连接失败') })
    }
  } finally {
    loading.value = false
    scrollToBottom()
  }
}
</script>

<style scoped>
/* 稍微美化一下聊天界面 */
.chat-container { display: flex; flex-direction: column; height: 100vh; background-color: #f5f5f5; }

.header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 0 20px; height: 60px; background-color: #42b983; color: white;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}
.logout-btn { background: rgba(255,255,255,0.2); border: none; color: white; padding: 5px 10px; cursor: pointer; border-radius: 4px; margin-left: 10px;}

.messages { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 15px; }

.message { display: flex; align-items: flex-start; max-width: 80%; }
.message.user { align-self: flex-end; flex-direction: row-reverse; }
.message.ai { align-self: flex-start; }

.avatar { width: 40px; height: 40px; display: flex; align-items: center; justify-content: center; background: #ddd; border-radius: 50%; margin: 0 10px; font-size: 20px; }
.message.user .avatar { background: #1890ff; color: white; }
.message.ai .avatar { background: #fff; border: 1px solid #eee; }

.content { padding: 10px 15px; border-radius: 8px; line-height: 1.5; word-wrap: break-word; }
.message.user .content { background-color: #1890ff; color: white; border-top-right-radius: 2px; }
.message.ai .content { background-color: white; border: 1px solid #eee; border-top-left-radius: 2px; }

.input-area { padding: 20px; background: white; border-top: 1px solid #eee; display: flex; gap: 10px; }
input { flex: 1; padding: 12px; border: 1px solid #ddd; border-radius: 6px; outline: none; }
input:focus { border-color: #42b983; }
button { padding: 0 20px; background-color: #42b983; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 16px; }
button:disabled { background-color: #ccc; cursor: not-allowed; }
</style>