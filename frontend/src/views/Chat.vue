<template>
  <div class="chat-container">
    <div class="header">
      <div class="title">🤖 本草·循证 AI 助手</div>
      <div class="user-info">👤 {{ username }} <button @click="logout" class="logout-btn">退出</button></div>
    </div>

    <div class="messages" ref="messagesRef">
      <div v-for="(msg, index) in chatHistory" :key="index" :class="['message', msg.role]">
        <div class="avatar">{{ msg.role === 'user' ? '🙂' : '🤖' }}</div>
        <div class="content">
          <MarkdownRenderer v-if="msg.role === 'ai'" :content="msg.content" />
          <div v-else>{{ msg.content }}</div>
        </div>
      </div>
      <div v-if="loading" class="message ai"><div class="avatar">🤖</div><div class="content">正在思考中...</div></div>
    </div>

    <div class="input-area">
      <input v-model="userInput" @keyup.enter="sendMessage" placeholder="请输入您的问题..." :disabled="loading" />
      <button @click="sendMessage" :disabled="loading || !userInput">发送</button>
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
const username = ref(localStorage.getItem('username') || '用户')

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
.chat-container { height: 100vh; display: flex; flex-direction: column; background: linear-gradient(135deg, #141e30 0%, #243b55 100%); color: #fff; }
.header { padding: 0 20px; height: 60px; display: flex; justify-content: space-between; align-items: center; background: rgba(0,0,0,0.2); border-bottom: 1px solid rgba(255,255,255,0.1); }
.messages { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 15px; }
.message { display: flex; max-width: 80%; }
.message.user { align-self: flex-end; flex-direction: row-reverse; }
.content { padding: 12px; border-radius: 8px; font-size: 14px; line-height: 1.6; }
.message.user .content { background: #3b82f6; color: #fff; }
.message.ai .content { background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.1); color: #e2e8f0; }
.input-area { padding: 20px; background: rgba(0,0,0,0.3); display: flex; gap: 10px; }
input { flex: 1; background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.2); padding: 12px; color: #fff; border-radius: 8px; }
.logout-btn { background: none; border: 1px solid #fff; color: #fff; padding: 2px 8px; border-radius: 4px; cursor: pointer; font-size: 12px; }
</style>