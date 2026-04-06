import { ref, type Ref } from 'vue'
import { useChatStore } from '../stores/chatStore'
import type { ToolCall, ConflictWarning, SourceCitation, HerbIdentification, TongueDiagnosis } from '../stores/chatStore'

interface SSEEventData {
  type: string
  data: Record<string, unknown>
}

export function useSSEStream() {
  const chatStore = useChatStore()
  const content = ref('')
  const error = ref<string | null>(null)
  let abortController: AbortController | null = null

  function reset() {
    content.value = ''
    error.value = null
    chatStore.clearSSEState()
  }

  function abort() {
    if (abortController) {
      abortController.abort()
      abortController = null
      chatStore.isStreaming = false
    }
  }

  function handleEvent(event: SSEEventData) {
    switch (event.type) {
      case 'agent_start':
        // Session ID available in data, no state change needed
        break

      case 'tool_call':
        const tc = event.data as { id: string; name: string; args: Record<string, unknown> }
        chatStore.activeToolCalls.push({
          ...tc,
          status: 'pending',
          result: undefined
        })
        break

      case 'tool_result':
        const tr = event.data as { id: string; name: string; result: Record<string, unknown> }
        const idx = chatStore.activeToolCalls.findIndex(t => t.id === tr.id)
        if (idx !== -1) {
          chatStore.activeToolCalls[idx].status = 'done'
          chatStore.activeToolCalls[idx].result = JSON.stringify(tr.result)
        }
        break

      case 'content':
        const c = event.data as { text: string }
        content.value += c.text
        break

      case 'conflict_warning':
        chatStore.activeConflictWarnings.push(
          event.data as ConflictWarning
        )
        break

      case 'sources':
        if (event.data.citations && Array.isArray(event.data.citations)) {
          chatStore.setCitations(
            event.data.citations as SourceCitation[]
          )
        }
        break

      case 'image_processing':
        // Image uploaded, VLM processing started -- no state change needed,
        // the typing cursor already shows status text
        break

      case 'image_result':
        chatStore.activeHerbIdentification = event.data as HerbIdentification
        break

      case 'tongue_result':
        chatStore.activeTongueDiagnosis = event.data as TongueDiagnosis
        break

      case 'done':
        chatStore.isStreaming = false
        break

      case 'error':
        error.value = (event.data as { message: string }).message
        chatStore.isStreaming = false
        break
    }
  }

  async function streamChat(question: string, sessionId: string) {
    // Abort previous stream if still running
    abort()
    reset()
    chatStore.isStreaming = true

    abortController = new AbortController()
    const token = localStorage.getItem('token')

    try {
      const response = await fetch(
        `/api/chat/stream?question=${encodeURIComponent(question)}&session_id=${sessionId}`,
        {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
          signal: abortController.signal
        }
      )

      if (!response.ok) {
        error.value = 'Network error'
        chatStore.isStreaming = false
        return
      }

      const reader = response.body!.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        // Handle split UTF-8 characters per RESEARCH.md Pitfall 2
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (!line.trim().startsWith('data: ')) continue
          const jsonStr = line.trim().substring(6).trim()
          if (jsonStr === '[DONE]') continue

          try {
            const event = JSON.parse(jsonStr)
            handleEvent(event)
          } catch (e) {
            console.warn('SSE parse error:', jsonStr)
          }
        }
      }
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === 'AbortError') {
        // User-initiated abort, not an error
        return
      }
      error.value = e instanceof Error ? e.message : 'Stream failed'
    } finally {
      chatStore.isStreaming = false
      abortController = null
    }
  }

  return {
    content,
    error,
    streamChat,
    reset,
    abort,
    handleEvent  // Export for testing
  }
}
