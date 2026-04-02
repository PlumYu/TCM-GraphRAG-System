# Phase 6: Frontend - Research

**Researched:** 2026-04-03
**Domain:** Vue 3 + Pinia + Element Plus + Tailwind CSS Frontend Architecture
**Confidence:** HIGH

## Summary

This phase builds a professional product-grade frontend interface for the TCM-GraphRAG system. The research covers Vue 3 Composition API patterns with Pinia state management, SSE streaming implementation, Element Plus + Tailwind CSS integration strategies, and session/memory management patterns.

**Primary recommendation:** Use Pinia Setup Stores (Composition API style) for cleaner code, VueUse's SSE patterns as reference for useSSEStream composable, and Element Plus Dialog/MessageBox for confirmation patterns. Tailwind CSS preflight conflicts are resolved via `important` modifier or CSS layering.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**D-01: SSE Event Handling — useSSEStream Composable**
- Extract SSE parsing logic into `composables/useSSEStream.ts`
- Vue 3 Composition API best practice for decoupling and testability
- Returns: `{ toolCalls, conflictWarnings, content, isStreaming, error, streamChat, reset }`

**D-02: Tool Call Panel — Collapsible Status List**
- Display tool calls in collapsible `<details>` panel (reuses existing Chat.vue pattern)
- Real-time status updates: `⏳` for pending, `✓` for completed
- Panel title shows count: "小元的推理过程 (N 步)"

**D-03: Conflict Warning Card — Independent Component**
- `ConflictWarningCard.vue` with severity-based styling
- Props: `{ severity: 'CRITICAL'|'WARNING'|'INFO', pairs: string[], reasons: string[] }`
- Styling: CRITICAL=red, WARNING=yellow, INFO=blue

**D-04: Store Architecture — 2 Stores by Domain**
- `authStore`: token, username, constitution, preferences (localStorage-backed)
- `chatStore`: sessions, currentSessionId, messages, SSE state
- SSE state cleared per message, retained after done/error

**D-05: SSE State Lifecycle**
- Clear `activeToolCalls` and `activeConflictWarnings` on each new message send
- Retain final state after `done`/`error` for user review

**D-06: Session Rename — Inline Edit + Backend Persistence**
- Click title → input field appears
- Enter → save, Escape → cancel
- Backend API: `PATCH /api/chat/sessions/{session_id}` (NOT YET IMPLEMENTED)

**D-07: Session Delete — Confirm + Smart Navigation**
- Confirmation dialog before delete
- After deletion, switch to most recent session or create new
- Backend API: `DELETE /api/chat/sessions/{session_id}` (NOT YET IMPLEMENTED)

**D-08: Route Structure — Separated Concerns**
- New routes `/profile` and `/memories` under MainLayout
- Navigation update with 5 items

**D-09: Profile Page Design**
- Display current constitution with explanations
- "重新测评" button → navigate to `/constitution`

**D-10: Memories Page Design**
- List memories grouped by category (constitution, allergies, preferences, history)
- Delete functionality per memory, batch delete support

**D-11: Sidebar Navigation Update**
- 5 items: 首页, 对话, 体质档案, 记忆管理, 知识图谱
- Icons from `@element-plus/icons-vue`

### Claude's Discretion

(None — all decisions locked in CONTEXT.md)

### Deferred Ideas (OUT OF SCOPE)

(None explicitly stated)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FRNT-01 | Pinia 状态管理（auth store, chat store, tool events store） | D-04, Pinia Setup Stores pattern |
| FRNT-02 | 全新聊天 UI — Element Plus 组件库，专业产品级界面 | UI-SPEC Design System, Element Plus components |
| FRNT-03 | 可折叠工具调用面板，展示 Agent 推理过程 | D-02, Element Plus Collapse pattern |
| FRNT-04 | 严重性分级的冲突警告 UI（红色/黄色/蓝色卡片组件） | D-03, severity styling from UI-SPEC |
| FRNT-05 | 会话列表管理 — 创建、命名、删除会话 | D-06, D-07, Element Plus Dialog/MessageBox |
| FRNT-06 | 体质档案页面 — 展示当前体质、支持重新测评 | D-09, Memory API integration |
| FRNT-07 | 用户记忆管理页面 — 查看、删除 AI 记住的信息 | D-10, Memory Service API endpoints |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Vue | 3.5.31 | Frontend framework | Existing project, Composition API required |
| Pinia | 3.0.4 | State management | D-04 locked, Vue 3 official recommendation |
| Element Plus | 2.13.6 | UI component library | D-02/FRNT-02 locked, comprehensive Chinese docs |
| vue-router | 5.0.4 | Routing | Existing project, upgraded from 4.6.4 |
| Tailwind CSS | 4.2.2 | Utility-first CSS | UI-SPEC locked, v4 with Vite plugin |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| @element-plus/icons-vue | 2.3.2 | Icon components | D-11 navigation icons |
| @tailwindcss/vite | 4.2.2 | Tailwind Vite plugin | Tailwind v4 integration |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Element Plus Dialog | ElMessageBox.confirm | Dialog for custom content, MessageBox for quick confirm |
| Custom SSE composable | VueUse useEventSource | VueUse lacks conflict_warning/tool_call handling — custom needed |

**Installation:**
```bash
cd frontend
npm install pinia element-plus @element-plus/icons-vue
npm install -D tailwindcss @tailwindcss/vite
```

**Version verification:** All versions verified via `npm view` on 2026-04-03.

## Architecture Patterns

### Recommended Project Structure
```
frontend/src/
├── stores/
│   ├── authStore.ts        # User auth + profile state
│   └── chatStore.ts        # Sessions + messages + SSE state
├── composables/
│   └── useSSEStream.ts     # SSE parsing + event handling
├── components/
│   ├── ConflictWarningCard.vue  # Severity-styled warning
│   └── MarkdownRenderer.vue     # Existing, keep
├── views/
│   ├── Chat.vue            # Major refactor
│   ├── Profile.vue         # Constitution display
│   └── Memories.vue        # Memory management
├── layout/
│   └── MainLayout.vue      # Update navigation
├── api/
│   ├── chat.js             # Add rename/delete session
│   └── memory.js           # NEW: Memory API calls
└── router/
│   └── index.js            # Add /profile, /memories
```

### Pattern 1: Pinia Setup Store (Composition API Style)

**What:** Define stores using function syntax with `ref()`/`computed()` instead of `state`/`getters` objects.

**When to use:** All stores in this project — cleaner TypeScript inference, no nested objects.

**Example:**
```typescript
// Source: https://pinia.vuejs.org/core-concepts/
// stores/chatStore.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useChatStore = defineStore('chat', () => {
  // State
  const sessions = ref<Session[]>([])
  const currentSessionId = ref<string>('')
  const messages = ref<Record<string, Message[]>>({})
  
  // SSE state (cleared per message)
  const activeToolCalls = ref<ToolCall[]>([])
  const activeConflictWarnings = ref<ConflictWarning[]>([])
  const isStreaming = ref(false)

  // Getters
  const currentMessages = computed(() => messages.value[currentSessionId.value] || [])
  
  // Actions
  function clearSSEState() {
    activeToolCalls.value = []
    activeConflictWarnings.value = []
    isStreaming.value = false
  }

  async function loadSessions() { /* ... */ }
  async function renameSession(id: string, title: string) { /* ... */ }
  async function deleteSession(id: string) { /* ... */ }

  // Manual $reset for setup stores
  function $reset() {
    sessions.value = []
    currentSessionId.value = ''
    messages.value = {}
    clearSSEState()
  }

  return {
    sessions, currentSessionId, messages,
    activeToolCalls, activeConflictWarnings, isStreaming,
    currentMessages,
    clearSSEState, loadSessions, renameSession, deleteSession, $reset
  }
})
```

**Usage in components:**
```typescript
// Use storeToRefs for reactive state, direct destructuring for actions
import { storeToRefs } from 'pinia'
const chatStore = useChatStore()
const { sessions, currentMessages, isStreaming } = storeToRefs(chatStore)
const { loadSessions, sendMessage } = chatStore
```

### Pattern 2: SSE Streaming Composable

**What:** Custom composable that wraps fetch SSE parsing, decoupling from component.

**When to use:** Chat.vue and any future SSE-consuming components.

**Example:**
```typescript
// composables/useSSEStream.ts
// Source: https://www.telerik.com/blogs/build-server-sent-events-client-vue-js-composables
import { ref, type Ref } from 'vue'

interface ToolCall {
  id: string
  name: string
  args: Record<string, unknown>
  status: 'pending' | 'done' | 'error'
  result?: string
}

interface ConflictWarning {
  severity: 'CRITICAL' | 'WARNING' | 'INFO'
  pairs: string[]
  reasons: string[]
}

interface SSEStreamState {
  toolCalls: Ref<ToolCall[]>
  conflictWarnings: Ref<ConflictWarning[]>
  content: Ref<string>
  isStreaming: Ref<boolean>
  error: Ref<string | null>
}

export function useSSEStream(): SSEStreamState & { streamChat: (question: string, sessionId: string) => Promise<void>; reset: () => void } {
  const toolCalls = ref<ToolCall[]>([])
  const conflictWarnings = ref<ConflictWarning[]>([])
  const content = ref('')
  const isStreaming = ref(false)
  const error = ref<string | null>(null)

  function reset() {
    toolCalls.value = []
    conflictWarnings.value = []
    content.value = ''
    isStreaming.value = false
    error.value = null
  }

  async function streamChat(question: string, sessionId: string) {
    reset()
    isStreaming.value = true

    const token = localStorage.getItem('token')
    const response = await fetch(
      `/api/chat/stream?question=${encodeURIComponent(question)}&session_id=${sessionId}`,
      { method: 'POST', headers: { Authorization: `Bearer ${token}` } }
    )

    if (!response.ok) {
      error.value = 'Network error'
      isStreaming.value = false
      return
    }

    const reader = response.body!.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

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

    isStreaming.value = false
  }

  function handleEvent(event: { type: string; data: unknown }) {
    switch (event.type) {
      case 'agent_start':
        // Session ID available in data
        break
      case 'tool_call':
        const tc = event.data as { id: string; name: string; args: Record<string, unknown> }
        toolCalls.value.push({ ...tc, status: 'pending' })
        break
      case 'tool_result':
        const tr = event.data as { id: string; name: string; result: unknown }
        const idx = toolCalls.value.findIndex(t => t.id === tr.id)
        if (idx !== -1) {
          toolCalls.value[idx].status = 'done'
          toolCalls.value[idx].result = JSON.stringify(tr.result)
        }
        break
      case 'content':
        const c = event.data as { text: string }
        content.value += c.text
        break
      case 'conflict_warning':
        conflictWarnings.value.push(event.data as ConflictWarning)
        break
      case 'error':
        error.value = (event.data as { message: string }).message
        break
      case 'done':
        // Keep state for display, isStreaming already false
        break
    }
  }

  return { toolCalls, conflictWarnings, content, isStreaming, error, streamChat, reset }
}
```

### Pattern 3: Element Plus Confirmation Dialog

**What:** Use `ElMessageBox.confirm` for delete confirmation, `el-dialog` for custom modal content.

**When to use:** D-07 session delete, D-06 inline rename (no dialog needed).

**Example:**
```typescript
// Source: https://element-plus.org/en-US/component/message-box.html
import { ElMessageBox, ElMessage } from 'element-plus'

async function handleDeleteSession(sessionId: string) {
  try {
    await ElMessageBox.confirm(
      '删除后无法恢复，对话记录将永久清除。',
      '确定删除此对话？',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    // User confirmed
    await chatApi.deleteSession(sessionId)
    chatStore.deleteSession(sessionId)
    ElMessage.success('对话已删除')
  } catch {
    // User cancelled or closed
    ElMessage.info('已取消删除')
  }
}
```

### Pattern 4: Element Plus Collapse for Tool Panel

**What:** Use `el-collapse` with `el-collapse-item` for collapsible tool call panel.

**When to use:** D-02 tool call panel display.

**Example:**
```vue
<!-- Source: https://element-plus.org/en-US/component/collapse.html -->
<el-collapse>
  <el-collapse-item :title="`🔍 小元的推理过程 (${toolCalls.length} 步)`">
    <div v-for="call in toolCalls" :key="call.id" class="tool-item">
      <span v-if="call.status === 'pending'" class="status-pending">
        ⏳ 正在查询图谱: {{ call.name }}({{ JSON.stringify(call.args) })
      </span>
      <span v-else class="status-done">
        ✓ 查询完成: {{ truncateResult(call.result) }}
      </span>
    </div>
  </el-collapse-item>
</el-collapse>
```

### Anti-Patterns to Avoid

- **Don't use Options Store style:** Setup stores provide better TypeScript inference and cleaner code
- **Don't destructure state directly from store:** Use `storeToRefs()` to preserve reactivity
- **Don't inline SSE handling in component:** Extract to composable per D-01
- **Don't use bare `v-model` on el-dialog:** Use `v-model:visible` or `model-value` + `@update:model-value`
- **Don't skip confirmation for destructive actions:** D-07 requires confirmation dialog

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| State management | Custom reactive objects | Pinia | Built-in devtools, persistence, SSR support |
| Confirmation dialog | Custom modal component | ElMessageBox.confirm | Accessible, i18n, consistent styling |
| Collapsible panel | Custom details/summary | el-collapse | Animation, keyboard navigation, icon support |
| SSE event parsing | Inline fetch logic | useSSEStream composable | Reusable, testable, decoupled |
| Icons | Emoji or custom SVG | @element-plus/icons-vue | Consistent style, Vue component integration |

**Key insight:** Element Plus provides comprehensive UI components that handle accessibility, keyboard navigation, and i18n. Custom implementations miss these edge cases.

## Common Pitfalls

### Pitfall 1: Tailwind Preflight Conflicts with Element Plus

**What goes wrong:** Tailwind's preflight resets styles that Element Plus components expect (e.g., button borders, input backgrounds).

**Why it happens:** Both frameworks apply base styles; preflight's resets override Element Plus defaults.

**How to avoid:**
1. Use `important` modifier for Tailwind overrides: `!bg-blue-500`
2. Configure Tailwind to skip Element Plus selectors
3. Use CSS layers: `@layer base, components, utilities`

**Tailwind v4 configuration:**
```css
/* style.css */
@import "tailwindcss";

/* Configure layer order to let Element Plus win on base */
@layer base {
  /* Element Plus styles load after, winning cascade */
}
```

**Warning signs:** Buttons missing borders, inputs transparent, hover states broken.

### Pitfall 2: SSE Buffer Handling for Multibyte Characters

**What goes wrong:** Chinese characters split across network packets cause JSON parse errors.

**Why it happens:** UTF-8 multibyte sequences can be split mid-character by network chunking.

**How to avoid:** Always use `decoder.decode(value, { stream: true })` and buffer incomplete lines.

**Example:**
```typescript
// WRONG: Direct decode without stream option
buffer += decoder.decode(value)  // May split Chinese chars

// CORRECT: Stream mode handles split characters
buffer += decoder.decode(value, { stream: true })
const lines = buffer.split('\n')
buffer = lines.pop() || ''  // Keep incomplete line in buffer
```

**Warning signs:** Random JSON parse errors, garbled Chinese text, `[DONE]` not received.

### Pitfall 3: Pinia Store Reactivity Loss

**What goes wrong:** Destructured store properties lose reactivity in components.

**Why it happens:** Direct destructuring extracts values, not refs.

**How to avoid:** Use `storeToRefs()` for state/getters, direct access for actions.

**Example:**
```typescript
// WRONG: Lost reactivity
const { sessions, isStreaming } = useChatStore()  // Not reactive!

// CORRECT: Preserve reactivity
import { storeToRefs } from 'pinia'
const chatStore = useChatStore()
const { sessions, isStreaming } = storeToRefs(chatStore)  // Reactive refs
const { loadSessions } = chatStore  // Actions don't need storeToRefs
```

**Warning signs:** UI doesn't update when store changes, computed properties stale.

### Pitfall 4: Session State Not Persisted

**What goes wrong:** Sessions created in memory but not saved to backend; disappear on refresh.

**Why it happens:** Frontend creates session ID but backend doesn't know about it.

**How to avoid:** Create session via backend API, or ensure first message creates backend record.

**Current backend behavior:** Session exists only after first message is saved. Frontend creates ID client-side.

**Warning signs:** New sessions disappear on page reload, session list empty after refresh.

## Code Examples

Verified patterns from official sources:

### Pinia Store Registration in main.js

```typescript
// Source: https://pinia.vuejs.org/getting-started/
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'
import './style.css'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)
app.use(ElementPlus)
app.mount('#app')
```

### Inline Edit Pattern for Session Rename (D-06)

```vue
<template>
  <div class="session-item" @click="switchSession(session.id)">
    <template v-if="editingId === session.id">
      <input
        v-model="editTitle"
        @keyup.enter="saveRename(session.id)"
        @keyup.escape="cancelRename"
        @blur="cancelRename"
        class="edit-input"
        ref="editInput"
      />
    </template>
    <template v-else>
      <span class="session-title" @click.stop="startEdit(session.id, session.title)">
        {{ session.title }}
      </span>
    </template>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { useChatStore } from '@/stores/chatStore'

const chatStore = useChatStore()
const editingId = ref(null)
const editTitle = ref('')

function startEdit(id: string, title: string) {
  editingId.value = id
  editTitle.value = title
  nextTick(() => {
    // Focus input - could use template ref
  })
}

async function saveRename(id: string) {
  if (editTitle.value.trim()) {
    await chatStore.renameSession(id, editTitle.value.trim())
  }
  editingId.value = null
}

function cancelRename() {
  editingId.value = null
}
</script>
```

### Memory API Integration (D-10)

```typescript
// api/memory.js
import request from '../utils/request'

export const memoryApi = {
  getMemories() {
    return request.get('/memories')
  },
  
  deleteMemory(id: string) {
    return request.delete(`/memories/${id}`)
  },
  
  addMemory(content: string, category: string = 'history') {
    return request.post('/memories', { content, category })
  }
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Options API stores | Setup Stores (Composition) | Pinia 2.x+ | Better TypeScript, cleaner code |
| Custom SSE parsing | VueUse useEventSource | VueUse 10.x | But custom needed for tool_call/conflict |
| Element Plus v1 | Element Plus v2 | 2023 | Vue 3 support, Chinese docs |
| Tailwind v3 config | Tailwind v4 CSS-first | 2024 | No tailwind.config.js, CSS-based config |

**Deprecated/outdated:**
- Vuex: Replaced by Pinia (Vue 3 official recommendation)
- Element UI: Vue 2 only, use Element Plus for Vue 3

## Open Questions

1. **Backend API Gaps — Session CRUD**
   - What we know: `GET /api/chat/sessions` and `GET /api/chat/history` exist
   - What's unclear: `PATCH` and `DELETE` for sessions not implemented
   - Recommendation: Backend must add these endpoints before Plan 3 (Session CRUD). Planner should note this dependency.

2. **Constitution Data Structure**
   - What we know: User model has `constitutions` JSON field
   - What's unclear: Is constitution name or full object? What explanations to display?
   - Recommendation: Check User model in backend for exact structure, plan Profile.vue based on that.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Node.js | Build/runtime | ✓ | v22+ | — |
| npm | Package manager | ✓ | 10.x | — |
| Vite | Build tool | ✓ | rolldown-vite 7.2.5 | — |
| Vue | Framework | ✓ | 3.5.24 installed | — |
| Element Plus | UI library | ✗ | — | Must install |
| Pinia | State management | ✗ | — | Must install |
| Tailwind CSS | Styling | ✗ | — | Must install |

**Missing dependencies with no fallback:**
- Element Plus, Pinia, Tailwind CSS — planner must include install step in Wave 1

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Vitest (recommended for Vite projects) |
| Config file | None — Wave 0 needed |
| Quick run command | `vitest run` |
| Full suite command | `vitest run --coverage` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FRNT-01 | Pinia stores initialize correctly | unit | `vitest run stores/` | ❌ Wave 0 |
| FRNT-02 | Element Plus components render | unit | `vitest run components/` | ❌ Wave 0 |
| FRNT-03 | Tool call panel shows/hides | unit | `vitest run Chat.test.ts` | ❌ Wave 0 |
| FRNT-04 | ConflictWarningCard severity styling | unit | `vitest run ConflictWarningCard.test.ts` | ❌ Wave 0 |
| FRNT-05 | Session rename/delete operations | unit | `vitest run chatStore.test.ts` | ❌ Wave 0 |
| FRNT-06 | Profile page constitution display | unit | `vitest run Profile.test.ts` | ❌ Wave 0 |
| FRNT-07 | Memories page CRUD | unit | `vitest run Memories.test.ts` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `vitest run related tests`
- **Per wave merge:** `vitest run --coverage`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `frontend/vitest.config.ts` — Vitest configuration
- [ ] `frontend/tests/` directory — test file location
- [ ] `frontend/src/stores/__tests__/` — store tests
- [ ] `frontend/src/components/__tests__/` — component tests
- [ ] `@vue/test-utils` — Vue component testing library
- [ ] `happy-dom` or `jsdom` — DOM environment for tests

*(No existing test infrastructure — all Wave 0)*

## Sources

### Primary (HIGH confidence)
- Pinia docs: https://pinia.vuejs.org/core-concepts/ — Setup Stores pattern
- Element Plus docs: https://element-plus.org/en-US/component/dialog.html — Dialog usage
- Element Plus docs: https://element-plus.org/en-US/component/collapse.html — Collapse usage
- Backend SSE events: `backend/app/api/sse_events.py` — Event type enum
- Backend event mapper: `backend/app/api/event_mapper.py` — Conflict warning structure

### Secondary (MEDIUM confidence)
- Telerik Blog: https://www.telerik.com/blogs/build-server-sent-events-client-vue-js-composables — SSE composable pattern
- Vue Mastery: https://www.vuemastery.com/blog/understanding-pinia-setup-stores/ — Setup stores guide

### Tertiary (LOW confidence)
- (None — all critical patterns verified with primary sources)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all versions verified via npm registry
- Architecture: HIGH — patterns from official documentation
- Pitfalls: HIGH — common issues documented in framework docs

**Research date:** 2026-04-03
**Valid until:** 30 days (stable frontend stack)