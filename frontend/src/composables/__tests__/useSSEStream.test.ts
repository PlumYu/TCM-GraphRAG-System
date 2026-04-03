import { describe, it, expect, vi, beforeEach } from 'vitest'
import { useSSEStream } from '../useSSEStream'
import { useChatStore } from '../../stores/chatStore'
import { createPinia, setActivePinia } from 'pinia'

describe('useSSEStream', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('handles agent_start event', () => {
    const { handleEvent } = useSSEStream()
    const chatStore = useChatStore()

    handleEvent({ type: 'agent_start', data: { session_id: 'sess_123' } })

    // agent_start doesn't change state, just acknowledges session
    expect(chatStore.isStreaming).toBe(false)
  })

  it('handles tool_call event and creates pending ToolCall', () => {
    const { handleEvent } = useSSEStream()
    const chatStore = useChatStore()

    handleEvent({ type: 'tool_call', data: { id: 'tc1', name: 'search_drug', args: { query: '人参' } } })

    expect(chatStore.activeToolCalls.length).toBe(1)
    expect(chatStore.activeToolCalls[0].id).toBe('tc1')
    expect(chatStore.activeToolCalls[0].name).toBe('search_drug')
    expect(chatStore.activeToolCalls[0].status).toBe('pending')
  })

  it('handles tool_result event and updates ToolCall status', () => {
    const { handleEvent } = useSSEStream()
    const chatStore = useChatStore()

    handleEvent({ type: 'tool_call', data: { id: 'tc1', name: 'search', args: {} } })
    handleEvent({ type: 'tool_result', data: { id: 'tc1', name: 'search', result: { found: true } } })

    expect(chatStore.activeToolCalls[0].status).toBe('done')
    expect(chatStore.activeToolCalls[0].result).toBe(JSON.stringify({ found: true }))
  })

  it('handles content event and accumulates text', () => {
    const { handleEvent, content } = useSSEStream()

    handleEvent({ type: 'content', data: { text: 'Hello' } })
    handleEvent({ type: 'content', data: { text: ' World' } })

    expect(content.value).toBe('Hello World')
  })

  it('handles conflict_warning event and creates ConflictWarning', () => {
    const { handleEvent } = useSSEStream()
    const chatStore = useChatStore()

    handleEvent({
      type: 'conflict_warning',
      data: {
        severity: 'CRITICAL',
        pairs: ['人参 + 藜芦'],
        reasons: ['十八反：人参反藜芦']
      }
    })

    expect(chatStore.activeConflictWarnings.length).toBe(1)
    expect(chatStore.activeConflictWarnings[0].severity).toBe('CRITICAL')
    expect(chatStore.activeConflictWarnings[0].pairs).toContain('人参 + 藜芦')
  })

  it('handles done event and sets isStreaming false', () => {
    const { handleEvent } = useSSEStream()
    const chatStore = useChatStore()

    chatStore.isStreaming = true
    handleEvent({ type: 'done', data: {} })

    expect(chatStore.isStreaming).toBe(false)
  })

  it('handles error event and sets error message', () => {
    const { handleEvent, error } = useSSEStream()
    const chatStore = useChatStore()

    chatStore.isStreaming = true
    handleEvent({ type: 'error', data: { message: 'Network error' } })

    expect(error.value).toBe('Network error')
    expect(chatStore.isStreaming).toBe(false)
  })

  it('reset clears content, error, and calls clearSSEState', () => {
    const { reset, content, error } = useSSEStream()
    const chatStore = useChatStore()

    content.value = 'test content'
    error.value = 'test error'
    chatStore.activeToolCalls.push({ id: 'tc1', name: 'test', args: {}, status: 'pending' })

    reset()

    expect(content.value).toBe('')
    expect(error.value).toBeNull()
    expect(chatStore.activeToolCalls.length).toBe(0)
    expect(chatStore.activeConflictWarnings.length).toBe(0)
  })
})
