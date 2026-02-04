<template>
  <div class="chat-container">
    <h1>🌿 本草·循证 AI</h1>
    
    <div class="messages">
      <div v-for="(msg, index) in chatHistory" :key="index" :class="['message', msg.role]">
        <div class="bubble">
          <span v-if="msg.role === 'user'">👤 </span>
          <span v-else>🤖 </span>
          <span style="white-space: pre-wrap;">{{ msg.content }}</span>
        </div>
      </div>
    </div>

    <div class="input-area">
      <input 
        v-model="userInput" 
        @keyup.enter="sendMessage"
        placeholder="输入症状，例如：我头痛流鼻涕..." 
        :disabled="isLoading"
      />
      <button @click="sendMessage" :disabled="isLoading">
        {{ isLoading ? '思考中...' : '发送' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'

const userInput = ref('')
const isLoading = ref(false)
const chatHistory = ref([
  { role: 'ai', content: '你好！我是你的中医 AI 助手。请告诉我你的症状，我会查询相关中药并给出建议。' }
])

const sendMessage = async () => {
  if (!userInput.value.trim() || isLoading.value) return

  // 1. 把用户的话推入聊天记录
  const question = userInput.value
  chatHistory.value.push({ role: 'user', content: question })
  userInput.value = '' // 清空输入框
  isLoading.value = true

  try {
    // 2. 发送请求给后端 (注意这里直接写 /api，Vite 会帮我们要代理)
    const res = await axios.post('/api/chat/chat', null, {
      params: { question: question }
    })

    // 3. 把 AI 的回答推入聊天记录
    chatHistory.value.push({ role: 'ai', content: res.data.ai_answer })
  } catch (error) {
    console.error(error)
    chatHistory.value.push({ role: 'ai', content: '❌ 抱歉，连接服务器失败，请检查后端是否启动。' })
  } finally {
    isLoading.value = false
  }
}
</script>

<style scoped>
/* 简单的样式，不做太复杂的 */
.chat-container {
  max-width: 600px;
  margin: 0 auto;
  font-family: sans-serif;
  height: 90vh;
  display: flex;
  flex-direction: column;
}

h1 {
  text-align: center;
  color: #2c3e50;
  border-bottom: 1px solid #eee;
  padding-bottom: 10px;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #f9f9f9;
  border-radius: 8px;
  border: 1px solid #eee;
  margin-bottom: 20px;
}

.message {
  margin-bottom: 15px;
  display: flex;
}

.message.user {
  justify-content: flex-end;
}

.message.ai {
  justify-content: flex-start;
}

.bubble {
  padding: 10px 15px;
  border-radius: 10px;
  max-width: 80%;
  line-height: 1.5;
}

.user .bubble {
  background-color: #95ec69; /* 微信绿 */
  color: #000;
}

.ai .bubble {
  background-color: #fff;
  border: 1px solid #ddd;
  color: #333;
}

.input-area {
  display: flex;
  gap: 10px;
}

input {
  flex: 1;
  padding: 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
  outline: none;
}

button {
  padding: 0 20px;
  background-color: #42b983; /* Vue 绿 */
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

button:disabled {
  background-color: #ccc;
  cursor: not-allowed;
}
</style>