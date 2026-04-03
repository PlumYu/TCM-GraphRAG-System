---
phase: 06-frontend
status: context_gathered
created_at: 2026-04-02T18:30:00Z
discussed_areas:
  - SSE 事件处理 + 冲突警告 UI
  - 状态管理架构
  - 会话管理功能
  - 新增页面设计
dependencies:
  - Phase 05: API + SSE Protocol (SSEEventType, SSE event structure)
  - Phase 04: ReAct Agent (tool definitions, memory service)
---

# Phase 6: Frontend — Implementation Context

## Objective

Build a professional product-grade frontend interface that exposes Agent reasoning steps, surfaces conflict warnings prominently, and enables session and memory management.

## Prior Context Applied

### From Phase 05: API + SSE Protocol

- **SSEEventType enum**: `agent_start`, `tool_call`, `tool_result`, `content`, `conflict_warning`, `done`, `error`
- **Event payload structure**: `{"type": "<event_type>", "data": {...}}`
- **conflict_warning data**: `{severity: "CRITICAL"|"WARNING"|"INFO", pairs: list[str], reasons: list[str]}`
- **tool_call data**: `{name: str, args: dict, id: str}`
- **tool_result data**: `{name: str, result: dict, id: str}`

### From Phase 04: ReAct Agent + Memory

- **Memory Service API**: `GET/POST/DELETE /api/memories`
- **Memory categories**: `constitution`, `allergies`, `preferences`, `history`
- **Tool definitions**: `search_drug_by_name`, `check_drug_conflicts`, `get_user_constitution`, `hybrid_retrieve`

## Decisions

### D-01: SSE Event Handling — useSSEStream Composable

**Decision**: Extract SSE parsing logic into `composables/useSSEStream.ts` composable.

**Rationale**: Vue 3 Composition API best practice. Decouples SSE logic from Chat.vue component, enables testability and reusability.

**Implementation**:
```typescript
// composables/useSSEStream.ts
interface SSEStreamState {
  toolCalls: Ref<ToolCall[]>
  conflictWarnings: Ref<ConflictWarning[]>
  content: Ref<string>
  isStreaming: Ref<boolean>
  error: Ref<string | null>
}

function useSSEStream() {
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
    
    // SSE parsing logic
    // Handle each event type
  }

  return { toolCalls, conflictWarnings, content, isStreaming, error, streamChat, reset }
}
```

**How to apply**: Create composable file, refactor Chat.vue to use it instead of inline SSE handling.

---

### D-02: Tool Call Panel — Collapsible Status List

**Decision**: Display tool calls in a collapsible `<details>` panel with real-time status updates.

**Rationale**: Reuses existing Chat.vue `<details>` pattern, maintains UI consistency.

**UI structure**:
```
▼ 🔍 小元的推理过程 (2 步)
  ├─ ⏳ 正在查询图谱: search_drug_by_name("人参")
  └─ ✓ 查询完成: 找到 3 个相关药物
```

**Implementation**:
- Tool call starts: `tool_call` event → append to list with spinner
- Tool call ends: `tool_result` event → update status to ✓ and show brief result
- Panel title shows count of tool calls

---

### D-03: Conflict Warning Card — Independent Component

**Decision**: Create `ConflictWarningCard.vue` component with severity-based styling.

**Rationale**: Component-based design, single responsibility, reusable and testable.

**Component props**:
```typescript
interface ConflictWarningCardProps {
  severity: 'CRITICAL' | 'WARNING' | 'INFO'
  pairs: string[]      // e.g., ["人参 + 藜芦"]
  reasons: string[]    // e.g., ["十八反：人参反藜芦"]
}
```

**Styling**:
- CRITICAL: `border-red-500 bg-red-50 text-red-900`
- WARNING: `border-yellow-500 bg-yellow-50 text-yellow-900`
- INFO: `border-blue-500 bg-blue-50 text-blue-900`

**Placement**: Render above message content, stack vertically for multiple warnings.

---

### D-04: Store Architecture — 2 Stores by Domain

**Decision**: Implement `authStore` and `chatStore`. SSE state belongs to chatStore.

**Rationale**: Domain-driven store划分. auth is global persistent state, chat is session state. SSE is chat substate, not independent domain.

**Store structure**:
```typescript
// stores/authStore.ts
const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token'),
    username: localStorage.getItem('username'),
    constitution: JSON.parse(localStorage.getItem('constitution') || '[]'),
    preferences: JSON.parse(localStorage.getItem('preferences') || '{}'),
  }),
  actions: {
    login, logout, updateConstitution
  }
})

// stores/chatStore.ts
const useChatStore = defineStore('chat', {
  state: () => ({
    sessions: [] as Session[],
    currentSessionId: '',
    messages: {} as Record<string, Message[]>,
    // SSE state (cleared on each new message)
    activeToolCalls: [],
    activeConflictWarnings: [],
    isStreaming: false,
  }),
  actions: {
    loadSessions, createSession, renameSession, deleteSession,
    switchSession, sendMessage, clearSSEState
  }
})
```

---

### D-05: SSE State Lifecycle

**Decision**: Clear `activeToolCalls` and `activeConflictWarnings` on each new message send. Retain final state after `done`/`error` for user review.

**Rationale**: User needs to see complete reasoning trace and warnings, but new conversations need fresh state.

**Implementation**:
- `sendMessage()` calls `clearSSEState()`
- `done`/`error` event: keep state for display
- Next message send: clear and start fresh

---

### D-06: Session Rename — Inline Edit + Backend Persistence

**Decision**: Click session title to enable inline editing. Persist to backend via new API.

**Rationale**: Best UX — no modal interruption. Persistence required for cross-device consistency.

**Backend API needed**:
```
PATCH /api/chat/sessions/{session_id}
Body: { title: string }
```

**Implementation**:
- Click title → input field appears
- Enter → save, Escape → cancel
- Update local state + backend

---

### D-07: Session Delete — Confirm + Smart Navigation

**Decision**: Show confirmation dialog before delete. After deletion, switch to most recent session or create new.

**Rationale**: Prevent accidental deletion. Smart navigation maintains flow.

**Backend API needed**:
```
DELETE /api/chat/sessions/{session_id}
```

**Implementation**:
- Delete icon (trash) on session hover
- Click → confirmation dialog
- Confirm → delete from backend + local state
- Navigate to `sessions[0]` or create new session

---

### D-08: Route Structure — Separated Concerns

**Decision**: New routes `/profile` and `/memories` under MainLayout.

**Rationale**: Profile and memories are user-level features, separate from chat. Independent routes enable direct access and future expansion.

**Routes**:
```javascript
{ path: 'profile', component: Profile },      // 体质档案
{ path: 'memories', component: Memories },    // 记忆管理
```

**Navigation**: Update MainLayout sidebar with 5 items.

---

### D-09: Profile Page Design

**Decision**: Display current constitution with explanations and re-assessment CTA.

**Content**:
- Current constitution cards (e.g., "气虚质", "阳虚质")
- Constitution explanation (characteristics, dietary recommendations)
- "重新测评" button → navigate to `/constitution`

**Layout**: Centered card layout, mobile-friendly.

---

### D-10: Memories Page Design

**Decision**: List memories grouped by category with delete functionality.

**Content**:
- Group by: constitution, allergies, preferences, history
- Each memory: content + created_at + delete button
- Support batch delete

**Layout**: Collapsible panels per category, list items with hover delete.

---

### D-11: Sidebar Navigation Update

**Decision**: Add 5 navigation items to MainLayout sidebar.

**Structure**:
```
🏠 首页        → /home
💬 对话        → /chat
🌿 体质档案    → /profile
🧠 记忆管理    → /memories
📊 知识图谱    → /graph
```

**Implementation**: Update MainLayout.vue with navigation array and icons.

---

## Implementation Sequence

### Wave 1: Core Infrastructure

**Plan 1: Pinia Stores**
- Create `stores/authStore.ts`
- Create `stores/chatStore.ts`
- Update `main.js` to register Pinia
- Migrate existing Chat.vue state to stores

**Plan 2: SSE Composable + Components**
- Create `composables/useSSEStream.ts`
- Create `components/ConflictWarningCard.vue`
- Update Chat.vue to use composable and display structured events

### Wave 2: Session Management

**Plan 3: Session CRUD**
- Add backend API endpoints for rename/delete
- Update Chat.vue sidebar with rename/delete UI
- Connect to chatStore actions

### Wave 3: New Pages

**Plan 4: Profile Page**
- Create `views/Profile.vue`
- Add route and navigation

**Plan 5: Memories Page**
- Create `views/Memories.vue`
- Add route and navigation
- Connect to Memory Service API

---

## Requirements Coverage

| Requirement | Decision | Plan |
|-------------|----------|------|
| FRNT-01 | D-04 (Pinia stores) | Plan 1 |
| FRNT-02 | D-01, D-02 (SSE composable, tool panel) | Plan 2 |
| FRNT-03 | D-02 (Tool call panel) | Plan 2 |
| FRNT-04 | D-03 (Conflict warning card) | Plan 2 |
| FRNT-05 | D-06, D-07 (Session management) | Plan 3 |
| FRNT-06 | D-09 (Profile page) | Plan 4 |
| FRNT-07 | D-10 (Memories page) | Plan 5 |

---

## Files to Create/Modify

### New Files

- `frontend/src/stores/authStore.ts`
- `frontend/src/stores/chatStore.ts`
- `frontend/src/composables/useSSEStream.ts`
- `frontend/src/components/ConflictWarningCard.vue`
- `frontend/src/views/Profile.vue`
- `frontend/src/views/Memories.vue`

### Modified Files

- `frontend/src/main.js` — Register Pinia
- `frontend/src/App.vue` — Add Pinia provider if needed
- `frontend/src/views/Chat.vue` — Major refactor to use stores and composable
- `frontend/src/router/index.js` — Add new routes
- `frontend/src/layout/MainLayout.vue` — Update sidebar navigation
- `frontend/src/api/chat.js` — Add session rename/delete API calls

---

## Backend API Gaps

Phase 6 requires backend endpoints not yet implemented:

1. `PATCH /api/chat/sessions/{session_id}` — Rename session
2. `DELETE /api/chat/sessions/{session_id}` — Delete session

These should be added to `backend/app/routers/chat.py` before or during Phase 6 execution.

---

## Verification Checklist

Before Phase 6 completion, verify:

- [ ] Pinia stores registered and functional
- [ ] Chat.vue uses useSSEStream composable
- [ ] Tool call panel shows real-time updates
- [ ] Conflict warning cards render with correct severity colors
- [ ] Session rename works with inline edit
- [ ] Session delete works with confirmation
- [ ] Profile page displays constitution
- [ ] Memories page shows and deletes memories
- [ ] Sidebar has 5 navigation items