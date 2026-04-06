/**
 * Image upload composable for multimodal chat input (MULT-01).
 *
 * Handles file selection, format/size validation, base64 encoding,
 * and preview URL lifecycle (createObjectURL / revokeObjectURL).
 */
import { ref, onUnmounted } from 'vue'

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const MAX_FILE_SIZE = 10485760 // 10MB

export function useImageUpload() {
  const selectedFile = ref<File | null>(null)
  const previewUrl = ref('')
  const isUploading = ref(false)
  const error = ref<string | null>(null)

  function selectFile(file: File): boolean {
    error.value = null

    if (!ALLOWED_TYPES.includes(file.type)) {
      error.value = '仅支持 JPEG、PNG、WebP 格式的图片'
      return false
    }

    if (file.size > MAX_FILE_SIZE) {
      error.value = '图片大小超过限制（最大 10MB），请压缩后重新上传'
      return false
    }

    // Revoke previous preview URL if exists
    if (previewUrl.value) {
      URL.revokeObjectURL(previewUrl.value)
    }

    selectedFile.value = file
    previewUrl.value = URL.createObjectURL(file)
    return true
  }

  function clearFile() {
    if (previewUrl.value) {
      URL.revokeObjectURL(previewUrl.value)
    }
    selectedFile.value = null
    previewUrl.value = ''
    error.value = null
  }

  async function getBase64(): Promise<string> {
    if (!selectedFile.value) {
      throw new Error('No file selected')
    }

    return new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => {
        const result = reader.result as string
        // Strip data URL prefix to get pure base64
        const base64 = result.split(',')[1] || result
        resolve(base64)
      }
      reader.onerror = () => {
        reject(new Error('Failed to read file'))
      }
      reader.readAsDataURL(selectedFile.value!)
    })
  }

  onUnmounted(() => {
    if (previewUrl.value) {
      URL.revokeObjectURL(previewUrl.value)
    }
  })

  return {
    selectedFile,
    previewUrl,
    isUploading,
    error,
    selectFile,
    clearFile,
    getBase64,
  }
}
