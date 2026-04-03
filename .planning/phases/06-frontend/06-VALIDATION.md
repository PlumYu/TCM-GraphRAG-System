---
phase: 06
slug: frontend
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-03
---

# Phase 6: Frontend — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Vitest (Vite-native test runner) |
| **Config file** | None — Wave 0 installs |
| **Quick run command** | `cd frontend && npm run test` |
| **Full suite command** | `cd frontend && npm run test:coverage` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `npm run test` (related tests only)
- **After every plan wave:** Run `npm run test:coverage`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | FRNT-01 | unit | `vitest run stores/` | ❌ W0 | ⬜ pending |
| 06-01-02 | 01 | 1 | FRNT-01 | unit | `vitest run authStore.test.ts` | ❌ W0 | ⬜ pending |
| 06-01-03 | 01 | 1 | FRNT-01 | unit | `vitest run chatStore.test.ts` | ❌ W0 | ⬜ pending |
| 06-02-01 | 02 | 1 | FRNT-02, FRNT-03 | unit | `vitest run useSSEStream.test.ts` | ❌ W0 | ⬜ pending |
| 06-02-02 | 02 | 1 | FRNT-04 | unit | `vitest run ConflictWarningCard.test.ts` | ❌ W0 | ⬜ pending |
| 06-02-03 | 02 | 1 | FRNT-03 | unit | `vitest run Chat.test.ts` | ❌ W0 | ⬜ pending |
| 06-03-01 | 03 | 2 | FRNT-05 | unit | `vitest run chatStore.test.ts` | ❌ W0 | ⬜ pending |
| 06-03-02 | 03 | 2 | FRNT-05 | e2e | Manual: UI test rename/delete | — | ⬜ pending |
| 06-04-01 | 04 | 3 | FRNT-06 | unit | `vitest run Profile.test.ts` | ❌ W0 | ⬜ pending |
| 06-05-01 | 05 | 3 | FRNT-07 | unit | `vitest run Memories.test.ts` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `frontend/vitest.config.ts` — Vitest configuration file
- [ ] `frontend/tests/setup.ts` — Test setup with happy-dom
- [ ] `frontend/src/stores/__tests__/authStore.test.ts` — Auth store tests stub
- [ ] `frontend/src/stores/__tests__/chatStore.test.ts` — Chat store tests stub
- [ ] `frontend/src/composables/__tests__/useSSEStream.test.ts` — SSE composable tests stub
- [ ] `frontend/src/components/__tests__/ConflictWarningCard.test.ts` — Warning card tests stub
- [ ] Install: `npm install -D vitest @vue/test-utils happy-dom`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| SSE streaming UX | FRNT-02, FRNT-03 | Real-time visual feedback hard to automate | 1. Start chat, ask question, verify tool panel shows real-time updates |
| Session rename inline edit | FRNT-05 | Focus/blur timing fragile in tests | 1. Hover session, click title, type new name, Enter to save |
| Session delete confirmation | FRNT-05 | Dialog interaction timing | 1. Click delete icon, verify dialog appears, confirm delete |
| Conflict warning card styling | FRNT-04 | Visual color verification | 1. Trigger conflict query, verify CRITICAL=red, WARNING=yellow, INFO=blue |
| Navigation active state | D-11 | CSS state visual | 1. Click each nav item, verify active styling changes |
| Mobile responsive | UI-SPEC | Viewport size testing | 1. Resize browser, verify sidebar collapses at <768px |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending