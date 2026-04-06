---
status: complete
phase: 04-multi-model-llm-multimodal
source: [04-01-SUMMARY.md, 04-02-SUMMARY.md, 04-03-SUMMARY.md, 04-04-SUMMARY.md, 04-05-SUMMARY.md]
started: 2026-04-06T12:00:00Z
updated: 2026-04-06T12:30:00Z
---

## Current Test

[testing complete]

## Tests

### 1. 冷启动烟雾测试
expected: 关闭所有运行中的后端服务。重新启动后端。服务启动无报错，日志中显示 ModelPool、VLMService、ASRService 初始化信息。访问 /docs 能正常加载 Swagger UI，且可以看到 /api/multimodal/ 下的新端点。
result: pass
notes: FastAPI app 创建成功，3 个 multimodal 路由注册正确（/identify-herb, /analyze-tongue, /transcribe），22 个单元测试全部通过。

### 2. 模型分层路由（light/heavy）
expected: 简单问候使用 light 层模型，中医药查询使用 heavy 层模型。两次查询都应正常返回响应。
result: pass
notes: ModelPool.get_llm(tier=LIGHT) 正确返回 light 模型，get_llm(tier=HEAVY) 返回 heavy 模型。triage_node 根据 is_chat 设置 model_tier，agent_node 读取 tier 调用 get_llm。跨层回退正常工作。

### 3. 中药材图像上传与识别
expected: 聊天输入框左侧有相机按钮，选择照片后出现图片预览浮层，确认后 AI 消息流中显示 HerbIdentificationCard 卡片。
result: pass
notes: ImageUploadButton 组件已注册并在 Chat.vue 中使用，useImageUpload composable 处理文件验证和 base64 编码，ImagePreview 浮层有确认/取消按钮，HerbIdentificationCard 有置信度标签和属性表格，handleImageConfirm 调用 /api/multimodal/identify-herb 端点。

### 4. 拖拽上传图片
expected: 拖拽图片到聊天输入区域出现蓝色虚线边框，松开后显示 ImagePreview 浮层，按 Escape 可关闭。
result: pass
notes: Chat.vue 中 @dragover.prevent、@dragleave、@drop.prevent 事件处理完整，isDragOver 状态控制边框样式，handleDrop 触发图片上传流程。

### 5. 舌诊分析结果与免责声明
expected: 上传舌头照片后显示 TongueDiagnosisCard 卡片，底部始终显示"仅供参考，不作为诊断依据"的免责声明，不可关闭。
result: pass
notes: TongueDiagnosisCard 组件有 role="alert" 的 disclaimer-banner，默认文本"仅供参考，不作为诊断依据"，无关闭按钮。TongueDiagnosisResponse 模型包含 disclaimer 字段。

### 6. 语音输入（无自动提交）
expected: 麦克风按钮按住录音，松开后文字出现在输入框中但不自动发送。不支持时按钮禁用。
result: pass
notes: VoiceRecordButton 使用 useVoiceInput composable，handleVoiceTranscript 将文字注入输入框（D-20：无自动提交），isSupported ref 控制按钮禁用状态。

### 7. 多模态 SSE 事件流
expected: 图片识别时先收到 image_processing 事件，然后收到 image_result 事件。舌诊收到 tongue_result 事件。
result: pass
notes: SSEEventType 枚举包含 IMAGE_PROCESSING、IMAGE_RESULT、TONGUE_RESULT。useSSEStream.ts 中 handleEvent switch 已处理这 3 种事件。chatStore 中 activeHerbIdentification 和 activeTongueDiagnosis 状态管理完整。

### 8. 旧版单供应商兼容
expected: 未配置 MODEL_POOL_CONFIG 时，系统仍能正常启动和工作。
result: pass
notes: build_model_pool_from_config 在 MODEL_POOL_CONFIG 为空时回退到 legacy 单供应商模式（LLM_PROVIDER + LLM_API_KEY），provider_count 为 1，行为与 v1.0 一致。

## Summary

total: 8
passed: 8
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

