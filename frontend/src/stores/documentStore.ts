import { defineStore } from 'pinia'
import { ref } from 'vue'
import { documentsApi } from '../api/documents'

/** 文档列表项类型 */
export interface DocumentItem {
  id: number
  filename: string
  file_type: string
  file_size: number
  status: string
  chunk_count: number
  error_message: string | null
  created_at: string
  updated_at: string
}

export const useDocumentStore = defineStore('document', () => {
  // 文档列表
  const documents = ref<DocumentItem[]>([])
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(20)
  const searchQuery = ref('')

  // 上传状态
  const isUploading = ref(false)
  const uploadProgress = ref(0)

  // 加载状态
  const isLoading = ref(false)

  /** 获取文档列表 */
  async function fetchDocuments() {
    isLoading.value = true
    try {
      const res = await documentsApi.listDocuments({
        page: page.value,
        page_size: pageSize.value,
        search: searchQuery.value || undefined,
        sort_by: 'created_at',
        sort_order: 'desc',
      })
      documents.value = res.documents
      total.value = res.total
    } catch (error) {
      console.error('Failed to fetch documents:', error)
    } finally {
      isLoading.value = false
    }
  }

  /** 上传文档，返回上传响应 */
  async function upload(file: File): Promise<{ id: number; filename: string; status: string; message: string } | null> {
    isUploading.value = true
    uploadProgress.value = 0
    try {
      const res = await documentsApi.uploadDocument(file)
      // 上传成功后刷新列表
      await fetchDocuments()
      return res
    } catch (error) {
      console.error('Failed to upload document:', error)
      return null
    } finally {
      isUploading.value = false
      uploadProgress.value = 0
    }
  }

  /** 删除文档 */
  async function removeDocument(id: number) {
    await documentsApi.deleteDocument(id)
    // 删除后刷新列表
    await fetchDocuments()
  }

  function $reset() {
    documents.value = []
    total.value = 0
    page.value = 1
    pageSize.value = 20
    searchQuery.value = ''
    isUploading.value = false
    uploadProgress.value = 0
    isLoading.value = false
  }

  return {
    documents,
    total,
    page,
    pageSize,
    searchQuery,
    isUploading,
    uploadProgress,
    isLoading,
    fetchDocuments,
    upload,
    removeDocument,
    $reset,
  }
})
