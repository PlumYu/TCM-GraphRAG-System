<template>
  <div class="article-editor">
    <div class="page-header">
      <h2>{{ isEdit ? '编辑文章' : '新建文章' }}</h2>
      <div class="header-actions">
        <button class="btn-outline" @click="handleSaveDraft" :disabled="saving">保存草稿</button>
        <button class="btn-primary" @click="handlePublish" :disabled="saving">发布文章</button>
      </div>
    </div>

    <div class="editor-form">
      <!-- 标题 -->
      <div class="form-group">
        <label>文章标题</label>
        <input v-model="form.title" placeholder="请输入文章标题" class="form-input" />
      </div>

      <!-- 摘要 -->
      <div class="form-group">
        <label>文章摘要</label>
        <textarea v-model="form.summary" placeholder="简要描述文章内容（可选）" class="form-textarea" rows="2"></textarea>
      </div>

      <!-- 标签 -->
      <div class="form-group">
        <label>文章标签</label>
        <div class="tags-input-wrapper">
          <div class="tags-list">
            <span v-for="(tag, idx) in form.tags" :key="idx" class="tag-chip">
              {{ tag }}
              <button class="tag-remove" @click="removeTag(idx)">x</button>
            </span>
          </div>
          <input
            v-model="tagInput"
            class="form-input tag-input"
            placeholder="输入标签后按回车添加，如：气虚、食疗、养肝"
            @keydown.enter.prevent="addTag"
          />
        </div>
        <div class="tag-suggestions">
          <span
            v-for="s in suggestedTags"
            :key="s"
            class="tag-suggestion"
            @click="addSuggestion(s)"
          >+ {{ s }}</span>
        </div>
      </div>

      <!-- 封面图 -->
      <div class="form-group">
        <label>封面图</label>
        <div class="cover-upload">
          <div v-if="form.cover_image" class="cover-preview">
            <img :src="form.cover_image" />
            <button class="remove-cover" @click="form.cover_image = ''">x</button>
          </div>
          <label v-else class="upload-trigger">
            <span>+ 上传封面图</span>
            <input type="file" accept="image/*" @change="handleCoverUpload" hidden />
          </label>
        </div>
      </div>

      <!-- 富文本编辑器 -->
      <div class="form-group editor-group">
        <label>正文内容</label>
        <div class="editor-container">
          <Toolbar :editor="editorRef" :defaultConfig="toolbarConfig" class="editor-toolbar" />
          <Editor
            v-model="form.content"
            :defaultConfig="editorConfig"
            class="editor-body"
            @onCreated="handleCreated"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, shallowRef, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Editor, Toolbar } from '@wangeditor/editor-for-vue'
import '@wangeditor/editor/dist/css/style.css'
import { articlesApi } from '../../api/articles'
import { Message } from '../../utils/message'

const route = useRoute()
const router = useRouter()

const isEdit = !!route.params.id
const saving = ref(false)
const editorRef = shallowRef()

const form = reactive({
  title: '',
  summary: '',
  content: '',
  cover_image: '',
  tags: [],
})

const tagInput = ref('')
const allConstitutionTags = ['气虚', '阳虚', '阴虚', '痰湿', '湿热', '血瘀', '气郁', '特禀', '平和', '食疗', '养肝', '安神', '养胃', '养心', '补肾', '润肺']
const suggestedTags = computed(() => allConstitutionTags.filter(t => !form.tags.includes(t)))

const addTag = () => {
  const tag = tagInput.value.trim()
  if (tag && !form.tags.includes(tag)) {
    form.tags.push(tag)
  }
  tagInput.value = ''
}

const addSuggestion = (tag) => {
  if (!form.tags.includes(tag)) {
    form.tags.push(tag)
  }
}

const removeTag = (idx) => {
  form.tags.splice(idx, 1)
}

const toolbarConfig = {}

const editorConfig = {
  placeholder: '请输入正文内容...',
  MENU_CONF: {
    uploadImage: {
      async customUpload(file, insertFn) {
        try {
          const res = await articlesApi.upload(file)
          insertFn(res.data.url, file.name, '')
        } catch (e) {
          Message.error('图片上传失败')
        }
      },
    },
    uploadVideo: {
      async customUpload(file, insertFn) {
        try {
          const res = await articlesApi.upload(file)
          insertFn(res.data.url)
        } catch (e) {
          Message.error('视频上传失败')
        }
      },
    },
  },
}

const handleCreated = (editor) => {
  editorRef.value = editor
}

// 封面图上传
const handleCoverUpload = async (e) => {
  const file = e.target.files[0]
  if (!file) return
  try {
    const res = await articlesApi.upload(file)
    form.cover_image = res.data.url
    Message.success('封面上传成功')
  } catch (err) {
    Message.error('封面上传失败')
  }
}

// 保存草稿
const handleSaveDraft = async () => {
  if (!form.title.trim()) return Message.warning('请输入文章标题')
  saving.value = true
  try {
    const data = { ...form, status: 'draft' }
    if (isEdit) {
      await articlesApi.update(route.params.id, data)
    } else {
      await articlesApi.create(data)
    }
    Message.success('草稿已保存')
    router.push('/admin/articles')
  } catch (e) {
    console.error('Save draft failed:', e)
  } finally {
    saving.value = false
  }
}

// 发布
const handlePublish = async () => {
  if (!form.title.trim()) return Message.warning('请输入文章标题')
  if (!form.content.trim()) return Message.warning('请输入正文内容')
  saving.value = true
  try {
    const data = { ...form, status: 'published' }
    if (isEdit) {
      await articlesApi.update(route.params.id, data)
    } else {
      await articlesApi.create(data)
    }
    Message.success('文章已发布')
    router.push('/admin/articles')
  } catch (e) {
    console.error('Publish failed:', e)
  } finally {
    saving.value = false
  }
}

// 编辑模式：加载文章数据
onMounted(async () => {
  if (isEdit) {
    try {
      const res = await articlesApi.adminList({ page: 1, page_size: 100 })
      const article = res.data.items.find((a) => a.id === Number(route.params.id))
      if (article) {
        form.title = article.title
        form.summary = article.summary || ''
        form.content = article.content
        form.cover_image = article.cover_image || ''
        form.tags = article.tags || []
      }
    } catch (e) {
      console.error('Failed to load article:', e)
    }
  }
})

onBeforeUnmount(() => {
  if (editorRef.value) {
    editorRef.value.destroy()
  }
})
</script>

<style scoped>
.article-editor {
  padding: 40px 50px;
  max-width: 1000px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
}

.page-header h2 {
  margin: 0;
  font-size: 1.5rem;
  color: var(--text-main);
}

.header-actions {
  display: flex;
  gap: 12px;
}

.btn-primary {
  background: var(--primary-color);
  color: #fff;
  border: none;
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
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
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-outline:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.btn-outline:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.editor-form {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-main);
}

.form-input {
  padding: 12px 16px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 16px;
  color: var(--text-main);
  background: #fff;
  transition: border-color 0.2s;
}

.form-input:focus {
  outline: none;
  border-color: var(--primary-color);
}

.form-textarea {
  padding: 12px 16px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 14px;
  color: var(--text-main);
  background: #fff;
  resize: vertical;
  font-family: inherit;
  transition: border-color 0.2s;
}

.form-textarea:focus {
  outline: none;
  border-color: var(--primary-color);
}

/* 标签输入 */
.tags-input-wrapper {
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 8px 12px;
  background: #fff;
  transition: border-color 0.2s;
}

.tags-input-wrapper:focus-within {
  border-color: var(--primary-color);
}

.tags-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
}

.tags-list:empty {
  margin-bottom: 0;
}

.tag-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  padding: 3px 10px;
  background: var(--primary-light);
  color: var(--primary-color);
  border-radius: 6px;
  font-weight: 500;
}

.tag-remove {
  background: none;
  border: none;
  color: var(--primary-color);
  cursor: pointer;
  font-size: 12px;
  padding: 0 2px;
  opacity: 0.6;
}

.tag-remove:hover {
  opacity: 1;
}

.tag-input {
  border: none !important;
  padding: 4px 0 !important;
  font-size: 14px;
  width: 100%;
}

.tag-input:focus {
  outline: none;
  border: none !important;
}

.tag-suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.tag-suggestion {
  font-size: 12px;
  padding: 2px 10px;
  background: #f5f5f0;
  color: var(--text-light);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.tag-suggestion:hover {
  background: var(--primary-light);
  color: var(--primary-color);
}

/* 封面上传 */
.cover-upload {
  display: flex;
}

.cover-preview {
  position: relative;
  width: 240px;
  height: 160px;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--border-color);
}

.cover-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.remove-cover {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.5);
  color: #fff;
  border: none;
  cursor: pointer;
  font-size: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.upload-trigger {
  width: 240px;
  height: 160px;
  border: 2px dashed var(--border-color);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--text-light);
  font-size: 14px;
  transition: all 0.2s;
}

.upload-trigger:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

/* 编辑器 */
.editor-group {
  flex: 1;
}

.editor-container {
  border: 1px solid var(--border-color);
  border-radius: 8px;
  overflow: hidden;
}

.editor-toolbar {
  border-bottom: 1px solid var(--border-color) !important;
}

.editor-body {
  min-height: 400px;
}
</style>
