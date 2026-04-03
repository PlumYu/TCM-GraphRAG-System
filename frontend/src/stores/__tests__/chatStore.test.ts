import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useChatStore } from '../chatStore'

// Mock chatApi
vi.mock('../../api/chat', () => ({
  chatApi: {
    getSessions: vi.fn(),
    getHistory: vi.fn(),
    renameSession: vi.fn(),
    deleteSession: vi.fn(),
  }
}))

import { chatApi } from '../../api/chat'

describe('chatStore', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('initializes with empty sessions and messages', () => {
    const store = useChatStore()

    expect(store.sessions).toEqual([])
    expect(store.currentSessionId).toBe('')
    expect(store.messages).toEqual({})
    expect(store.activeToolCalls).toEqual([])
    expect(store.activeConflictWarnings).toEqual([])
    expect(store.isStreaming).toBe(false)
  })

  it('createSession generates session ID and adds to sessions', () => {
    const store = useChatStore()

    const newId = store.createSession()

    expect(newId).toMatch(/^sess_[a-z0-9]{9}$/)
    expect(store.currentSessionId).toBe(newId)
    expect(store.messages[newId]).toEqual([])
    expect(store.sessions.length).toBe(1)
    expect(store.sessions[0].id).toBe(newId)
    expect(store.sessions[0].title).toBe('新对话...')
  })

  it('switchSession updates currentSessionId', () => {
    const store = useChatStore()

    // Setup: create two sessions
    store.createSession()
    const firstId = store.currentSessionId
    store.createSession()
    const secondId = store.currentSessionId

    // Switch back to first
    store.switchSession(firstId)

    expect(store.currentSessionId).toBe(firstId)
  })

  it('switchSession does not change if same session', () => {
    const store = useChatStore()
    store.createSession()
    const sessionId = store.currentSessionId

    store.switchSession(sessionId)

    expect(store.currentSessionId).toBe(sessionId)
  })

  it('clearSSEState clears tool calls and warnings', () => {
    const store = useChatStore()

    // Setup SSE state
    store.activeToolCalls.push({ id: '1', name: 'test', args: {}, status: 'pending' })
    store.activeConflictWarnings.push({ severity: 'WARNING', pairs: ['A+B'], reasons: ['test'] })
    store.isStreaming = true

    store.clearSSEState()

    expect(store.activeToolCalls).toEqual([])
    expect(store.activeConflictWarnings).toEqual([])
    expect(store.isStreaming).toBe(false)
  })

  it('addMessage appends to correct session', () => {
    const store = useChatStore()
    const sessionId = store.createSession()

    store.addMessage(sessionId, { role: 'user', content: 'Hello' })
    store.addMessage(sessionId, { role: 'ai', content: 'Hi there' })

    expect(store.messages[sessionId].length).toBe(2)
    expect(store.messages[sessionId][0].role).toBe('user')
    expect(store.messages[sessionId][1].role).toBe('ai')
  })

  it('currentMessages computed returns messages for current session', () => {
    const store = useChatStore()
    const sessionId = store.createSession()

    store.addMessage(sessionId, { role: 'user', content: 'Test' })

    expect(store.currentMessages.length).toBe(1)
    expect(store.currentMessages[0].content).toBe('Test')
  })

  it('currentSession computed returns current session object', () => {
    const store = useChatStore()
    store.createSession()

    expect(store.currentSession).toBeDefined()
    expect(store.currentSession?.id).toBe(store.currentSessionId)
  })

  it('loadSessions fetches from API and populates sessions', async () => {
    const mockSessions = [
      { id: 'sess_abc123', title: 'Session 1', updated_at: '2026-04-03' },
      { id: 'sess_def456', title: 'Session 2', updated_at: '2026-04-02' },
    ]
    vi.mocked(chatApi.getSessions).mockResolvedValue(mockSessions)

    const store = useChatStore()
    await store.loadSessions()

    expect(store.sessions).toEqual(mockSessions)
    expect(store.currentSessionId).toBe('sess_abc123')
  })

  it('loadSessions does not set currentSessionId if already set', async () => {
    const mockSessions = [
      { id: 'sess_abc123', title: 'Session 1' },
    ]
    vi.mocked(chatApi.getSessions).mockResolvedValue(mockSessions)

    const store = useChatStore()
    store.currentSessionId = 'existing_session'
    await store.loadSessions()

    expect(store.currentSessionId).toBe('existing_session')
  })

  it('$reset clears all state', () => {
    const store = useChatStore()
    store.createSession()
    store.addMessage(store.currentSessionId, { role: 'user', content: 'Test' })
    store.activeToolCalls.push({ id: '1', name: 'test', args: {}, status: 'pending' })
    store.isStreaming = true

    store.$reset()

    expect(store.sessions).toEqual([])
    expect(store.currentSessionId).toBe('')
    expect(store.messages).toEqual({})
    expect(store.activeToolCalls).toEqual([])
    expect(store.isStreaming).toBe(false)
  })

  it('renameSession updates session title', async () => {
    const store = useChatStore()
    store.sessions = [{ id: 's1', title: 'old title' }]
    vi.mocked(chatApi.renameSession).mockResolvedValue({ id: 's1', title: 'new title' })

    await store.renameSession('s1', 'new title')

    expect(store.sessions[0].title).toBe('new title')
  })

  it('deleteSession removes session and navigates', async () => {
    const store = useChatStore()
    store.sessions = [{ id: 's1', title: 'a' }, { id: 's2', title: 'b' }]
    store.currentSessionId = 's1'
    store.messages['s1'] = [{ role: 'user', content: 'test' }]
    vi.mocked(chatApi.deleteSession).mockResolvedValue({})

    await store.deleteSession('s1')

    expect(store.sessions.length).toBe(1)
    expect(store.currentSessionId).toBe('s2')
    expect(store.messages['s1']).toBeUndefined()
  })

  it('deleteSession creates new session when last one deleted', async () => {
    const store = useChatStore()
    store.sessions = [{ id: 's1', title: 'only session' }]
    store.currentSessionId = 's1'
    vi.mocked(chatApi.deleteSession).mockResolvedValue({})

    await store.deleteSession('s1')

    expect(store.sessions.length).toBe(1)
    expect(store.sessions[0].title).toBe('新对话...')
  })
})