import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { chatApi } from '../api/chat'

// Types matching backend SSE events
export interface ToolCall {
  id: string
  name: string
  args: Record<string, unknown>
  status: 'pending' | 'done' | 'error'
  result?: string
}

export interface ConflictWarning {
  severity: 'CRITICAL' | 'WARNING' | 'INFO'
  pairs: string[]
  reasons: string[]
}

export interface SourceCitation {
  source_type: 'graph' | 'vector' | 'database'
  source_name: string
  entry_name: string
  neo4j_id?: number | null
  collection_name?: string | null
  relevance_score?: number | null
}

export interface HerbIdentification {
  herb_name: string
  confidence: number
  identified: boolean
  properties: {
    nature: string
    flavor: string
    meridian_tropism: string
    efficacy: string
  }
  disclaimer: string
  imageUrl?: string
}

export interface TongueDiagnosis {
  features: {
    tongue_color: string
    coating: string
    tooth_marks: string
    shape: string
  }
  syndromes: string[]
  disclaimer: string
}

export interface Message {
  role: 'user' | 'ai'
  content: string
  statuses?: string[]
  toolCalls?: ToolCall[]
  conflictWarnings?: ConflictWarning[]
  sourceCitations?: SourceCitation[]
  herbIdentification?: HerbIdentification
  tongueDiagnosis?: TongueDiagnosis
  imageUrl?: string
}

export interface Session {
  id: string
  title: string
  updated_at?: string
}

export const useChatStore = defineStore('chat', () => {
  // Session state
  const sessions = ref<Session[]>([])
  const currentSessionId = ref<string>('')
  const messages = ref<Record<string, Message[]>>({})

  // SSE state (cleared on each new message per D-05)
  const activeToolCalls = ref<ToolCall[]>([])
  const activeConflictWarnings = ref<ConflictWarning[]>([])
  const activeCitations = ref<SourceCitation[]>([])
  const activeHerbIdentification = ref<HerbIdentification | null>(null)
  const activeTongueDiagnosis = ref<TongueDiagnosis | null>(null)
  const isStreaming = ref(false)

  // Getters
  const currentMessages = computed(() =>
    messages.value[currentSessionId.value] || []
  )

  const currentSession = computed(() =>
    sessions.value.find(s => s.id === currentSessionId.value)
  )

  // Actions
  function clearSSEState() {
    activeToolCalls.value = []
    activeConflictWarnings.value = []
    activeCitations.value = []
    activeHerbIdentification.value = null
    activeTongueDiagnosis.value = null
    isStreaming.value = false
  }

  async function loadSessions() {
    try {
      const res = await chatApi.getSessions()
      sessions.value = res
      if (res.length > 0 && !currentSessionId.value) {
        currentSessionId.value = res[0].id
      }
    } catch (error) {
      console.error('Failed to load sessions:', error)
    }
  }

  async function loadHistory(sessionId: string) {
    if (messages.value[sessionId] && messages.value[sessionId].length > 0) {
      return // Already loaded
    }
    try {
      const res = await chatApi.getHistory(sessionId)
      messages.value[sessionId] = res.map(m => ({
        ...m,
        statuses: [],
        toolCalls: [],
        conflictWarnings: []
      }))
    } catch (error) {
      console.error('Failed to load history:', error)
    }
  }

  function switchSession(sessionId: string) {
    if (currentSessionId.value === sessionId) return
    currentSessionId.value = sessionId
    loadHistory(sessionId)
  }

  function createSession(): string {
    const newId = 'sess_' + Math.random().toString(36).substr(2, 9)
    currentSessionId.value = newId
    messages.value[newId] = []
    sessions.value.unshift({ id: newId, title: '新对话...' })
    return newId
  }

  function addMessage(sessionId: string, message: Message) {
    if (!messages.value[sessionId]) {
      messages.value[sessionId] = []
    }
    messages.value[sessionId].push(message)
  }

  function setCitations(citations: SourceCitation[]) {
    activeCitations.value = citations
  }

  function $reset() {
    sessions.value = []
    currentSessionId.value = ''
    messages.value = {}
    clearSSEState()
  }

  async function renameSession(sessionId: string, newTitle: string) {
    try {
      const res = await chatApi.renameSession(sessionId, newTitle)
      // Update local sessions array
      const idx = sessions.value.findIndex(s => s.id === sessionId)
      if (idx !== -1) {
        sessions.value[idx].title = res.title
      }
      return res
    } catch (error) {
      console.error('Failed to rename session:', error)
      throw error
    }
  }

  async function deleteSession(sessionId: string) {
    try {
      await chatApi.deleteSession(sessionId)
      // Remove from local sessions array
      sessions.value = sessions.value.filter(s => s.id !== sessionId)
      // Clear messages for this session
      delete messages.value[sessionId]
      // Navigate to another session or create new
      if (currentSessionId.value === sessionId) {
        if (sessions.value.length > 0) {
          currentSessionId.value = sessions.value[0].id
          loadHistory(sessions.value[0].id)
        } else {
          createSession()
        }
      }
    } catch (error) {
      console.error('Failed to delete session:', error)
      throw error
    }
  }

  return {
    sessions,
    currentSessionId,
    messages,
    activeToolCalls,
    activeConflictWarnings,
    activeCitations,
    activeHerbIdentification,
    activeTongueDiagnosis,
    isStreaming,
    currentMessages,
    currentSession,
    clearSSEState,
    loadSessions,
    loadHistory,
    switchSession,
    createSession,
    addMessage,
    setCitations,
    renameSession,
    deleteSession,
    $reset
  }
})