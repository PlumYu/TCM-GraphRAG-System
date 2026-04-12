<template>
  <div class="article-manager">
    <div class="page-header">
      <h2>内容管理</h2>
      <button class="btn-primary" @click="$router.push('/admin/articles/new')">+ 新建文章</button>
    </div>

    <div class="articles-table">
      <table>
        <thead>
          <tr>
            <th>标题</th>
            <th style="width: 90px">状态</th>
            <th style="width: 80px">浏览量</th>
            <th style="width: 140px">创建时间</th>
            <th style="width: 200px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="5" class="loading-cell">加载中...</td>
          </tr>
          <tr v-else-if="articles.length === 0">
            <td colspan="5" class="empty-cell">暂无文章，点击右上角创建第一篇吧</td>
          </tr>
          <tr v-for="item in articles" :key="item.id">
            <td>
              <div class="title-cell">
                <img v-if="item.cover_image" :src="item.cover_image" class="cover-thumb" />
                <span>{{ item.title }}</span>
              </div>
            </td>
            <td>
              <span class="status-tag" :class="item.status">
                {{ item.status === 'published' ? '已发布' : '草稿' }}
              </span>
            </td>
            <td>{{ item.view_count }}</td>
            <td>{{ formatDate(item.created_at) }}</td>
            <td>
              <div class="action-cell">
                <button class="btn-action" @click="toggleStatus(item)">
                  {{ item.status === 'published' ? '撤回' : '发布' }}
                </button>
                <button class="btn-action" @click="$router.push(`/admin/articles/${item.id}/edit`)">编辑</button>
                <button class="btn-action danger" @click="handleDelete(item)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 分页 -->
    <div class="pagination" v-if="total > pageSize">
      <button :disabled="page <= 1" @click="page--; loadArticles()">上一页</button>
      <span>第 {{ page }} / {{ Math.ceil(total / pageSize) }} 页</span>
      <button :disabled="page >= Math.ceil(total / pageSize)" @click="page++; loadArticles()">下一页</button>
    </div>

    <!-- 删除确认弹窗 -->
    <div class="modal-overlay" v-if="deleteModal.show" @click.self="deleteModal.show = false">
      <div class="modal-card">
        <h3>删除确认</h3>
        <p>确定要删除「{{ deleteModal.title }}」吗？此操作不可恢复。</p>
        <div class="modal-actions">
          <button class="btn-cancel" @click="deleteModal.show = false">取消</button>
          <button class="btn-confirm" @click="confirmDelete">确定删除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { articlesApi } from '../../api/articles'
import { Message } from '../../utils/message'

const articles = ref([])
const loading = ref(true)
const page = ref(1)
const pageSize = 20
const total = ref(0)

const deleteModal = reactive({
  show: false,
  id: null,
  title: '',
})

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const loadArticles = async () => {
  loading.value = true
  try {
    const res = await articlesApi.adminList({ page: page.value, page_size: pageSize })
    articles.value = res.data.items
    total.value = res.data.total
  } catch (e) {
    console.error('Failed to load articles:', e)
  } finally {
    loading.value = false
  }
}

const toggleStatus = async (item) => {
  const newStatus = item.status === 'published' ? 'draft' : 'published'
  try {
    await articlesApi.update(item.id, { status: newStatus })
    Message.success(newStatus === 'published' ? '文章已发布' : '文章已撤回')
    await loadArticles()
  } catch (e) {
    console.error('Failed to update status:', e)
  }
}

const handleDelete = (item) => {
  deleteModal.id = item.id
  deleteModal.title = item.title
  deleteModal.show = true
}

const confirmDelete = async () => {
  try {
    await articlesApi.delete(deleteModal.id)
    Message.success('文章已删除')
    deleteModal.show = false
    await loadArticles()
  } catch (e) {
    console.error('Failed to delete:', e)
  }
}

onMounted(loadArticles)
</script>

<style scoped>
.article-manager {
  padding: 40px 50px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-header h2 {
  margin: 0;
  font-size: 1.5rem;
  color: var(--text-main);
}

.btn-primary {
  background: var(--primary-color);
  color: #fff;
  border: none;
  padding: 10px 20px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.btn-primary:hover {
  background: var(--primary-hover);
}

.articles-table {
  background: #fff;
  border-radius: 12px;
  border: 1px solid var(--border-color);
  overflow: hidden;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--bg-color);
}

th {
  text-align: left;
  padding: 12px 16px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border-color);
}

td {
  padding: 14px 16px;
  font-size: 14px;
  color: var(--text-main);
  border-bottom: 1px solid var(--border-light);
}

.title-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.cover-thumb {
  width: 48px;
  height: 32px;
  border-radius: 4px;
  object-fit: cover;
  flex-shrink: 0;
}

.status-tag {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}

.status-tag.published {
  background: #ecfdf5;
  color: #059669;
}

.status-tag.draft {
  background: #fef3c7;
  color: #b45309;
}

.action-cell {
  display: flex;
  gap: 8px;
  white-space: nowrap;
}

.btn-action {
  background: none;
  border: 1px solid var(--border-color);
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-action:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.btn-action.danger:hover {
  border-color: var(--tcm-red);
  color: var(--tcm-red);
}

.loading-cell,
.empty-cell {
  text-align: center;
  padding: 40px 0 !important;
  color: var(--text-light);
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-top: 24px;
}

.pagination button {
  background: #fff;
  border: 1px solid var(--border-color);
  padding: 8px 16px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  color: var(--text-secondary);
  transition: all 0.2s;
}

.pagination button:hover:not(:disabled) {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.pagination button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.pagination span {
  font-size: 14px;
  color: var(--text-light);
}

/* 弹窗 */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}
.modal-card {
  background: #fff;
  border-radius: 16px;
  padding: 32px;
  width: 340px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15);
  text-align: center;
}
.modal-card h3 { margin: 0 0 12px; font-size: 18px; color: var(--text-main); }
.modal-card p { margin: 0 0 24px; font-size: 14px; color: var(--text-secondary); }
.modal-actions { display: flex; justify-content: center; gap: 12px; }
.btn-cancel {
  background: #fff; border: 1px solid var(--border-color); padding: 8px 24px;
  border-radius: 8px; font-size: 14px; cursor: pointer; color: var(--text-secondary);
}
.btn-cancel:hover { border-color: var(--primary-color); color: var(--primary-color); }
.btn-confirm {
  background: var(--tcm-red, #c0392b); color: #fff; border: none; padding: 8px 24px;
  border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer;
}
.btn-confirm:hover { opacity: 0.9; }
</style>
