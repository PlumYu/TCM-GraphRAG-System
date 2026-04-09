<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi } from '../api/admin'
import { userApi } from '../api/user'

/** 中药条目类型 */
interface DrugItem {
  id: number
  name: string
  ingredients: string | null
  functions: string | null
  specification: string | null
  character: string | null
  adverse_reactions: string | null
  precautions: string | null
  sync_status: string
}

// 权限状态（D-11: 使用 RBAC role 替代 is_superuser）
const isAdmin = ref(false)
const permissionChecked = ref(false)

// 列表状态
const drugs = ref<DrugItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const searchQuery = ref('')
const isLoading = ref(false)

// 弹窗状态
const dialogVisible = ref(false)
const dialogTitle = ref('新增中药')
const isEditMode = ref(false)
const editingId = ref<number | null>(null)
const isSubmitting = ref(false)

// 表单数据
const formData = reactive({
  name: '',
  ingredients: '',
  functions: '',
  character: '',
  specification: '',
  adverse_reactions: '',
  precautions: '',
  symptoms: [] as string[],
  ingredient_names: [] as string[],
})

// 标签输入临时变量
const symptomInput = ref('')
const ingredientNameInput = ref('')

/** 搜索防抖定时器 */
let searchTimer: ReturnType<typeof setTimeout> | null = null

/** 获取同步状态标签类型 */
function getSyncStatusType(status: string): string {
  switch (status) {
    case 'synced': return 'success'
    case 'neo4j_failed':
    case 'qdrant_failed': return 'warning'
    case 'partial': return 'danger'
    default: return 'info'
  }
}

/** 获取同步状态显示文本 */
function getSyncStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    synced: '已同步',
    neo4j_failed: 'Neo4j 失败',
    qdrant_failed: 'Qdrant 失败',
    partial: '部分同步',
  }
  return labels[status] || status
}

/** 检查当前用户是否为管理员（D-11: 基于 role 层级） */
async function checkPermission() {
  try {
    const res = await userApi.getProfile()
    const role = res.data?.role || 'patient'
    isAdmin.value = role === 'admin'
  } catch (error) {
    console.error('Failed to check permission:', error)
    isAdmin.value = false
  } finally {
    permissionChecked.value = true
  }
}

/** 加载中药列表 */
async function fetchDrugs() {
  isLoading.value = true
  try {
    const res = await adminApi.listAdminDrugs({
      page: page.value,
      page_size: pageSize.value,
      search: searchQuery.value || undefined,
    })
    drugs.value = res.drugs
    total.value = res.total
  } catch (error) {
    console.error('Failed to fetch drugs:', error)
    ElMessage.error('加载药品列表失败')
  } finally {
    isLoading.value = false
  }
}

/** 搜索输入变化（防抖） */
function onSearchInput() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    fetchDrugs()
  }, 300)
}

/** 分页变化 */
function onPageChange(newPage: number) {
  page.value = newPage
  fetchDrugs()
}

/** 每页数量变化 */
function onSizeChange(newSize: number) {
  pageSize.value = newSize
  page.value = 1
  fetchDrugs()
}

/** 重置表单 */
function resetForm() {
  formData.name = ''
  formData.ingredients = ''
  formData.functions = ''
  formData.character = ''
  formData.specification = ''
  formData.adverse_reactions = ''
  formData.precautions = ''
  formData.symptoms = []
  formData.ingredient_names = []
  symptomInput.value = ''
  ingredientNameInput.value = ''
}

/** 打开新增弹窗 */
function openCreateDialog() {
  isEditMode.value = false
  editingId.value = null
  dialogTitle.value = '新增中药'
  resetForm()
  dialogVisible.value = true
}

/** 打开编辑弹窗 */
function openEditDialog(drug: DrugItem) {
  isEditMode.value = true
  editingId.value = drug.id
  dialogTitle.value = '编辑中药'
  formData.name = drug.name
  formData.ingredients = drug.ingredients || ''
  formData.functions = drug.functions || ''
  formData.character = drug.character || ''
  formData.specification = drug.specification || ''
  formData.adverse_reactions = drug.adverse_reactions || ''
  formData.precautions = drug.precautions || ''
  formData.symptoms = []
  formData.ingredient_names = []
  dialogVisible.value = true
}

/** 添加症状标签 */
function addSymptom() {
  const val = symptomInput.value.trim()
  if (val && !formData.symptoms.includes(val)) {
    formData.symptoms.push(val)
  }
  symptomInput.value = ''
}

/** 移除症状标签 */
function removeSymptom(index: number) {
  formData.symptoms.splice(index, 1)
}

/** 添加成分名标签 */
function addIngredientName() {
  const val = ingredientNameInput.value.trim()
  if (val && !formData.ingredient_names.includes(val)) {
    formData.ingredient_names.push(val)
  }
  ingredientNameInput.value = ''
}

/** 移除成分名标签 */
function removeIngredientName(index: number) {
  formData.ingredient_names.splice(index, 1)
}

/** 提交表单（新增/编辑） */
async function submitForm() {
  if (!formData.name.trim()) {
    ElMessage.warning('药品名称不能为空')
    return
  }
  if (!formData.ingredients.trim()) {
    ElMessage.warning('成分不能为空')
    return
  }
  if (!formData.functions.trim()) {
    ElMessage.warning('功效不能为空')
    return
  }

  isSubmitting.value = true
  try {
    if (isEditMode.value && editingId.value !== null) {
      // 编辑模式：只传有值的字段
      const updateData: Record<string, unknown> = {}
      if (formData.name) updateData.name = formData.name
      if (formData.ingredients) updateData.ingredients = formData.ingredients
      if (formData.functions) updateData.functions = formData.functions
      if (formData.character) updateData.character = formData.character
      if (formData.specification) updateData.specification = formData.specification
      if (formData.adverse_reactions) updateData.adverse_reactions = formData.adverse_reactions
      if (formData.precautions) updateData.precautions = formData.precautions
      if (formData.symptoms.length > 0) updateData.symptoms = formData.symptoms
      if (formData.ingredient_names.length > 0) updateData.ingredient_names = formData.ingredient_names

      await adminApi.updateDrug(editingId.value, updateData)
      ElMessage.success('药品更新成功')
    } else {
      // 新增模式
      await adminApi.createDrug({
        name: formData.name,
        ingredients: formData.ingredients,
        functions: formData.functions,
        character: formData.character || undefined,
        specification: formData.specification || undefined,
        adverse_reactions: formData.adverse_reactions || undefined,
        precautions: formData.precautions || undefined,
        symptoms: formData.symptoms,
        ingredient_names: formData.ingredient_names,
      })
      ElMessage.success('药品创建成功')
    }
    dialogVisible.value = false
    fetchDrugs()
  } catch (error) {
    console.error('Failed to save drug:', error)
  } finally {
    isSubmitting.value = false
  }
}

/** 删除药品 */
async function handleDelete(drug: DrugItem) {
  try {
    await ElMessageBox.confirm(
      `确定要删除 "${drug.name}" 吗？该操作将同时从知识图谱和向量库中移除。`,
      '删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    const res = await adminApi.deleteDrug(drug.id)
    ElMessage.success(`药品已删除（同步状态: ${getSyncStatusLabel(res.sync_status)}）`)
    fetchDrugs()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete drug:', error)
      ElMessage.error('删除失败')
    }
  }
}

onMounted(async () => {
  await checkPermission()
  if (isAdmin.value) {
    fetchDrugs()
  }
})
</script>

<template>
  <div class="p-8 max-w-[1200px] mx-auto">
    <!-- 权限检查中 -->
    <div v-if="!permissionChecked" class="text-center py-20 text-slate-500">
      加载中...
    </div>

    <!-- 非管理员提示 -->
    <div v-else-if="!isAdmin" class="text-center py-20">
      <div class="text-5xl mb-4">&#x1F512;</div>
      <h2 class="text-xl font-semibold text-slate-700 mb-2">权限不足</h2>
      <p class="text-slate-500">此页面仅限管理员访问。如需管理权限，请联系系统管理员。</p>
    </div>

    <!-- 管理后台主体 -->
    <div v-else>
      <!-- 页面标题 -->
      <div class="text-center mb-8">
        <h1 class="text-2xl font-semibold text-slate-800 mb-2">中药管理后台</h1>
        <p class="text-sm text-slate-500">管理中药条目，变更同步至 MySQL、Neo4j 和 Qdrant 三库</p>
      </div>

      <!-- 操作栏：搜索 + 新增 -->
      <div class="flex items-center justify-between mb-6 gap-4">
        <el-input
          v-model="searchQuery"
          placeholder="搜索药品名称、成分、功效..."
          clearable
          class="!w-[360px]"
          @input="onSearchInput"
          @clear="() => { page = 1; fetchDrugs() }"
        >
          <template #prefix>
            <span class="text-slate-400">&#x1F50D;</span>
          </template>
        </el-input>

        <el-button type="primary" @click="openCreateDialog">
          + 新增中药
        </el-button>
      </div>

      <!-- 药品表格 -->
      <div class="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <el-table
          :data="drugs"
          v-loading="isLoading"
          stripe
          style="width: 100%"
          empty-text="暂无药品数据"
        >
          <el-table-column prop="id" label="ID" width="70" align="center" />
          <el-table-column prop="name" label="药品名称" width="140" show-overflow-tooltip />
          <el-table-column prop="functions" label="功效" min-width="200" show-overflow-tooltip />
          <el-table-column prop="ingredients" label="成分" min-width="180" show-overflow-tooltip />
          <el-table-column label="同步状态" width="120" align="center">
            <template #default="{ row }">
              <el-tag
                :type="getSyncStatusType(row.sync_status)"
                size="small"
                effect="light"
              >
                {{ getSyncStatusLabel(row.sync_status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="150" align="center" fixed="right">
            <template #default="{ row }">
              <el-button type="primary" size="small" text @click="openEditDialog(row)">
                编辑
              </el-button>
              <el-button type="danger" size="small" text @click="handleDelete(row)">
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 分页 -->
        <div class="flex justify-center py-4 border-t border-slate-100" v-if="total > 0">
          <el-pagination
            v-model:current-page="page"
            v-model:page-size="pageSize"
            :total="total"
            :page-sizes="[10, 20, 50]"
            layout="total, sizes, prev, pager, next"
            @current-change="onPageChange"
            @size-change="onSizeChange"
          />
        </div>
      </div>
    </div>

    <!-- 新增/编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="640px"
      destroy-on-close
    >
      <el-form label-width="100px" label-position="right">
        <el-form-item label="药品名称" required>
          <el-input v-model="formData.name" placeholder="如：感冒灵颗粒" />
        </el-form-item>
        <el-form-item label="成分" required>
          <el-input
            v-model="formData.ingredients"
            type="textarea"
            :rows="2"
            placeholder="药品主要成分"
          />
        </el-form-item>
        <el-form-item label="功效" required>
          <el-input
            v-model="formData.functions"
            type="textarea"
            :rows="2"
            placeholder="药品功效说明"
          />
        </el-form-item>
        <el-form-item label="性状">
          <el-input v-model="formData.character" placeholder="药品性状描述" />
        </el-form-item>
        <el-form-item label="规格">
          <el-input v-model="formData.specification" placeholder="药品规格" />
        </el-form-item>
        <el-form-item label="不良反应">
          <el-input
            v-model="formData.adverse_reactions"
            type="textarea"
            :rows="2"
            placeholder="已知不良反应"
          />
        </el-form-item>
        <el-form-item label="注意事项">
          <el-input
            v-model="formData.precautions"
            type="textarea"
            :rows="2"
            placeholder="用药注意事项"
          />
        </el-form-item>
        <el-form-item label="适应症状">
          <div class="flex flex-wrap gap-2 mb-2">
            <el-tag
              v-for="(symptom, index) in formData.symptoms"
              :key="index"
              closable
              @close="removeSymptom(index)"
            >
              {{ symptom }}
            </el-tag>
          </div>
          <div class="flex gap-2">
            <el-input
              v-model="symptomInput"
              placeholder="输入症状后回车"
              size="small"
              @keyup.enter="addSymptom"
            />
            <el-button size="small" @click="addSymptom">添加</el-button>
          </div>
        </el-form-item>
        <el-form-item label="成分名列表">
          <div class="flex flex-wrap gap-2 mb-2">
            <el-tag
              v-for="(name, index) in formData.ingredient_names"
              :key="index"
              closable
              type="success"
              @close="removeIngredientName(index)"
            >
              {{ name }}
            </el-tag>
          </div>
          <div class="flex gap-2">
            <el-input
              v-model="ingredientNameInput"
              placeholder="输入成分名后回车"
              size="small"
              @keyup.enter="addIngredientName"
            />
            <el-button size="small" @click="addIngredientName">添加</el-button>
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="isSubmitting" @click="submitForm">
          {{ isEditMode ? '保存修改' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>
