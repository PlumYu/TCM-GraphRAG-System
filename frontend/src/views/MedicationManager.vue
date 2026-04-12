<template>
  <div class="medication-page">
    <div class="page-header">
      <h1>用药管理</h1>
      <p class="page-desc">登记当前正在服用的药物，AI 问诊时将自动进行联合用药安全检测</p>
    </div>

    <!-- Current Medications -->
    <div class="section-card">
      <h3 class="section-title">当前用药列表</h3>

      <div class="med-list" v-if="medications.length">
        <div v-for="(med, idx) in medications" :key="idx" class="med-item">
          <span class="med-name">{{ med }}</span>
          <button class="med-remove" @click="removeMed(idx)" title="移除">×</button>
        </div>
      </div>
      <div v-else class="empty-meds">
        <span class="empty-icon">&#128203;</span>
        <p>暂未登记用药，请在下方添加</p>
      </div>

      <!-- Add Medication -->
      <div class="add-area">
        <div class="add-input-wrap">
          <input
            v-model="newMedName"
            type="text"
            placeholder="输入药品名称搜索..."
            @keyup.enter="selectFirstHint"
          />
        </div>
        <div v-if="newMedName.trim() && !searchLoading && !searchHints.length" class="no-match">
          未找到匹配药品，请检查名称
        </div>
        <div v-if="searchLoading" class="search-status">搜索中...</div>
        <!-- Quick search suggestions -->
        <div v-if="searchHints.length" class="search-hints">
          <span
            v-for="hint in searchHints"
            :key="hint.id"
            class="hint-tag"
            @click="addMedDirect(hint.name)"
          >
            {{ hint.name }}
          </span>
        </div>
      </div>

      <button
        class="save-btn"
        :disabled="saving"
        @click="saveMedications"
        v-if="hasChanges"
      >
        {{ saving ? '保存中...' : '保存用药列表' }}
      </button>
    </div>

    <!-- Safety Check -->
    <div class="section-card">
      <h3 class="section-title">联合用药安全检测</h3>
      <p class="section-desc">输入计划新增的药品，与当前用药列表进行交叉检查</p>

      <div class="check-input-wrap">
        <input
          v-model="checkDrugName"
          type="text"
          placeholder="输入待检测药品名称搜索..."
          @keyup.enter="selectFirstCheckHint"
        />
      </div>
      <div v-if="checkDrugName.trim() && !checkSearchLoading && !checkSearchHints.length" class="no-match">
        未找到匹配药品，请检查名称
      </div>
      <div v-if="checkSearchLoading" class="search-status">搜索中...</div>
      <div v-if="checkSearchHints.length" class="search-hints check-search-hints">
        <span
          v-for="hint in checkSearchHints"
          :key="hint.id"
          class="hint-tag"
          @click="addCheckDrugDirect(hint.name)"
        >
          {{ hint.name }}
        </span>
      </div>

      <div class="check-drugs" v-if="checkDrugs.length">
        <span v-for="(d, idx) in checkDrugs" :key="idx" class="check-tag">
          {{ d }}
          <button class="tag-remove" @click="checkDrugs.splice(idx, 1)">×</button>
        </span>
      </div>

      <button
        class="check-btn"
        :disabled="!checkDrugs.length || !medications.length || checking"
        @click="doCheck"
      >
        {{ checking ? '检测中...' : '开始检测' }}
      </button>

      <!-- Check Results -->
      <div v-if="checkResult" class="check-results" :class="{ safe: checkResult.safe, unsafe: !checkResult.safe }">
        <div class="result-header">
          <span class="result-icon">{{ checkResult.safe ? '&#9989;' : '&#9888;&#65039;' }}</span>
          <span class="result-title">{{ checkResult.safe ? '检测通过，未发现安全隐患' : '检测到潜在风险' }}</span>
        </div>

        <!-- Conflicts -->
        <div v-if="checkResult.conflicts && checkResult.conflicts.length" class="result-section">
          <h4 class="result-label danger">配伍禁忌</h4>
          <div v-for="(c, idx) in checkResult.conflicts" :key="'c'+idx" class="result-item danger">
            <strong>{{ c.drug1 }}</strong> 与 <strong>{{ c.drug2 }}</strong>
            — <span class="conflict-type">{{ c.type }}</span>
            <p class="conflict-reason">{{ c.reason }}</p>
          </div>
        </div>

        <!-- Duplicate Ingredients -->
        <div v-if="checkResult.duplicate_ingredients && checkResult.duplicate_ingredients.length" class="result-section">
          <h4 class="result-label warning">重复成分风险</h4>
          <div v-for="(d, idx) in checkResult.duplicate_ingredients" :key="'d'+idx" class="result-item warning">
            <strong>{{ d.drug1 }}</strong> 与 <strong>{{ d.drug2 }}</strong>
            共享 {{ d.shared_count }} 种成分（相似度 {{ d.similarity }}%）
          </div>
        </div>

        <!-- Warnings -->
        <div v-if="checkResult.warnings && checkResult.warnings.length" class="result-section">
          <h4 class="result-label info">特殊人群提示</h4>
          <div v-for="(w, idx) in checkResult.warnings" :key="'w'+idx" class="result-item info">
            <strong>{{ w.drug }}</strong>：{{ w.tags.join('、') }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from "vue";
import { medicationApi } from "../api/medication";
import { drugsApi } from "../api/drugs";

const medications = ref([]);
const originalMeds = ref([]);
const newMedName = ref("");
const searchHints = ref([]);
const searchLoading = ref(false);
const saving = ref(false);
const hasChanges = ref(false);

const checkDrugName = ref("");
const checkDrugs = ref([]);
const checkSearchHints = ref([]);
const checkSearchLoading = ref(false);
const checking = ref(false);
const checkResult = ref(null);

let searchTimer = null;
let checkSearchTimer = null;

onMounted(async () => {
  try {
    const res = await medicationApi.getMedications();
    medications.value = res.data || [];
    originalMeds.value = [...medications.value];
  } catch (e) {
    console.error("获取用药列表失败:", e);
  }
});

watch(medications, () => {
  hasChanges.value = JSON.stringify(medications.value) !== JSON.stringify(originalMeds.value);
}, { deep: true });

watch(newMedName, (val) => {
  if (searchTimer) clearTimeout(searchTimer);
  if (!val.trim()) {
    searchHints.value = [];
    searchLoading.value = false;
    return;
  }
  searchLoading.value = true;
  searchTimer = setTimeout(async () => {
    try {
      const res = await drugsApi.list({ keyword: val, page: 1, page_size: 5 });
      searchHints.value = (res.data || []).filter(
        (d) => !medications.value.includes(d.name)
      );
    } catch {
      searchHints.value = [];
    } finally {
      searchLoading.value = false;
    }
  }, 300);
});

watch(checkDrugName, (val) => {
  if (checkSearchTimer) clearTimeout(checkSearchTimer);
  if (!val.trim()) {
    checkSearchHints.value = [];
    checkSearchLoading.value = false;
    return;
  }
  checkSearchLoading.value = true;
  checkSearchTimer = setTimeout(async () => {
    try {
      const res = await drugsApi.list({ keyword: val, page: 1, page_size: 5 });
      checkSearchHints.value = (res.data || []).filter(
        (d) => !checkDrugs.value.includes(d.name) && !medications.value.includes(d.name)
      );
    } catch {
      checkSearchHints.value = [];
    } finally {
      checkSearchLoading.value = false;
    }
  }, 300);
});

function selectFirstHint() {
  if (searchHints.value.length) {
    addMedDirect(searchHints.value[0].name);
  }
}

function addMedDirect(name) {
  if (!medications.value.includes(name)) {
    medications.value.push(name);
  }
  newMedName.value = "";
  searchHints.value = [];
}

function removeMed(idx) {
  medications.value.splice(idx, 1);
}

async function saveMedications() {
  saving.value = true;
  try {
    await medicationApi.updateMedications(medications.value);
    originalMeds.value = [...medications.value];
    hasChanges.value = false;
  } catch (e) {
    console.error("保存失败:", e);
  } finally {
    saving.value = false;
  }
}

function selectFirstCheckHint() {
  if (checkSearchHints.value.length) {
    addCheckDrugDirect(checkSearchHints.value[0].name);
  }
}

function addCheckDrugDirect(name) {
  if (!checkDrugs.value.includes(name) && !medications.value.includes(name)) {
    checkDrugs.value.push(name);
  }
  checkDrugName.value = "";
  checkSearchHints.value = [];
}

async function doCheck() {
  checking.value = true;
  checkResult.value = null;
  try {
    const res = await medicationApi.checkSafety(checkDrugs.value);
    checkResult.value = res.data;
  } catch (e) {
    console.error("检测失败:", e);
  } finally {
    checking.value = false;
  }
}
</script>

<style scoped>
.medication-page {
  padding: 32px 40px;
  max-width: 860px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 28px;
}

.page-header h1 {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 8px 0;
}

.page-desc {
  color: var(--text-light);
  font-size: 15px;
  margin: 0;
}

.section-card {
  background: #ffffff;
  border: 1px solid var(--border-color);
  border-radius: 14px;
  padding: 24px;
  margin-bottom: 20px;
}

.section-title {
  font-size: 17px;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 6px 0;
}

.section-desc {
  font-size: 13px;
  color: var(--text-light);
  margin: 0 0 16px 0;
}

/* Medication List */
.med-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
  margin-top: 14px;
}

.med-item {
  display: flex;
  align-items: center;
  gap: 6px;
  background: var(--primary-light);
  border: 1px solid var(--tcm-accent);
  border-radius: 8px;
  padding: 8px 12px;
}

.med-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--primary-hover);
}

.med-remove {
  width: 20px;
  height: 20px;
  border: none;
  background: var(--primary-light);
  color: var(--primary-color);
  border-radius: 50%;
  cursor: pointer;
  font-size: 14px;
  line-height: 1;
  transition: background 0.2s;
}

.med-remove:hover {
  background: var(--tcm-accent);
}

.empty-meds {
  text-align: center;
  padding: 24px;
  color: var(--text-light);
}

.empty-icon {
  font-size: 32px;
  display: block;
  margin-bottom: 8px;
}

.empty-meds p {
  font-size: 14px;
  margin: 0;
}

/* Add Area */
.add-area {
  margin-top: 12px;
}

.add-input-wrap,
.check-input-wrap {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.add-input-wrap input,
.check-input-wrap input {
  flex: 1;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 10px 14px;
  font-size: 14px;
  color: var(--text-main);
  outline: none;
  background: var(--bg-color);
  transition: border-color 0.2s;
}

.add-input-wrap input:focus,
.check-input-wrap input:focus {
  border-color: var(--primary-color);
  background: #fff;
}

.add-btn {
  padding: 10px 20px;
  background: var(--primary-color);
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.add-btn:hover:not(:disabled) {
  background: var(--primary-hover);
}

.add-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.search-hints {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.hint-tag {
  font-size: 13px;
  padding: 4px 12px;
  background: var(--border-light);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
}

.hint-tag:hover {
  background: var(--primary-light);
  border-color: var(--tcm-accent);
  color: var(--primary-hover);
}

.no-match {
  font-size: 13px;
  color: #dc2626;
  padding: 6px 2px;
}

.search-status {
  font-size: 13px;
  color: var(--text-light);
  padding: 6px 2px;
}

.save-btn {
  width: 100%;
  margin-top: 16px;
  padding: 12px;
  font-size: 15px;
  font-weight: 600;
  color: #fff;
  background: #10b981;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s;
}

.save-btn:hover:not(:disabled) {
  background: #059669;
}

.save-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Check Drugs */
.check-search-hints {
  margin-bottom: 16px;
}

.check-drugs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 12px;
}

.check-tag {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  padding: 4px 10px;
  background: #fef3c7;
  border: 1px solid #fcd34d;
  border-radius: 6px;
  color: #92400e;
  font-weight: 500;
}

.tag-remove {
  border: none;
  background: none;
  color: #b45309;
  cursor: pointer;
  font-size: 14px;
  padding: 0;
  line-height: 1;
}

.check-btn {
  width: 100%;
  padding: 12px;
  font-size: 15px;
  font-weight: 600;
  color: #fff;
  background: #f59e0b;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s;
}

.check-btn:hover:not(:disabled) {
  background: #d97706;
}

.check-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Check Results */
.check-results {
  margin-top: 20px;
  border-radius: 12px;
  padding: 20px;
  animation: fadeUp 0.3s ease;
}

.check-results.safe {
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
}

.check-results.unsafe {
  background: #fef2f2;
  border: 1px solid #fecaca;
}

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.result-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.result-icon {
  font-size: 20px;
}

.result-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-main);
}

.result-section {
  margin-top: 14px;
}

.result-label {
  font-size: 14px;
  font-weight: 700;
  margin: 0 0 8px 0;
  padding: 4px 10px;
  border-radius: 4px;
  display: inline-block;
}

.result-label.danger { background: #fee2e2; color: #dc2626; }
.result-label.warning { background: #fef3c7; color: #d97706; }
.result-label.info { background: var(--primary-light); color: var(--info-color); }

.result-item {
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 14px;
  color: var(--text-main);
  margin-bottom: 6px;
  line-height: 1.6;
}

.result-item.danger { background: #fff1f2; }
.result-item.warning { background: #fffbeb; }
.result-item.info { background: #f0f9ff; }

.conflict-type {
  font-weight: 700;
  color: #dc2626;
}

.conflict-reason {
  margin: 4px 0 0 0;
  font-size: 13px;
  color: var(--text-light);
}
</style>
