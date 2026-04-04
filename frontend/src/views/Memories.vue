<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { memoryApi } from '../api/memory'

interface MemoryItem {
  id: string
  content: string
  category: string
}

interface MemoriesData {
  constitution: string | null
  allergies: string[]
  preferences: string[]
  history: MemoryItem[]
}

const memories = ref<MemoriesData>({
  constitution: null,
  allergies: [],
  preferences: [],
  history: []
})

const loading = ref(true)
const expandedCategories = ref<Record<string, boolean>>({
  constitution: true,
  allergies: true,
  preferences: true,
  history: true
})

async function loadMemories() {
  loading.value = true
  try {
    const res = await memoryApi.getMemories()
    memories.value = res
  } catch (error) {
    console.error('Failed to load memories:', error)
    ElMessage.error('加载记忆失败')
  } finally {
    loading.value = false
  }
}

async function deleteMemory(memoryId: string) {
  try {
    await ElMessageBox.confirm(
      '删除后小元将不再记住此信息。',
      '确定删除此记忆？',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await memoryApi.deleteMemory(memoryId)
    // Remove from local state
    memories.value.history = memories.value.history.filter(m => m.id !== memoryId)
    ElMessage.success('记忆已删除')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete memory:', error)
      ElMessage.error('删除失败')
    }
  }
}

function toggleCategory(category: string) {
  expandedCategories.value[category] = !expandedCategories.value[category]
}

function getCategoryCount(category: string): number {
  switch (category) {
    case 'constitution':
      return memories.value.constitution ? 1 : 0
    case 'allergies':
      return memories.value.allergies.length
    case 'preferences':
      return memories.value.preferences.length
    case 'history':
      return memories.value.history.length
    default:
      return 0
  }
}

function getCategoryLabel(category: string): string {
  const labels: Record<string, string> = {
    constitution: '体质信息',
    allergies: '过敏记录',
    preferences: '偏好设置',
    history: '对话历史'
  }
  return labels[category] || category
}

onMounted(() => {
  loadMemories()
})
</script>

<template>
  <div class="memories-page">
    <div class="page-header">
      <h1>记忆管理</h1>
      <p class="subtitle">小元记住的关于您的信息，您可以随时删除</p>
    </div>

    <div v-if="loading" class="loading-state">
      <div class="loading-spinner">加载中...</div>
    </div>

    <div v-else class="categories-container">
      <!-- Constitution Category -->
      <div v-if="memories.constitution" class="category-section">
        <div class="category-header" @click="toggleCategory('constitution')">
          <span class="category-icon">🌿</span>
          <span class="category-title">{{ getCategoryLabel('constitution') }}</span>
          <span class="category-count">({{ getCategoryCount('constitution') }} 条)</span>
          <span class="toggle-icon">{{ expandedCategories.constitution ? '▼' : '▶' }}</span>
        </div>
        <div v-if="expandedCategories.constitution" class="category-content">
          <div class="memory-item">
            <span class="memory-content">{{ memories.constitution }}</span>
          </div>
        </div>
      </div>

      <!-- Allergies Category -->
      <div v-if="memories.allergies.length > 0" class="category-section">
        <div class="category-header" @click="toggleCategory('allergies')">
          <span class="category-icon">⚠️</span>
          <span class="category-title">{{ getCategoryLabel('allergies') }}</span>
          <span class="category-count">({{ getCategoryCount('allergies') }} 条)</span>
          <span class="toggle-icon">{{ expandedCategories.allergies ? '▼' : '▶' }}</span>
        </div>
        <div v-if="expandedCategories.allergies" class="category-content">
          <div v-for="(item, idx) in memories.allergies" :key="idx" class="memory-item">
            <span class="memory-content">{{ item }}</span>
          </div>
        </div>
      </div>

      <!-- Preferences Category -->
      <div v-if="memories.preferences.length > 0" class="category-section">
        <div class="category-header" @click="toggleCategory('preferences')">
          <span class="category-icon">💡</span>
          <span class="category-title">{{ getCategoryLabel('preferences') }}</span>
          <span class="category-count">({{ getCategoryCount('preferences') }} 条)</span>
          <span class="toggle-icon">{{ expandedCategories.preferences ? '▼' : '▶' }}</span>
        </div>
        <div v-if="expandedCategories.preferences" class="category-content">
          <div v-for="(item, idx) in memories.preferences" :key="idx" class="memory-item">
            <span class="memory-content">{{ item }}</span>
          </div>
        </div>
      </div>

      <!-- History Category -->
      <div v-if="memories.history.length > 0" class="category-section">
        <div class="category-header" @click="toggleCategory('history')">
          <span class="category-icon">📝</span>
          <span class="category-title">{{ getCategoryLabel('history') }}</span>
          <span class="category-count">({{ getCategoryCount('history') }} 条)</span>
          <span class="toggle-icon">{{ expandedCategories.history ? '▼' : '▶' }}</span>
        </div>
        <div v-if="expandedCategories.history" class="category-content">
          <div v-for="item in memories.history" :key="item.id" class="memory-item deletable">
            <span class="memory-content">{{ item.content }}</span>
            <button class="delete-btn" @click="deleteMemory(item.id)" title="删除">
              🗑️
            </button>
          </div>
        </div>
      </div>

      <!-- Empty State -->
      <div
        v-if="!memories.constitution && memories.allergies.length === 0 && memories.preferences.length === 0 && memories.history.length === 0"
        class="empty-state"
      >
        <div class="empty-icon">🧠</div>
        <p>小元还没有记住关于您的任何信息</p>
        <p class="hint">开始对话后，小元会记住您的体质、偏好等重要信息</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.memories-page {
  padding: 32px;
  max-width: 800px;
  margin: 0 auto;
}

.page-header {
  text-align: center;
  margin-bottom: 32px;
}

.page-header h1 {
  font-size: 24px;
  font-weight: 600;
  color: #1e293b;
  margin-bottom: 8px;
}

.subtitle {
  color: #64748b;
  font-size: 14px;
}

.loading-state {
  text-align: center;
  padding: 48px;
  color: #64748b;
}

.categories-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.category-section {
  background: white;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  overflow: hidden;
}

.category-header {
  display: flex;
  align-items: center;
  padding: 16px 20px;
  background: #f8fafc;
  cursor: pointer;
  user-select: none;
  transition: background 0.2s;
}

.category-header:hover {
  background: #f1f5f9;
}

.category-icon {
  font-size: 18px;
  margin-right: 12px;
}

.category-title {
  font-weight: 600;
  color: #1e293b;
  font-size: 15px;
}

.category-count {
  color: #64748b;
  font-size: 13px;
  margin-left: 8px;
}

.toggle-icon {
  margin-left: auto;
  font-size: 12px;
  color: #94a3b8;
  transition: transform 0.2s;
}

.category-content {
  padding: 12px 20px;
  border-top: 1px solid #e2e8f0;
}

.memory-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #f1f5f9;
}

.memory-item:last-child {
  border-bottom: none;
}

.memory-content {
  color: #334155;
  font-size: 14px;
  line-height: 1.5;
  flex: 1;
}

.memory-item.deletable {
  gap: 12px;
}

.delete-btn {
  opacity: 0;
  transition: opacity 0.2s;
  border: none;
  background: none;
  cursor: pointer;
  font-size: 14px;
  padding: 4px 8px;
}

.memory-item:hover .delete-btn {
  opacity: 0.6;
}

.delete-btn:hover {
  opacity: 1;
}

.empty-state {
  text-align: center;
  padding: 48px 24px;
  background: white;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.hint {
  color: #94a3b8;
  font-size: 13px;
  margin-top: 8px;
}
</style>