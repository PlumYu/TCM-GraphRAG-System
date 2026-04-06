---
status: partial
phase: 04-multi-model-llm-multimodal
source: [04-VERIFICATION.md]
started: 2026-04-06T00:00:00Z
updated: 2026-04-06T00:00:00Z
---

## Current Test

[awaiting human testing]

## Tests

### 1. Multi-model tier routing log confirmation
expected: Send "你好" logs tier=light, "枸杞有什么功效" logs tier=heavy
result: [pending]

### 2. Herb image identification end-to-end
expected: Upload herb photo shows HerbIdentificationCard with confidence badge and properties
result: [pending]

### 3. Tongue diagnosis disclaimer always-visible
expected: "仅供参考，不作为诊断依据" permanently shown, no dismiss button
result: [pending]

### 4. Voice input no auto-submit
expected: Transcript in input field, requires manual Send click
result: [pending]

### 5. Drag-and-drop image preview
expected: Blue dashed border on hover, ImagePreview with confirm/cancel on drop
result: [pending]

## Summary

total: 5
passed: 0
issues: 0
pending: 5
skipped: 0
blocked: 0

## Gaps
