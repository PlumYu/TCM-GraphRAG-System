import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ConflictWarningCard from '../ConflictWarningCard.vue'

describe('ConflictWarningCard', () => {
  it('renders CRITICAL severity with red classes', () => {
    const wrapper = mount(ConflictWarningCard, {
      props: {
        severity: 'CRITICAL',
        pairs: ['人参 + 藜芦'],
        reasons: ['十八反：人参反藜芦']
      }
    })
    expect(wrapper.classes()).toContain('border-red-500')
    expect(wrapper.classes()).toContain('bg-red-50')
    expect(wrapper.text()).toContain('配伍禁忌提醒')
    expect(wrapper.text()).toContain('人参 + 藜芦')
    expect(wrapper.text()).toContain('十八反：人参反藜芦')
  })

  it('renders WARNING severity with yellow classes', () => {
    const wrapper = mount(ConflictWarningCard, {
      props: {
        severity: 'WARNING',
        pairs: ['黄芪 + 白术'],
        reasons: ['建议间隔服用']
      }
    })
    expect(wrapper.classes()).toContain('border-yellow-500')
    expect(wrapper.classes()).toContain('bg-yellow-50')
    expect(wrapper.text()).toContain('建议间隔服用')
  })

  it('renders INFO severity with blue classes', () => {
    const wrapper = mount(ConflictWarningCard, {
      props: {
        severity: 'INFO',
        pairs: ['甘草 + 大枣'],
        reasons: ['可增强补气效果']
      }
    })
    expect(wrapper.classes()).toContain('border-blue-500')
    expect(wrapper.classes()).toContain('bg-blue-50')
  })

  it('displays pairs and reasons from props', () => {
    const wrapper = mount(ConflictWarningCard, {
      props: {
        severity: 'CRITICAL',
        pairs: ['人参 + 藜芦', '乌头 + 半夏'],
        reasons: ['十八反：人参反藜芦', '十八反：乌头反半夏']
      }
    })
    expect(wrapper.text()).toContain('人参 + 藜芦')
    expect(wrapper.text()).toContain('乌头 + 半夏')
    expect(wrapper.text()).toContain('冲突组合')
    expect(wrapper.text()).toContain('原因')
  })
})
