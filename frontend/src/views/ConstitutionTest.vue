<template>
  <div class="test-wrapper">
    <transition name="fade-scale" mode="out-in">
      <div v-if="!testStarted && !isFinished" class="mode-selector">
        <div class="selector-header">
          <div class="logo-icon"><Leaf :size="40" /></div>
          <h1>建立您的体质档案</h1>
          <p>请选择适合您的测评深度，以便小元为您提供精准建议</p>
        </div>

        <div class="mode-cards">
          <div class="mode-card simple" @click="startTest('simple')">
            <div class="card-tag">推荐</div>
            <div class="card-icon"><Zap :size="40" /></div>
            <div class="card-content">
              <h3>极速测评</h3>
              <p class="duration">约 1 分钟 · 9 题</p>
              <span class="desc">快速扫描体质倾向，适合初次体验</span>
            </div>
            <div class="card-arrow">开始测试 <ArrowRight :size="14" /></div>
          </div>

          <div class="mode-card pro" @click="startTest('pro')">
            <div class="card-icon"><GraduationCap :size="40" /></div>
            <div class="card-content">
              <h3>专业测评</h3>
              <p class="duration">约 5 分钟 · 60 题</p>
              <span class="desc">权威中医标准，生成深度健康报告</span>
            </div>
            <div class="card-arrow">开始测试 <ArrowRight :size="14" /></div>
          </div>
        </div>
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
                <ArrowRight :size="14" class="option-arrow" />
              </div>
            </div>

            <div class="card-footer">
              <button
                v-if="currentIndex > 0"
                class="btn-undo"
                @click="currentIndex--"
              >
                <ChevronLeft :size="14" /> 返回上一题
              </button>
              <button class="btn-exit" @click="testStarted = false">
                退出测试
              </button>
            </div>
          </div>
        </transition>
      </div>

      <div v-else class="display-container">
        <div v-if="resultConstitutions.length === 0" class="finish-card">
          <div class="finish-anim"><Sparkles :size="48" /></div>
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
            <div class="result-icon"><BarChart3 :size="48" /></div>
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
              <h4><Lightbulb :size="16" /> 小元的初步建议：</h4>
              <ul>
                <li>
                  <Coffee :size="14" /> <strong>饮食调理：</strong
                  >{{ getQuickAdvice(resultConstitutions[0]) }}
                </li>
                <li>
                  <CalendarDays :size="14" />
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
import { Message } from "../utils/message";
import Button from "../components/Button.vue";
import { Leaf, Zap, GraduationCap, ArrowRight, ChevronLeft, Sparkles, BarChart3, Lightbulb, Coffee, CalendarDays } from "lucide-vue-next";

const router = useRouter();
const route = useRoute();

const testStarted = ref(false);
const isFinished = ref(false);
const submitting = ref(false);
const mode = ref("simple");
const currentIndex = ref(0);
const answers = reactive({});
const resultConstitutions = ref([]);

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
};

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
  if (route.query.mode) {
    startTest(route.query.mode);
    return;
  }

  try {
    const res = await userApi.getProfile();
    const existing = res.data.constitutions || [];

    if (existing.length > 0) {
      resultConstitutions.value = existing;
      isFinished.value = true;
      testStarted.value = true;
    }
  } catch (err) {
    console.error("获取档案失败，请手动选择测评模式", err);
  }
});
</script>

<style scoped>
.test-wrapper {
  min-height: 100vh;
  background: radial-gradient(circle at top right, var(--brand-bg), var(--bg-page));
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 40px 20px;
}

.mode-selector {
  width: 100%;
  max-width: 700px;
}
.selector-header {
  text-align: center;
  margin-bottom: 40px;
}
.logo-icon {
  color: var(--brand);
  margin-bottom: 12px;
}
.selector-header h1 {
  font-size: 32px;
  color: var(--text-primary);
  margin: 0;
}
.selector-header p {
  color: var(--text-muted);
  margin-top: 8px;
}
.mode-cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
}
.mode-card {
  background: var(--bg-card);
  padding: 40px 30px;
  border-radius: var(--radius-xl);
  cursor: pointer;
  position: relative;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  box-shadow: var(--shadow-sm);
  border: 1px solid var(--gray-100);
}
.mode-card:hover {
  transform: translateY(-10px);
  box-shadow: var(--shadow-lg);
  border-color: var(--brand);
}
.card-tag {
  position: absolute;
  top: 16px;
  right: 16px;
  background: var(--brand);
  color: white;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
}
.card-icon {
  color: var(--brand);
  margin-bottom: 24px;
}
.card-content h3 {
  font-size: 20px;
  margin-bottom: 8px;
  color: var(--text-primary);
}
.duration {
  color: var(--brand);
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 8px;
}
.desc {
  color: var(--text-muted);
  font-size: 13px;
  line-height: 1.5;
}
.card-arrow {
  margin-top: 24px;
  font-weight: 600;
  color: var(--brand);
  opacity: 0;
  transition: opacity var(--transition-slow);
  display: flex;
  align-items: center;
  gap: 4px;
}
.mode-card:hover .card-arrow {
  opacity: 1;
}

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
  color: var(--text-muted);
}
.progress-bar {
  height: 6px;
  background: var(--border);
  border-radius: 3px;
  overflow: hidden;
}
.progress-inner {
  height: 100%;
  background: var(--brand);
  transition: width 0.4s;
}
.question-card {
  background: var(--bg-card);
  padding: 48px;
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  position: relative;
}
.q-type-badge {
  position: absolute;
  top: 24px;
  left: 48px;
  background: var(--brand-bg);
  color: var(--brand);
  padding: 4px 12px;
  border-radius: var(--radius);
  font-size: 12px;
  font-weight: 600;
}
.q-text {
  font-size: 24px;
  color: var(--text-primary);
  line-height: 1.4;
  margin: 20px 0 40px;
}
.option-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  background: var(--gray-50);
  border: 1px solid var(--gray-100);
  border-radius: var(--radius-lg);
  margin-bottom: 14px;
  cursor: pointer;
  transition: all 0.2s;
}
.option-item:hover {
  background: var(--brand);
  border-color: var(--brand);
  color: white;
  transform: scale(1.02);
}
.option-content {
  display: flex;
  align-items: center;
}
.option-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--gray-300);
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
.option-arrow {
  color: var(--text-muted);
}
.option-item:hover .option-arrow {
  color: white;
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
  color: var(--text-muted);
  font-size: 14px;
  cursor: pointer;
  transition: color var(--transition);
  display: flex;
  align-items: center;
  gap: 4px;
}
.btn-undo:hover {
  color: var(--brand);
}
.btn-exit:hover {
  color: var(--danger);
}

.display-container {
  width: 100%;
  display: flex;
  justify-content: center;
}
.finish-card,
.result-card {
  text-align: center;
  background: var(--bg-card);
  padding: 50px;
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  max-width: 550px;
  width: 100%;
}
.finish-anim {
  color: var(--brand);
  margin-bottom: 24px;
  animation: pulse 2s infinite;
}
.summary-box {
  background: var(--gray-50);
  padding: 16px;
  border-radius: var(--radius-lg);
  margin: 24px 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 14px;
  color: var(--text-muted);
}
.submit-btn,
.go-chat-btn {
  width: 100%;
  height: 54px;
  font-size: 18px;
  border-radius: var(--radius-lg) !important;
}

.result-header {
  margin-bottom: 30px;
}
.result-icon {
  color: var(--accent);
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
  background: var(--brand);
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
  background: var(--gray-50);
  border-radius: var(--radius-lg);
}
.analysis-text {
  font-size: 16px;
  color: var(--text-secondary);
  margin-bottom: 20px;
  line-height: 1.6;
}
.advice-box h4 {
  color: var(--brand-hover);
  margin-bottom: 12px;
  font-size: 17px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.advice-box ul {
  list-style: none;
  padding: 0;
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.8;
}
.advice-box li {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-bottom: 4px;
}
.advice-box li svg {
  margin-top: 4px;
  flex-shrink: 0;
  color: var(--brand);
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
  color: var(--text-muted);
  cursor: pointer;
  text-decoration: underline;
  font-size: 14px;
}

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
</style>
