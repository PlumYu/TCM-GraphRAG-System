<template>
  <div class="user-manager">
    <div class="page-header">
      <h2>用户管理</h2>
      <div class="search-bar">
        <input v-model="keyword" placeholder="搜索用户名..." class="search-input" @keyup.enter="search" />
        <button class="btn-search" @click="search">搜索</button>
      </div>
    </div>

    <div class="users-table">
      <table>
        <thead>
          <tr>
            <th style="width: 60px">ID</th>
            <th>用户名</th>
            <th>邮箱</th>
            <th style="width: 60px">性别</th>
            <th style="width: 80px">状态</th>
            <th style="width: 90px">管理员</th>
            <th style="width: 200px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="7" class="loading-cell">加载中...</td>
          </tr>
          <tr v-else-if="users.length === 0">
            <td colspan="7" class="empty-cell">暂无用户数据</td>
          </tr>
          <tr v-for="u in users" :key="u.id">
            <td>{{ u.id }}</td>
            <td>{{ u.username }}</td>
            <td>{{ u.email }}</td>
            <td>{{ u.gender }}</td>
            <td>
              <span class="status-tag" :class="u.is_active ? 'active' : 'inactive'">
                {{ u.is_active ? '正常' : '禁用' }}
              </span>
            </td>
            <td>
              <span class="role-tag" :class="u.is_superuser ? 'admin' : 'user'">
                {{ u.is_superuser ? '管理员' : '普通' }}
              </span>
            </td>
            <td class="action-cell">
              <button class="btn-action" @click="handleToggleAdmin(u)">
                {{ u.is_superuser ? '取消管理员' : '设为管理员' }}
              </button>
              <button class="btn-action" @click="handleToggleActive(u)">
                {{ u.is_active ? '禁用' : '启用' }}
              </button>
              <button class="btn-action" @click="openResetPassword(u)">重置密码</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 分页 -->
    <div class="pagination" v-if="total > pageSize">
      <button :disabled="page <= 1" @click="page--; loadUsers()">上一页</button>
      <span>第 {{ page }} / {{ Math.ceil(total / pageSize) }} 页</span>
      <button :disabled="page >= Math.ceil(total / pageSize)" @click="page++; loadUsers()">下一页</button>
    </div>

    <!-- 通用确认弹窗 -->
    <div class="modal-overlay" v-if="confirmModal.show" @click.self="confirmModal.show = false">
      <div class="modal-card">
        <h3>{{ confirmModal.title }}</h3>
        <p>{{ confirmModal.message }}</p>
        <div class="modal-actions">
          <button class="btn-cancel" @click="confirmModal.show = false">取消</button>
          <button class="btn-confirm" @click="confirmModal.onConfirm">确定</button>
        </div>
      </div>
    </div>

    <!-- 重置密码弹窗 -->
    <div class="modal-overlay" v-if="resetModal.show" @click.self="resetModal.show = false">
      <div class="modal-card">
        <h3>重置密码</h3>
        <p class="modal-hint">为用户 <strong>{{ resetModal.username }}</strong> 设置新密码</p>
        <input v-model="resetModal.newPassword" type="password" placeholder="输入新密码" class="form-input" />
        <div class="modal-actions">
          <button class="btn-outline" @click="resetModal.show = false">取消</button>
          <button class="btn-primary" @click="confirmResetPassword" :disabled="!resetModal.newPassword">确认</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, reactive } from 'vue'
import request from '../../utils/request'
import { Message } from '../../utils/message'

const users = ref([])
const loading = ref(true)
const page = ref(1)
const pageSize = 20
const total = ref(0)
const keyword = ref('')

const confirmModal = reactive({
  show: false,
  title: '',
  message: '',
  onConfirm: () => {},
})

const resetModal = reactive({
  show: false,
  userId: null,
  username: '',
  newPassword: '',
})

const loadUsers = async () => {
  loading.value = true
  try {
    const res = await request.get('/admin/users', {
      params: { page: page.value, page_size: pageSize, keyword: keyword.value },
    })
    users.value = res.data.items
    total.value = res.data.total
  } catch (e) {
    console.error('Failed to load users:', e)
  } finally {
    loading.value = false
  }
}

const search = () => {
  page.value = 1
  loadUsers()
}

const handleToggleAdmin = (u) => {
  const action = u.is_superuser ? '取消管理员权限' : '设为管理员'
  confirmModal.title = '权限变更'
  confirmModal.message = `确定要${action}「${u.username}」吗？`
  confirmModal.onConfirm = async () => {
    try {
      await request.put(`/admin/users/${u.id}`, { is_superuser: !u.is_superuser })
      Message.success(`已${action}`)
      confirmModal.show = false
      await loadUsers()
    } catch (e) {
      console.error('Failed to toggle admin:', e)
    }
  }
  confirmModal.show = true
}

const handleToggleActive = (u) => {
  const action = u.is_active ? '禁用' : '启用'
  confirmModal.title = '状态变更'
  confirmModal.message = `确定要${action}用户「${u.username}」吗？`
  confirmModal.onConfirm = async () => {
    try {
      await request.put(`/admin/users/${u.id}`, { is_active: !u.is_active })
      Message.success(`用户已${action}`)
      confirmModal.show = false
      await loadUsers()
    } catch (e) {
      console.error('Failed to toggle active:', e)
    }
  }
  confirmModal.show = true
}

const openResetPassword = (u) => {
  resetModal.show = true
  resetModal.userId = u.id
  resetModal.username = u.username
  resetModal.newPassword = ''
}

const confirmResetPassword = async () => {
  if (!resetModal.newPassword) return
  try {
    await request.put(`/admin/users/${resetModal.userId}`, { password: resetModal.newPassword })
    Message.success('密码已重置')
    resetModal.show = false
  } catch (e) {
    console.error('Failed to reset password:', e)
  }
}

onMounted(loadUsers)
</script>

<style scoped>
.user-manager {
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

.search-bar {
  display: flex;
  gap: 8px;
}

.search-input {
  padding: 8px 14px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 14px;
  width: 200px;
  color: var(--text-main);
}

.search-input:focus {
  outline: none;
  border-color: var(--primary-color);
}

.btn-search {
  background: var(--primary-color);
  color: #fff;
  border: none;
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
}

.btn-search:hover {
  background: var(--primary-hover);
}

.users-table {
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
  padding: 12px 16px;
  font-size: 14px;
  color: var(--text-main);
  border-bottom: 1px solid var(--border-light);
}

.status-tag {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
}

.status-tag.active {
  background: #ecfdf5;
  color: #059669;
}

.status-tag.inactive {
  background: #fef2f2;
  color: #dc2626;
}

.role-tag {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}

.role-tag.admin {
  background: #fef3c7;
  color: #b45309;
}

.role-tag.user {
  background: var(--border-light);
  color: var(--text-light);
}

.action-cell {
  display: flex;
  gap: 6px;
}

.btn-action {
  background: none;
  border: 1px solid var(--border-color);
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-action:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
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
  width: 380px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15);
  text-align: center;
}

.modal-card h3 {
  margin: 0 0 12px 0;
  font-size: 18px;
  color: var(--text-main);
}

.modal-card p {
  margin: 0 0 24px 0;
  font-size: 14px;
  color: var(--text-secondary);
}

.modal-hint {
  font-size: 14px;
  color: var(--text-secondary);
  margin: 0 0 20px 0;
  text-align: left;
}

.form-input {
  width: 100%;
  padding: 10px 14px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 14px;
  color: var(--text-main);
  box-sizing: border-box;
}

.form-input:focus {
  outline: none;
  border-color: var(--primary-color);
}

.modal-actions {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin-top: 20px;
}

.btn-cancel {
  background: #fff;
  border: 1px solid var(--border-color);
  padding: 8px 24px;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  color: var(--text-secondary);
}

.btn-cancel:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.btn-confirm {
  background: var(--tcm-red, #c0392b);
  color: #fff;
  border: none;
  padding: 8px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.btn-confirm:hover {
  opacity: 0.9;
}

.btn-primary {
  background: var(--primary-color);
  color: #fff;
  border: none;
  padding: 8px 20px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.btn-primary:hover {
  background: var(--primary-hover);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-outline {
  background: #fff;
  color: var(--text-secondary);
  border: 1px solid var(--border-color);
  padding: 8px 20px;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
}

.btn-outline:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}
</style>
