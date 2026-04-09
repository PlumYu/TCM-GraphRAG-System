<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { memoryApi } from '../api/memory'
import { Leaf, AlertTriangle, Lightbulb, FileText, Trash2, Brain, ChevronDown, ChevronRight } from 'lucide-vue-next'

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
          <Leaf :size="18" class="category-icon brand" />
          <span class="category-title">{{ getCategoryLabel('constitution') }}</span>
          <span class="category-count">({{ getCategoryCount('constitution') }} 条)</span>
          <component :is="expandedCategories.constitution ? ChevronDown : ChevronRight" :size="16" class="toggle-icon" />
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
          <AlertTriangle :size="18" class="category-icon warning" />
          <span class="category-title">{{ getCategoryLabel('allergies') }}</span>
          <span class="category-count">({{ getCategoryCount('allergies') }} 条)</span>
          <component :is="expandedCategories.allergies ? ChevronDown : ChevronRight" :size="16" class="toggle-icon" />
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
          <Lightbulb :size="18" class="category-icon accent" />
          <span class="category-title">{{ getCategoryLabel('preferences') }}</span>
          <span class="category-count">({{ getCategoryCount('preferences') }} 条)</span>
          <component :is="expandedCategories.preferences ? ChevronDown : ChevronRight" :size="16" class="toggle-icon" />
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
          <FileText :size="18" class="category-icon muted" />
          <span class="category-title">{{ getCategoryLabel('history') }}</span>
          <span class="category-count">({{ getCategoryCount('history') }} 条)</span>
          <component :is="expandedCategories.history ? ChevronDown : ChevronRight" :size="16" class="toggle-icon" />
        </div>
        <div v-if="expandedCategories.history" class="category-content">
          <div v-for="item in memories.history" :key="item.id" class="memory-item deletable">
            <span class="memory-content">{{ item.content }}</span>
            <button class="delete-btn" @click="deleteMemory(item.id)" title="删除">
              <Trash2 :size="14" />
            </button>
          </div>
        </div>
      </div>

      <!-- Empty State -->
      <div
        v-if="!memories.constitution && memories.allergies.length === 0 && memories.preferences.length === 0 && memories.history.length === 0"
        class="empty-state"
      >
        <div class="empty-icon"><Brain :size="40" /></div>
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
  color: var(--text-primary);
  margin-bottom: 8px;
}

.subtitle {
  color: var(--text-muted);
  font-size: 14px;
}

.loading-state {
  text-align: center;
  padding: 48px;
  color: var(--text-muted);
}

.categories-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.category-section {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  overflow: hidden;
}

.category-header {
  display: flex;
  align-items: center;
  padding: 16px 20px;
  background: var(--gray-50);
  cursor: pointer;
  user-select: none;
  transition: background var(--transition);
}

.category-header:hover {
  background: var(--gray-100);
}

.category-icon {
  margin-right: 12px;
  flex-shrink: 0;
}

.category-icon.brand { color: var(--brand); }
.category-icon.warning { color: var(--warning); }
.category-icon.accent { color: var(--accent); }
.category-icon.muted { color: var(--text-muted); }

.category-title {
  font-weight: 600;
  color: var(--text-primary);
  font-size: 15px;
}

.category-count {
  color: var(--text-muted);
  font-size: 13px;
  margin-left: 8px;
}

.toggle-icon {
  margin-left: auto;
  color: var(--text-muted);
}

.category-content {
  padding: 12px 20px;
  border-top: 1px solid var(--border);
}

.memory-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid var(--gray-100);
}

.memory-item:last-child {
  border-bottom: none;
}

.memory-content {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.5;
  flex: 1;
}

.memory-item.deletable {
  gap: 12px;
}

.delete-btn {
  opacity: 0;
  transition: opacity var(--transition);
  border: none;
  background: none;
  cursor: pointer;
  color: var(--text-muted);
  padding: 4px 8px;
  border-radius: var(--radius-sm);
}

.memory-item:hover .delete-btn {
  opacity: 0.6;
}

.delete-btn:hover {
  opacity: 1;
  color: var(--danger);
}

.empty-state {
  text-align: center;
  padding: 48px 24px;
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
}

.empty-icon {
  color: var(--brand);
  margin-bottom: 16px;
}

.hint {
  color: var(--text-muted);
  font-size: 13px;
  margin-top: 8px;
}
</style>
