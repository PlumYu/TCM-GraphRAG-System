/**
 * Voice input composable using Web Speech API (MULT-02, D-17/D-19/D-20).
 *
 * Primary: Browser SpeechRecognition API (Chrome/Edge, zh-CN)
 * Fallback: Backend ASR endpoint when browser API unavailable
 */
import { ref, onUnmounted } from 'vue'

export function useVoiceInput() {
  const isRecording = ref(false)
  const transcript = ref('')
  const interimTranscript = ref('')
  const isSupported = ref(false)
  const error = ref<string | null>(null)
  const isProcessing = ref(false)

  let recognition: SpeechRecognition | null = null

  // Feature detection (per Pitfall 3 in RESEARCH.md)
  const SpeechRecognitionAPI =
    (window as any).SpeechRecognition ||
    (window as any).webkitSpeechRecognition
  isSupported.value = !!SpeechRecognitionAPI

  function startRecording() {
    if (!SpeechRecognitionAPI) {
      error.value = '当前浏览器不支持语音输入，请使用 Chrome 或 Edge 浏览器'
      return
    }

    error.value = null
    transcript.value = ''
    interimTranscript.value = ''

    recognition = new SpeechRecognitionAPI()
    recognition.lang = 'zh-CN'
    recognition.continuous = false
    recognition.interimResults = true

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      let finalText = ''
      let interimText = ''

      for (let i = 0; i < event.results.length; i++) {
        const result = event.results[i]
        if (result.isFinal) {
          finalText += result[0].transcript
        } else {
          interimText += result[0].transcript
        }
      }

      if (finalText) {
        transcript.value = finalText
      }
      interimTranscript.value = interimText
    }

    recognition.onend = () => {
      isRecording.value = false
      if (!transcript.value && interimTranscript.value) {
        transcript.value = interimTranscript.value
      }
      interimTranscript.value = ''
    }

    recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
      isRecording.value = false
      interimTranscript.value = ''

      if (event.error === 'not-allowed') {
        error.value = '语音识别失败，请检查麦克风权限后重试'
      } else if (event.error === 'no-speech') {
        error.value = null
      } else {
        error.value = '语音识别失败，请检查麦克风权限后重试'
      }
    }

    recognition.start()
    isRecording.value = true
  }

  function stopRecording() {
    if (recognition) {
      recognition.stop()
    }
    isRecording.value = false
  }

  /**
   * Backend ASR fallback: record audio via MediaRecorder and send to
   * /api/multimodal/transcribe. Only used when isSupported=false and
   * backend ASR is enabled.
   */
  async function recordAndTranscribe(): Promise<string> {
    isProcessing.value = true
    error.value = null

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mediaRecorder = new MediaRecorder(stream)
      const chunks: Blob[] = []

      return new Promise<string>((resolve, reject) => {
        mediaRecorder.ondataavailable = (e) => {
          if (e.data.size > 0) chunks.push(e.data)
        }

        mediaRecorder.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop())

          const blob = new Blob(chunks, { type: 'audio/webm' })
          const formData = new FormData()
          formData.append('audio', blob, 'recording.webm')

          try {
            const token = localStorage.getItem('token')
            const response = await fetch('/api/multimodal/transcribe', {
              method: 'POST',
              headers: { Authorization: `Bearer ${token}` },
              body: formData,
            })

            if (!response.ok) {
              reject(new Error('语音识别失败，请稍后重试'))
              return
            }

            const data = await response.json()
            transcript.value = data.text || ''
            resolve(data.text || '')
          } catch {
            reject(new Error('语音识别失败，请稍后重试'))
          } finally {
            isProcessing.value = false
          }
        }

        mediaRecorder.start()
        setTimeout(() => {
          if (mediaRecorder.state === 'recording') {
            mediaRecorder.stop()
          }
        }, 30000)
      })
    } catch {
      isProcessing.value = false
      error.value = '无法访问麦克风，请检查权限设置'
      return ''
    }
  }

  onUnmounted(() => {
    if (recognition) {
      recognition.abort()
    }
  })

  return {
    isRecording,
    transcript,
    interimTranscript,
    isSupported,
    error,
    isProcessing,
    startRecording,
    stopRecording,
    recordAndTranscribe,
  }
}
