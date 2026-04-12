<template>
  <div class="drug-manager">
    <div class="page-header">
      <h2>中药管理</h2>
      <div class="header-actions">
        <input type="file" ref="fileInput" accept=".csv" style="display:none" @change="handleImport" />
        <button class="btn-primary" @click="openAddModal">+ 新增药品</button>
        <button class="btn-outline" @click="$refs.fileInput.click()">批量导入 CSV</button>
        <input v-model="keyword" placeholder="搜索药品名称/成分..." class="search-input" @keyup.enter="page=1; loadDrugs()" />
      </div>
    </div>

    <div class="import-tip" v-if="importResult">
      {{ importResult }}
      <button class="tip-close" @click="importResult=''">×</button>
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>药品名称</th>
            <th>主要成分</th>
            <th>主治功能</th>
            <th style="width:120px">安全警告</th>
            <th style="width:120px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="5" class="center-cell">加载中...</td></tr>
          <tr v-else-if="!drugs.length"><td colspan="5" class="center-cell">暂无数据</td></tr>
          <tr v-for="d in drugs" :key="d.id">
            <td class="name-cell">{{ d.name }}</td>
            <td class="ellipsis-cell">{{ d.ingredients }}</td>
            <td class="ellipsis-cell">{{ d.functions }}</td>
            <td class="warn-cell">
              <span v-if="d.pregnancy_warning" class="warn-tag">孕</span>
              <span v-if="d.children_warning" class="warn-tag">童</span>
              <span v-if="d.elderly_warning" class="warn-tag">老</span>
              <span v-if="d.lactation_warning" class="warn-tag">乳</span>
              <span v-if="!d.pregnancy_warning && !d.children_warning && !d.elderly_warning && !d.lactation_warning" class="safe-tag">-</span>
            </td>
            <td>
              <div class="action-cell">
                <button class="btn-action danger" @click="handleDelete(d)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="pagination" v-if="total > pageSize">
      <button :disabled="page <= 1" @click="page--; loadDrugs()">上一页</button>
      <span>第 {{ page }} / {{ Math.ceil(total / pageSize) }} 页 (共{{ total }}条)</span>
      <button :disabled="page >= Math.ceil(total / pageSize)" @click="page++; loadDrugs()">下一页</button>
    </div>

    <!-- 删除确认弹窗 -->
    <div class="modal-overlay" v-if="delModal.show" @click.self="delModal.show=false">
      <div class="modal-card">
        <h3>删除确认</h3>
        <p>确定要删除「{{ delModal.name }}」吗？此操作不可恢复。</p>
        <div class="modal-actions">
          <button class="btn-cancel" @click="delModal.show=false">取消</button>
          <button class="btn-confirm" @click="confirmDelete">确定删除</button>
        </div>
      </div>
    </div>

    <!-- 新增药品弹窗 -->
    <div class="modal-overlay" v-if="addModal.show" @click.self="addModal.show=false">
      <div class="modal-card form-modal">
        <h3>新增药品</h3>
        <div class="form-group">
          <label>药品名称 <span class="required">*</span></label>
          <input v-model="addModal.form.name" placeholder="请输入药品名称" />
        </div>
        <div class="form-group">
          <label>主要成分 <span class="required">*</span></label>
          <textarea v-model="addModal.form.ingredients" placeholder="请输入主要成分" rows="2"></textarea>
        </div>
        <div class="form-group">
          <label>主治功能 <span class="required">*</span></label>
          <textarea v-model="addModal.form.functions" placeholder="请输入主治功能" rows="2"></textarea>
        </div>
        <div class="form-group">
          <label>性状</label>
          <input v-model="addModal.form.character" placeholder="请输入性状" />
        </div>
        <div class="form-group">
          <label>规格</label>
          <input v-model="addModal.form.specification" placeholder="请输入规格" />
        </div>
        <div class="form-group">
          <label>安全警告</label>
          <div class="checkbox-row">
            <label><input type="checkbox" v-model="addModal.form.pregnancy_warning" /> 孕妇</label>
            <label><input type="checkbox" v-model="addModal.form.children_warning" /> 儿童</label>
            <label><input type="checkbox" v-model="addModal.form.elderly_warning" /> 老年人</label>
            <label><input type="checkbox" v-model="addModal.form.lactation_warning" /> 哺乳期</label>
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn-cancel" @click="addModal.show=false">取消</button>
          <button class="btn-primary" @click="confirmAdd" :disabled="addModal.submitting">
            {{ addModal.submitting ? '提交中...' : '确定新增' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { adminDrugsApi } from '../../api/adminDrugs'
import { Message } from '../../utils/message'

const drugs = ref([])
const loading = ref(true)
const page = ref(1)
const pageSize = 20
const total = ref(0)
const keyword = ref('')
const importResult = ref('')
const delModal = reactive({ show: false, id: null, name: '' })

const emptyForm = () => ({
  name: '', ingredients: '', functions: '', character: '', specification: '',
  pregnancy_warning: false, children_warning: false, elderly_warning: false, lactation_warning: false,
})
const addModal = reactive({ show: false, submitting: false, form: emptyForm() })

function openAddModal() {
  Object.assign(addModal.form, emptyForm())
  addModal.submitting = false
  addModal.show = true
}

async function confirmAdd() {
  if (!addModal.form.name.trim()) return Message.error('请输入药品名称')
  if (!addModal.form.ingredients.trim()) return Message.error('请输入主要成分')
  if (!addModal.form.functions.trim()) return Message.error('请输入主治功能')
  addModal.submitting = true
  try {
    const res = await adminDrugsApi.create(addModal.form)
    Message.success(res.msg)
    addModal.show = false
    await loadDrugs()
  } catch (e) {
    Message.error(e?.response?.data?.detail || '新增失败')
  } finally {
    addModal.submitting = false
  }
}

async function loadDrugs() {
  loading.value = true
  try {
    const res = await adminDrugsApi.list({ page: page.value, page_size: pageSize, keyword: keyword.value })
    drugs.value = res.items
    total.value = res.total
  } catch (e) {
    console.error('加载药品失败:', e)
  } finally {
    loading.value = false
  }
}

async function handleImport(e) {
  const file = e.target.files[0]
  if (!file) return
  try {
    const res = await adminDrugsApi.importCsv(file)
    importResult.value = res.msg
    Message.success(res.msg)
    await loadDrugs()
  } catch (err) {
    Message.error('导入失败')
  }
  e.target.value = ''
}

function handleDelete(d) {
  delModal.id = d.id
  delModal.name = d.name
  delModal.show = true
}

async function confirmDelete() {
  try {
    await adminDrugsApi.delete(delModal.id)
    Message.success('已删除')
    delModal.show = false
    await loadDrugs()
  } catch (e) {
    console.error('删除失败:', e)
  }
}

onMounted(loadDrugs)
</script>

<style scoped>
.drug-manager {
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
.header-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}
.btn-outline {
  background: #fff;
  border: 1px solid var(--primary-color);
  color: var(--primary-color);
  padding: 8px 18px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}
.btn-outline:hover {
  background: var(--primary-color);
  color: #fff;
}
.search-input {
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 8px 14px;
  font-size: 14px;
  width: 220px;
  outline: none;
  color: var(--text-main);
  background: #fff;
}
.search-input:focus {
  border-color: var(--primary-color);
}
.import-tip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  border-radius: 8px;
  padding: 10px 16px;
  margin-bottom: 16px;
  font-size: 14px;
  color: #059669;
}
.tip-close {
  background: none;
  border: none;
  font-size: 18px;
  cursor: pointer;
  color: #059669;
}
.table-wrap {
  background: #fff;
  border-radius: 12px;
  border: 1px solid var(--border-color);
  overflow: hidden;
}
table { width: 100%; border-collapse: collapse; }
thead { background: var(--bg-color); }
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
.name-cell { font-weight: 600; white-space: nowrap; }
.ellipsis-cell {
  max-width: 220px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.warn-tag {
  display: inline-block;
  width: 22px; height: 22px;
  line-height: 22px;
  text-align: center;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 700;
  color: #fff;
  background: var(--tcm-red);
  margin-right: 2px;
}
.safe-tag { color: var(--text-light); }
.warn-cell { white-space: nowrap; }
.center-cell { text-align: center; padding: 40px 0 !important; color: var(--text-light); }
.action-cell { display: flex; gap: 8px; }
.btn-action {
  background: none;
  border: 1px solid var(--border-color);
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
}
.btn-action.danger:hover { border-color: var(--tcm-red); color: var(--tcm-red); }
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
.pagination button:hover:not(:disabled) { border-color: var(--primary-color); color: var(--primary-color); }
.pagination button:disabled { opacity: 0.4; cursor: not-allowed; }
.pagination span { font-size: 14px; color: var(--text-light); }
/* 弹窗 */
.modal-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center; z-index: 1000;
}
.modal-card {
  background: #fff; border-radius: 16px; padding: 32px; width: 340px;
  box-shadow: 0 20px 40px rgba(0,0,0,0.15); text-align: center;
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
  background: var(--tcm-red); color: #fff; border: none; padding: 8px 24px;
  border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer;
}
.btn-confirm:hover { opacity: 0.9; }

/* 新增药品表单弹窗 */
.form-modal {
  width: 480px;
  text-align: left;
  max-height: 80vh;
  overflow-y: auto;
}
.form-modal h3 { text-align: center; }
.form-group {
  margin-bottom: 14px;
}
.form-group label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.form-group .required { color: var(--tcm-red); }
.form-group input[type="text"],
.form-group input:not([type]),
.form-group textarea {
  width: 100%;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 14px;
  color: var(--text-main);
  outline: none;
  resize: vertical;
  box-sizing: border-box;
}
.form-group input:focus,
.form-group textarea:focus {
  border-color: var(--primary-color);
}
.checkbox-row {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}
.checkbox-row label {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
  font-weight: 400;
  color: var(--text-main);
  cursor: pointer;
}
.btn-primary {
  background: var(--primary-color);
  color: #fff;
  border: none;
  padding: 8px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}
.btn-primary:hover { background: var(--primary-hover); }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
