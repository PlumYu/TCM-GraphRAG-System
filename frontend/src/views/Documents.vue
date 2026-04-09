<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useDocumentStore } from '../stores/documentStore'
import type { DocumentItem } from '../stores/documentStore'
import { documentsApi } from '../api/documents'
import { Search } from 'lucide-vue-next'

const store = useDocumentStore()

// 搜索防抖定时器
let searchTimer: ReturnType<typeof setTimeout> | null = null

// 正在监听进度的文档 ID 集合
const progressDocs = ref<Set<number>>(new Set())

/** 格式化文件大小 */
function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

/** 格式化时间 */
function formatTime(dateStr: string): string {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

/** 获取状态标签类型 */
function getStatusType(status: string): string {
  switch (status) {
    case 'completed': return 'success'
    case 'processing':
    case 'parsing':
    case 'chunking':
    case 'embedding':
    case 'pending': return ''
    case 'error': return 'danger'
    default: return 'info'
  }
}

/** 获取状态显示文本 */
function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    pending: '等待处理',
    parsing: '解析中',
    chunking: '分块中',
    embedding: '向量化中',
    completed: '已完成',
    error: '处理失败',
  }
  return labels[status] || status
}

/** 搜索输入变化（防抖） */
function onSearchInput() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    store.page = 1
    store.fetchDocuments()
  }, 300)
}

/** 分页变化 */
function onPageChange(newPage: number) {
  store.page = newPage
  store.fetchDocuments()
}

/** 每页数量变化 */
function onSizeChange(newSize: number) {
  store.pageSize = newSize
  store.page = 1
  store.fetchDocuments()
}

/** 自定义上传处理 */
async function handleUpload(options: { file: File }) {
  const result = await store.upload(options.file)
  if (result) {
    ElMessage.success(`文档 "${result.filename}" 上传成功，正在处理...`)
    // 启动 SSE 进度监听
    listenProgress(result.id)
  } else {
    ElMessage.error('文档上传失败')
  }
}

/** 监听文档处理进度（SSE） */
function listenProgress(docId: number) {
  if (progressDocs.value.has(docId)) return
  progressDocs.value.add(docId)

  const token = localStorage.getItem('token')
  const url = documentsApi.getDocumentProgressUrl(docId)

  // 使用 fetch 实现 SSE（需要带 Authorization header）
  fetch(url, {
    headers: { Authorization: `Bearer ${token}` },
  }).then(async (response) => {
    if (!response.ok || !response.body) {
      progressDocs.value.delete(docId)
      return
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        try {
          const data = JSON.parse(line.slice(6))
          // 更新本地文档状态
          const doc = store.documents.find(d => d.id === docId)
          if (doc) {
            doc.status = data.stage === 'done' ? 'completed' : data.stage
          }
          if (data.stage === 'done' || data.stage === 'completed' || data.stage === 'error') {
            progressDocs.value.delete(docId)
            store.fetchDocuments() // 刷新列表获取最新数据
            if (data.stage === 'error') {
              ElMessage.error(`文档处理失败: ${data.message}`)
            } else {
              ElMessage.success(`文档处理完成: ${data.message}`)
            }
            return
          }
        } catch {
          // 忽略解析错误
        }
      }
    }
    progressDocs.value.delete(docId)
  }).catch(() => {
    progressDocs.value.delete(docId)
  })
}

/** 删除文档 */
async function handleDelete(doc: DocumentItem) {
  try {
    await ElMessageBox.confirm(
      `确定要删除文档 "${doc.filename}" 吗？删除后无法恢复。`,
      '删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    await store.removeDocument(doc.id)
    ElMessage.success('文档已删除')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete document:', error)
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  store.fetchDocuments()
})

// 监听搜索关键词变化（清空时立即触发）
watch(() => store.searchQuery, (newVal, oldVal) => {
  if (oldVal && !newVal) {
    store.page = 1
    store.fetchDocuments()
  }
})
</script>

<template>
  <div class="p-8 max-w-[1200px] mx-auto">
    <!-- 页面标题 -->
    <div class="text-center mb-8">
      <h1 class="text-2xl font-semibold text-slate-800 mb-2">文档管理</h1>
      <p class="text-sm text-slate-500">上传中医药文档，系统将自动解析并加入知识库</p>
    </div>

    <!-- 操作栏：搜索 + 上传 -->
    <div class="flex items-center justify-between mb-6 gap-4">
      <el-input
        v-model="store.searchQuery"
        placeholder="搜索文档名称..."
        clearable
        class="!w-[320px]"
        @input="onSearchInput"
      >
        <template #prefix>
          <Search :size="14" class="text-slate-400" />
        </template>
      </el-input>

      <el-upload
        :show-file-list="false"
        :http-request="handleUpload"
        accept=".pdf,.docx,.txt,.md"
        :disabled="store.isUploading"
      >
        <el-button type="primary" :loading="store.isUploading">
          {{ store.isUploading ? '上传中...' : '上传文档' }}
        </el-button>
      </el-upload>
    </div>

    <!-- 文档表格 -->
    <div class="bg-white rounded-xl border border-slate-200 overflow-hidden">
      <el-table
        :data="store.documents"
        v-loading="store.isLoading"
        stripe
        style="width: 100%"
        empty-text="暂无文档，点击上方按钮上传"
      >
        <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
        <el-table-column prop="file_type" label="类型" width="80" align="center">
          <template #default="{ row }">
            <span class="text-xs text-slate-500 uppercase">{{ row.file_type }}</span>
          </template>
        </el-table-column>
        <el-table-column label="大小" width="100" align="center">
          <template #default="{ row }">
            <span class="text-xs text-slate-500">{{ formatFileSize(row.file_size) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120" align="center">
          <template #default="{ row }">
            <el-tag
              :type="getStatusType(row.status)"
              size="small"
              effect="light"
            >
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="分块数" width="80" align="center">
          <template #default="{ row }">
            <span class="text-xs text-slate-600">{{ row.chunk_count }}</span>
          </template>
        </el-table-column>
        <el-table-column label="上传时间" width="170" align="center">
          <template #default="{ row }">
            <span class="text-xs text-slate-500">{{ formatTime(row.created_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              size="small"
              text
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="flex justify-center py-4 border-t border-slate-100" v-if="store.total > 0">
        <el-pagination
          v-model:current-page="store.page"
          v-model:page-size="store.pageSize"
          :total="store.total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="onPageChange"
          @size-change="onSizeChange"
        />
      </div>
    </div>
  </div>
</template>
