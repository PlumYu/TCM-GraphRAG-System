<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useAuthStore } from '../stores/authStore'
import { Leaf, ArrowRight } from 'lucide-vue-next'

const router = useRouter()
const authStore = useAuthStore()
const { constitution, constitutionNames } = storeToRefs(authStore)

// Constitution explanations (could be moved to a config file)
const constitutionInfo: Record<string, { characteristics: string; diet: string }> = {
  '气虚质': {
    characteristics: '容易疲乏，声音低弱，喜欢安静，容易感冒',
    diet: '宜食益气健脾食物，如山药、莲子、黄芪等'
  },
  '阳虚质': {
    characteristics: '畏寒怕冷，手足不温，喜热饮食，精神不振',
    diet: '宜食温阳食物，如羊肉、生姜、韭菜等'
  },
  '阴虚质': {
    characteristics: '手足心热，口燥咽干，喜冷饮，大便干燥',
    diet: '宜食滋阴食物，如银耳、百合、枸杞等'
  },
  '痰湿质': {
    characteristics: '体型肥胖，腹部肥满，口黏苔腻，胸闷痰多',
    diet: '宜食健脾利湿食物，如薏米、冬瓜、陈皮等'
  },
  '湿热质': {
    characteristics: '面垢油光，易生痤疮，口苦口干，身重困倦',
    diet: '宜食清热祛湿食物，如绿豆、苦瓜、莲藕等'
  },
  '血瘀质': {
    characteristics: '肤色晦暗，易有瘀斑，口唇暗淡，易烦躁',
    diet: '宜食活血化瘀食物，如山楂、桃仁、玫瑰花等'
  },
  '气郁质': {
    characteristics: '情绪低落，易焦虑抑郁，胸闷叹气，睡眠不佳',
    diet: '宜食疏肝理气食物，如玫瑰花、薄荷、佛手等'
  },
  '特禀质': {
    characteristics: '过敏体质，易对药物、食物过敏，易患鼻炎哮喘',
    diet: '宜食清淡均衡食物，避免过敏原'
  },
  '平和质': {
    characteristics: '体态适中，面色红润，精力充沛，睡眠良好',
    diet: '饮食均衡，保持良好的生活习惯'
  }
}

function goToConstitutionTest() {
  router.push('/constitution')
}
</script>

<template>
  <div class="profile-page">
    <div class="page-header">
      <h1>体质档案</h1>
      <p class="subtitle">了解您的中医体质，获取个性化养生建议</p>
    </div>

    <div class="constitution-section">
      <div v-if="constitution.length === 0" class="empty-state">
        <div class="empty-icon"><Leaf :size="40" /></div>
        <p>您还没有进行体质测评</p>
        <button class="primary-btn" @click="goToConstitutionTest">
          开始测评 <ArrowRight :size="14" />
        </button>
      </div>

      <template v-else>
        <div class="constitution-cards">
          <div
            v-for="c in constitution"
            :key="c.name"
            class="constitution-card"
          >
            <div class="card-header">
              <span class="constitution-name">{{ c.name }}</span>
              <span class="badge">主要体质</span>
            </div>
            <div class="card-body">
              <div class="info-item">
                <span class="label">特征：</span>
                <span class="value">{{ constitutionInfo[c.name]?.characteristics || c.description || '暂无详细描述' }}</span>
              </div>
              <div class="info-item">
                <span class="label">饮食建议：</span>
                <span class="value">{{ constitutionInfo[c.name]?.diet || '根据个人情况调整' }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="action-section">
          <button class="secondary-btn" @click="goToConstitutionTest">
            重新测评
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.profile-page {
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

.empty-state {
  text-align: center;
  padding: 48px 24px;
  background: var(--bg-card);
  border-radius: var(--radius-xl);
  border: 1px solid var(--border);
}

.empty-icon {
  color: var(--brand);
  margin-bottom: 16px;
}

.constitution-cards {
  display: grid;
  gap: 16px;
}

.constitution-card {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  overflow: hidden;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: var(--gray-50);
  border-bottom: 1px solid var(--border);
}

.constitution-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.badge {
  font-size: 12px;
  padding: 2px 8px;
  background: var(--accent-bg);
  color: var(--accent);
  border-radius: 4px;
  font-weight: 500;
}

.card-body {
  padding: 20px;
}

.info-item {
  margin-bottom: 12px;
}

.info-item:last-child {
  margin-bottom: 0;
}

.label {
  font-weight: 500;
  color: var(--text-secondary);
  font-size: 14px;
}

.value {
  color: var(--text-muted);
  font-size: 14px;
  line-height: 1.6;
}

.action-section {
  text-align: center;
  margin-top: 24px;
}

.primary-btn {
  background: var(--brand);
  color: white;
  border: none;
  padding: 12px 24px;
  border-radius: var(--radius);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background var(--transition);
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.primary-btn:hover {
  background: var(--brand-hover);
}

.secondary-btn {
  background: var(--bg-card);
  color: var(--brand);
  border: 1px solid var(--brand);
  padding: 12px 24px;
  border-radius: var(--radius);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all var(--transition);
}

.secondary-btn:hover {
  background: var(--brand-bg);
}
</style>
