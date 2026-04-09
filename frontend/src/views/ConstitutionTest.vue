<template>
  <div class="test-wrapper">
    <transition name="fade-scale" mode="out-in">
      <div v-if="!testStarted && !isFinished && !tongueAnalyzing && !tongueResult" class="mode-selector">
        <div class="selector-header">
          <div class="logo-icon">🌿</div>
          <h1>建立您的体质档案</h1>
          <p>请选择适合您的测评深度，以便小元为您提供精准建议</p>
        </div>

        <div class="mode-cards">
          <div class="mode-card simple" @click="startTest('simple')">
            <div class="card-tag">推荐</div>
            <div class="card-icon">⚡</div>
            <div class="card-content">
              <h3>极速测评</h3>
              <p class="duration">约 1 分钟 · 9 题</p>
              <span class="desc">快速扫描体质倾向，适合初次体验</span>
            </div>
            <div class="card-arrow">开始测试 →</div>
          </div>

          <div class="mode-card pro" @click="startTest('pro')">
            <div class="card-icon">🎓</div>
            <div class="card-content">
              <h3>专业测评</h3>
              <p class="duration">约 5 分钟 · 60 题</p>
              <span class="desc">权威中医标准，生成深度健康报告</span>
            </div>
            <div class="card-arrow">开始测试 →</div>
          </div>

          <div class="mode-card tongue" @click="triggerTongueUpload">
            <div class="card-tag tongue-tag">AI 视觉</div>
            <div class="card-icon">📷</div>
            <div class="card-content">
              <h3>舌诊测体质</h3>
              <p class="duration">拍照即出 · 秒级分析</p>
              <span class="desc">上传舌头照片，AI 视觉大模型智能辨识体质</span>
            </div>
            <div class="card-arrow">上传照片 →</div>
          </div>
        </div>

        <input
          ref="tongueFileInput"
          type="file"
          accept="image/*"
          style="display: none"
          @change="handleTongueFile"
        />
      </div>

      <div v-else-if="testStarted && !isFinished" class="test-container">
        <div class="progress-section">
          <div class="progress-info">
            <span class="mode-label">{{ modeName }}</span>
            <span class="step-count"
              >第 {{ currentIndex + 1 }} / {{ questions.length }} 题</span
            >
          </div>
          <div class="progress-bar">
            <div
              class="progress-inner"
              :style="{ width: progress + '%' }"
            ></div>
          </div>
        </div>

        <transition name="slide-fade" mode="out-in">
          <div :key="currentIndex" class="question-card">
            <div class="q-type-badge">{{ currentQuestion.type }}</div>
            <h2 class="q-text">{{ currentQuestion.q }}</h2>

            <div class="options-group">
              <div
                v-for="(label, score) in scoreMap"
                :key="score"
                class="option-item"
                @click="handleSelect(score)"
              >
                <div class="option-content">
                  <span class="option-dot"></span>
                  <span class="option-label">{{ label }}</span>
                </div>
                <span class="option-arrow">→</span>
              </div>
            </div>

            <div class="card-footer">
              <button
                v-if="currentIndex > 0"
                class="btn-undo"
                @click="currentIndex--"
              >
                ← 返回上一题
              </button>
              <button class="btn-exit" @click="testStarted = false">
                退出测试
              </button>
            </div>
          </div>
        </transition>
      </div>

      <div v-else-if="tongueAnalyzing" class="display-container">
        <div class="finish-card">
          <div class="finish-anim">🔍</div>
          <h2>AI 舌诊分析中…</h2>
          <p>Qwen-VL 视觉大模型正在识别您的舌象特征，请稍候</p>
          <div class="loading-dots">
            <span></span><span></span><span></span>
          </div>
        </div>
      </div>

      <div v-else-if="tongueResult" class="display-container">
        <div class="result-card">
          <div class="result-header">
            <div class="result-icon">{{ tongueValid ? '👅' : '⚠️' }}</div>
            <h2>{{ tongueValid ? '舌诊体质报告' : '图片识别提示' }}</h2>
            <div v-if="tongueValid && resultConstitutions.length" class="tag-group">
              <span
                v-for="tag in resultConstitutions"
                :key="tag"
                class="res-tag"
              >
                {{ tag }}
              </span>
            </div>
          </div>

          <div class="result-body tongue-analysis">
            <div v-html="renderedTongueResult"></div>
          </div>

          <div v-if="tongueValid && resultConstitutions.length" class="confirm-section">
            <p class="confirm-hint">是否将此结果更新为您的体质档案？</p>
            <div class="confirm-buttons">
              <Button class="confirm-btn" :loading="tongueSaving" @click="confirmTongueSave">
                确认更新档案
              </Button>
              <button class="reject-btn" @click="resetTest">
                放弃，重新测评
              </button>
            </div>
          </div>

          <div v-else class="result-footer">
            <p class="invalid-hint">请上传清晰的舌头正面照片以获得准确分析</p>
            <button class="retest-link" @click="resetTest">重新上传</button>
          </div>
        </div>
      </div>

      <div v-else class="display-container">
        <div v-if="resultConstitutions.length === 0" class="finish-card">
          <div class="finish-anim">✨</div>
          <h2>测评已完成！</h2>
          <p>小元已为您整理好答卷，点击下方按钮生成您的专属中医画像。</p>
          <div class="summary-box">
            <span>测评类型：{{ modeName }}</span>
            <span>有效回答：{{ questions.length }} 题</span>
          </div>
          <Button class="submit-btn" :loading="submitting" @click="doSubmit">
            生成测评结果
          </Button>
        </div>

        <div v-else class="result-card">
          <div class="result-header">
            <div class="result-icon">📊</div>
            <h2>测评报告已生成</h2>
            <div class="tag-group">
              <span
                v-for="tag in resultConstitutions"
                :key="tag"
                class="res-tag"
              >
                {{ tag }}
              </span>
            </div>
          </div>

          <div class="result-body">
            <p class="analysis-text">
              根据您的回答，小元分析出您的主导体质倾向为
              <strong>{{ resultConstitutions[0] }}</strong
              >。
            </p>
            <div class="advice-box">
              <h4>💡 小元的初步建议：</h4>
              <ul>
                <li>
                  🍵 <strong>饮食调理：</strong
                  >{{ getQuickAdvice(resultConstitutions[0]) }}
                </li>
                <li>
                  📅
                  <strong>深度咨询：</strong
                  >您可以回到首页直接询问小元有关该体质的详细调理方案。
                </li>
              </ul>
            </div>
          </div>

          <div class="result-footer">
            <Button @click="router.push('/')" size="large" class="go-chat-btn">
              开启中医 AI 对话
            </Button>
            <button class="retest-link" @click="resetTest">重新测评</button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { SimpleQuestions, ProQuestions } from "../utils/tcmQuestions";
import { userApi } from "../api/user";
import { tongueApi } from "../api/tongue";
import { Message } from "../utils/message";
import Button from "../components/Button.vue";

const router = useRouter();
const route = useRoute();

// 状态控制
const testStarted = ref(false);
const isFinished = ref(false);
const submitting = ref(false);
const mode = ref("simple");
const currentIndex = ref(0);
const answers = reactive({});
const resultConstitutions = ref([]); // 🌟 新增：存储结果数据
const tongueAnalyzing = ref(false);
const tongueResult = ref("");
const tongueFileInput = ref(null);
const tongueValid = ref(false);
const tongueSaving = ref(false);

// 计算属性逻辑
const questions = computed(() =>
  mode.value === "pro" ? ProQuestions : SimpleQuestions,
);

const currentQuestion = computed(() => {
  if (!questions.value || questions.value.length === 0)
    return { q: "", type: "" };
  return questions.value[currentIndex.value];
});

const modeName = computed(() => (mode.value === "pro" ? "专业版" : "极速版"));

const progress = computed(() => {
  const total = questions.value ? questions.value.length : 1;
  return ((currentIndex.value + 1) / total) * 100;
});

const scoreMap = { 1: "没有", 2: "很少", 3: "有时", 4: "经常", 5: "总是" };

// 核心行为
const startTest = (m) => {
  mode.value = m;
  testStarted.value = true;
  currentIndex.value = 0;
  isFinished.value = false;
  resultConstitutions.value = [];
  Object.keys(answers).forEach((key) => delete answers[key]);
};

const handleSelect = (score) => {
  const qId = currentQuestion.value.id;
  answers[qId] = parseInt(score);
  if (currentIndex.value < questions.value.length - 1) {
    setTimeout(() => {
      currentIndex.value++;
    }, 150);
  } else {
    isFinished.value = true;
  }
};

const doSubmit = async () => {
  submitting.value = true;
  try {
    const res = await userApi.updateConstitution({
      mode: mode.value,
      answers: answers,
    });
    // 🌟 获取后端返回的体质数组
    resultConstitutions.value = res.data;
    Message.success("体质档案同步成功！");
  } catch (err) {
    Message.error("同步失败，请检查网络");
  } finally {
    submitting.value = false;
  }
};

const resetTest = () => {
  testStarted.value = false;
  isFinished.value = false;
  resultConstitutions.value = [];
  tongueAnalyzing.value = false;
  tongueResult.value = "";
};

// 舌诊测体质
const triggerTongueUpload = () => {
  tongueFileInput.value?.click();
};

const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB

const handleTongueFile = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  e.target.value = "";

  if (file.size > MAX_FILE_SIZE) {
    Message.error("图片大小不能超过 10MB，请压缩后重试");
    return;
  }

  tongueAnalyzing.value = true;
  tongueResult.value = "";
  resultConstitutions.value = [];

  try {
    const res = await tongueApi.constitutionTest(file);
    const data = res.data;
    tongueValid.value = data.valid;
    resultConstitutions.value = data.constitutions || [];
    tongueResult.value = data.analysis || "";
  } catch (err) {
    Message.error("舌诊分析失败，请检查网络或重试");
    tongueResult.value = "";
  } finally {
    tongueAnalyzing.value = false;
  }
};

const confirmTongueSave = async () => {
  tongueSaving.value = true;
  try {
    await tongueApi.constitutionSave(resultConstitutions.value);
    Message.success("体质档案已更新！");
    // 刷新页面，由 onMounted 从数据库加载最新档案并展示
    router.go(0);
  } catch (err) {
    Message.error("档案保存失败，请重试");
  } finally {
    tongueSaving.value = false;
  }
};

// 简易 Markdown → HTML（处理加粗、标题、列表）
const renderedTongueResult = computed(() => {
  if (!tongueResult.value) return "";
  return tongueResult.value
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/^### (.+)$/gm, '<h4 style="margin:12px 0 6px;color:#059669">$1</h4>')
    .replace(/^## (.+)$/gm, '<h3 style="margin:14px 0 8px;color:#059669">$1</h3>')
    .replace(/^# (.+)$/gm, '<h3 style="margin:16px 0 8px;color:#059669">$1</h3>')
    .replace(/^- (.+)$/gm, "<li>$1</li>")
    .replace(/^(\d+)\. (.+)$/gm, "<li>$2</li>")
    .replace(/\n/g, "<br>");
});

// 调理建议快速映射
const getQuickAdvice = (type) => {
  const advices = {
    气虚质: "宜食益气健脾之物，如大枣、山药。避免过劳。",
    阳虚质: "宜温补忌清苦，可食生姜、羊肉，注意下肢保暖。",
    阴虚质: "多吃鸭肉、百合等滋阴之物，不宜熬夜，忌辛辣。",
    痰湿质: "少吃甜食、油炸食品，加强户外运动排汗。",
    湿热质: "宜清热祛湿，多食赤小豆、薏苡仁，忌烟酒。",
    血瘀质: "可饮山楂茶，保持心情愉快，避免久坐不移。",
    气郁质: "宜行气解郁，多喝薄荷、玫瑰花茶，多户外郊游。",
    特禀质: "饮食清淡，远离过敏原，增强体质以御外邪。",
    平和质: "体质绝佳！保持现有规律作息与平和心态即可。",
    倾向气郁质: "最近思虑可能较多，可以尝试深呼吸或向小元倾诉。",
  };
  return advices[type] || "具体调理方案已在档案中更新，快去问问小元吧！";
};

onMounted(async () => {
  // 1. 如果 URL 强制带了 mode，直接开始测
  if (route.query.mode) {
    startTest(route.query.mode);
    return;
  }

  // 2. 否则，先去后端拉一下用户现有的体质档案
  try {
    const res = await userApi.getProfile();
    // 假设后端返回的数据在 res.data.constitutions
    const existing = res.data.constitutions || [];

    if (existing.length > 0) {
      // 🌟 重点：如果已经有体质了，直接展示结果卡片
      resultConstitutions.value = existing;
      isFinished.value = true;
      testStarted.value = true; // 为了跳过模式选择界面
    }
  } catch (err) {
    console.error("获取档案失败，请手动选择测评模式", err);
  }
});
</script>

<style scoped>
/* 保持原有 test-wrapper 相关样式 */
.test-wrapper {
  min-height: 100vh;
  background: radial-gradient(circle at top right, #f0fdf4, var(--bg-color));
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 40px 20px;
}

/* 模式选择样式保持不变 */
.mode-selector {
  width: 100%;
  max-width: 900px;
}
.selector-header {
  text-align: center;
  margin-bottom: 40px;
}
.logo-icon {
  font-size: 48px;
  margin-bottom: 12px;
}
.selector-header h1 {
  font-size: 32px;
  color: var(--text-main);
  margin: 0;
}
.selector-header p {
  color: var(--text-light);
  margin-top: 8px;
}
.mode-cards {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 24px;
}
.mode-card {
  background: white;
  padding: 40px 30px;
  border-radius: 28px;
  cursor: pointer;
  position: relative;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.03);
  border: 1px solid var(--border-light);
}
.mode-card:hover {
  transform: translateY(-10px);
  box-shadow: 0 25px 40px rgba(0, 0, 0, 0.08);
  border-color: #10b981;
}
.card-tag {
  position: absolute;
  top: 16px;
  right: 16px;
  background: #10b981;
  color: white;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
}
.card-icon {
  font-size: 48px;
  margin-bottom: 24px;
}
.card-content h3 {
  font-size: 20px;
  margin-bottom: 8px;
  color: var(--text-main);
}
.duration {
  color: #10b981;
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 8px;
}
.desc {
  color: var(--text-light);
  font-size: 13px;
  line-height: 1.5;
}
.card-arrow {
  margin-top: 24px;
  font-weight: 600;
  color: #10b981;
  opacity: 0;
  transition: opacity 0.3s;
}
.mode-card:hover .card-arrow {
  opacity: 1;
}

/* 答题区域样式保持不变 */
.test-container {
  width: 100%;
  max-width: 550px;
}
.progress-section {
  margin-bottom: 30px;
}
.progress-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  font-size: 14px;
  color: var(--text-light);
}
.progress-bar {
  height: 6px;
  background: var(--border-color);
  border-radius: 3px;
  overflow: hidden;
}
.progress-inner {
  height: 100%;
  background: #10b981;
  transition: width 0.4s;
}
.question-card {
  background: white;
  padding: 48px;
  border-radius: 32px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.04);
  position: relative;
}
.q-type-badge {
  position: absolute;
  top: 24px;
  left: 48px;
  background: #f0fdf4;
  color: #10b981;
  padding: 4px 12px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 600;
}
.q-text {
  font-size: 24px;
  color: var(--text-main);
  line-height: 1.4;
  margin: 20px 0 40px;
}
.option-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  background: var(--bg-color);
  border: 1px solid var(--border-light);
  border-radius: 20px;
  margin-bottom: 14px;
  cursor: pointer;
  transition: all 0.2s;
}
.option-item:hover {
  background: #10b981;
  border-color: #10b981;
  color: white;
  transform: scale(1.02);
}
.option-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--border-color);
  margin-right: 12px;
  display: inline-block;
}
.option-item:hover .option-dot {
  background: white;
}
.option-label {
  font-size: 16px;
  font-weight: 500;
}
.card-footer {
  display: flex;
  justify-content: space-between;
  margin-top: 32px;
}
.btn-undo,
.btn-exit {
  background: none;
  border: none;
  color: var(--text-light);
  font-size: 14px;
  cursor: pointer;
  transition: color 0.2s;
}
.btn-undo:hover {
  color: #10b981;
}
.btn-exit:hover {
  color: #ef4444;
}

/* 🌟 结果展示页面样式 (New) */
.display-container {
  width: 100%;
  display: flex;
  justify-content: center;
}
.finish-card,
.result-card {
  text-align: center;
  background: white;
  padding: 50px;
  border-radius: 32px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.06);
  max-width: 550px;
  width: 100%;
}
.finish-anim {
  font-size: 64px;
  margin-bottom: 24px;
  animation: pulse 2s infinite;
}
.summary-box {
  background: var(--bg-color);
  padding: 16px;
  border-radius: 16px;
  margin: 24px 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 14px;
  color: var(--text-light);
}
.submit-btn,
.go-chat-btn {
  width: 100%;
  height: 54px;
  font-size: 18px;
  border-radius: 16px !important;
}

.result-header {
  margin-bottom: 30px;
}
.result-icon {
  font-size: 60px;
  margin-bottom: 16px;
}
.tag-group {
  display: flex;
  justify-content: center;
  gap: 10px;
  margin-top: 15px;
  flex-wrap: wrap;
}
.res-tag {
  background: #10b981;
  color: white;
  padding: 6px 16px;
  border-radius: 20px;
  font-weight: bold;
  font-size: 15px;
}

.result-body {
  margin: 30px 0;
  text-align: left;
  padding: 24px;
  background: var(--bg-color);
  border-radius: 20px;
}
.analysis-text {
  font-size: 16px;
  color: var(--text-main);
  margin-bottom: 20px;
  line-height: 1.6;
}
.advice-box h4 {
  color: #059669;
  margin-bottom: 12px;
  font-size: 17px;
}
.advice-box ul {
  list-style: none;
  padding: 0;
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.8;
}

.result-footer {
  display: flex;
  flex-direction: column;
  gap: 15px;
  margin-top: 30px;
}
.retest-link {
  background: none;
  border: none;
  color: var(--text-light);
  cursor: pointer;
  text-decoration: underline;
  font-size: 14px;
}

/* 动画样式保持不变 */
@keyframes pulse {
  0% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.1);
  }
  100% {
    transform: scale(1);
  }
}
.fade-scale-enter-active,
.fade-scale-leave-active {
  transition: all 0.5s ease;
}
.fade-scale-enter-from,
.fade-scale-leave-to {
  opacity: 0;
  transform: scale(0.95);
}
.slide-fade-enter-active {
  transition: all 0.3s ease-out;
}
.slide-fade-leave-active {
  transition: all 0.2s ease-in;
}
.slide-fade-enter-from {
  transform: translateX(20px);
  opacity: 0;
}
.slide-fade-leave-to {
  transform: translateX(-20px);
  opacity: 0;
}

/* 舌诊卡片 */
.mode-card.tongue:hover {
  border-color: #8b5cf6;
}
.tongue-tag {
  background: #8b5cf6 !important;
}
.loading-dots {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-top: 24px;
}
.loading-dots span {
  width: 10px;
  height: 10px;
  background: #10b981;
  border-radius: 50%;
  animation: dotBounce 1.4s infinite ease-in-out both;
}
.loading-dots span:nth-child(1) { animation-delay: 0s; }
.loading-dots span:nth-child(2) { animation-delay: 0.2s; }
.loading-dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes dotBounce {
  0%, 80%, 100% { transform: scale(0.4); opacity: 0.3; }
  40% { transform: scale(1); opacity: 1; }
}
.tongue-analysis {
  text-align: left;
  line-height: 1.8;
  font-size: 14px;
  max-height: 400px;
  overflow-y: auto;
}

.confirm-section {
  margin-top: 30px;
  text-align: center;
}
.confirm-hint {
  font-size: 15px;
  color: var(--text-main);
  margin-bottom: 16px;
  font-weight: 500;
}
.confirm-buttons {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.confirm-btn {
  width: 100%;
  height: 50px;
  font-size: 17px;
  border-radius: 16px !important;
}
.reject-btn {
  background: none;
  border: 1px solid var(--border-color);
  color: var(--text-light);
  padding: 12px;
  border-radius: 16px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}
.reject-btn:hover {
  border-color: #ef4444;
  color: #ef4444;
}
.invalid-hint {
  color: var(--text-light);
  font-size: 14px;
  margin-bottom: 16px;
}
</style>
