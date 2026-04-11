<template>
  <div class="markdown-body" v-html="renderedHtml"></div>
</template>

<script setup>
import { computed } from 'vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'

// 引入 GitHub 风格的排版 CSS（负责表格、列表、文字间距等）
import 'github-markdown-css/github-markdown-light.css'
// 引入代码高亮的主题（这里选了暗色主题，看起来更极客）
import 'highlight.js/styles/atom-one-dark.css'

const props = defineProps({
  content: {
    type: String,
    default: ''
  }
})

// 初始化 markdown-it，并配置 highlight.js
const md = new MarkdownIt({
  html: true,        // 允许在 Markdown 中写 HTML
  linkify: true,     // 自动识别链接
  breaks: true,      // 允许回车换行
  highlight: function (str, lang) {
    // 如果指定了语言，且 highlight.js 支持该语言
    if (lang && hljs.getLanguage(lang)) {
      try {
        return '<pre class="hljs"><code>' +
               hljs.highlight(str, { language: lang, ignoreIllegals: true }).value +
               '</code></pre>';
      } catch (__) {}
    }
    // 如果没有指定语言，使用默认转义
    return '<pre class="hljs"><code>' + md.utils.escapeHtml(str) + '</code></pre>';
  }
})

// 监听传入的 content 变化，动态渲染 HTML
const renderedHtml = computed(() => {
  return md.render(props.content)
})
</script>

<style scoped>
/* 可以在这里微调一些属于我们本草·循证的专属样式，覆盖 GitHub 的默认样式 */
.markdown-body {
  background-color: transparent; /* 背景透明，融入咱们的聊天气泡 */
  font-size: 15px;
  color: var(--text-main);
  line-height: 1.6;
}

/* 让表格撑满，看起来更大气 */
.markdown-body table {
  width: 100%;
  display: table;
}

/* 隐藏不必要的边框，让聊天气泡看起来更干净 */
.markdown-body pre {
  border: 1px solid var(--border-color);
  border-radius: 8px;
}

/* 循证溯源标注区块样式 */
.markdown-body hr + p,
.markdown-body hr + p + p {
  background: #f0f9ff;
  border-left: 3px solid var(--primary-color);
  padding: 8px 14px;
  border-radius: 0 8px 8px 0;
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
  margin-bottom: 4px;
}

.markdown-body hr + p:first-of-type {
  margin-top: 8px;
}

/* 约束标题字号，防止 LLM 输出被误解析为大标题 */
.markdown-body h1,
.markdown-body h2,
.markdown-body h3,
.markdown-body h4,
.markdown-body h5,
.markdown-body h6 {
  font-size: 15px;
  font-weight: 600;
  margin-top: 12px;
  margin-bottom: 8px;
  border-bottom: none;
  padding-bottom: 0;
}
</style>