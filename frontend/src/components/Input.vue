<template>
  <div class="input-wrapper">
    <label v-if="label">{{ label }}</label>
    <div class="input-box">
      <span v-if="$slots.prefix" class="prefix-icon">
        <slot name="prefix"></slot>
      </span>
      <input 
        :type="type" 
        :value="modelValue"
        @input="$emit('update:modelValue', $event.target.value)"
        :placeholder="placeholder"
        @keyup.enter="$emit('enter')"
      />
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: String,
  label: String,
  type: { type: String, default: 'text' },
  placeholder: String
})
defineEmits(['update:modelValue', 'enter'])
</script>

<style scoped>
.input-wrapper { display: flex; flex-direction: column; margin-bottom: 20px; text-align: left; } /* 增加一点间距 */
label { font-size: 14px; font-weight: 600; margin-bottom: 8px; color: var(--text-main); } /* 加粗一点 label */

.input-box {
  display: flex; align-items: center;
  border: 1px solid var(--border-color); /* 默认浅灰色边框 */
  border-radius: var(--radius);
  background: white; /* 确保背景是白色 */
  transition: all 0.3s ease; /* 让变化顺滑一点 */
  padding: 0 12px;
}

/* ✅ 重点修改这里：聚焦时的样式 */
.input-box:focus-within {
  border-color: var(--primary-color); /* 边框变成主题绿 */
  /* 加一个淡淡的绿色光晕阴影，显得高级 */
  box-shadow: 0 0 0 3px rgba(16, 163, 127, 0.15);
  /* 如果你不喜欢背景变色，就删掉下面这行背景色设置，保持白色 */
  /* background-color: #f0fdf9; */ 
}

input {
  flex: 1; border: none; outline: none; padding: 14px 0; font-size: 15px; color: var(--text-main); background: transparent;
}
/* 尝试覆盖浏览器默认的自动填充背景色（不一定所有浏览器都有效） */
input:-webkit-autofill {
  -webkit-box-shadow: 0 0 0 1000px white inset !important;
}

.prefix-icon { margin-right: 8px; display: flex; color: var(--text-light); }
</style>