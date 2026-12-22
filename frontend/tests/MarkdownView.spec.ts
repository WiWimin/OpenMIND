import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import MarkdownView from '@/components/MarkdownView.vue'

describe('MarkdownView', () => {
  it('renders markdown headings, lists and tables', () => {
    const wrapper = mount(MarkdownView, {
      props: {
        content: ['## 会议信息', '', '- 主题：季度评审', '', '| 任务 | 负责人 |', '| --- | --- |', '| 核对数据 | 李四 |'].join('\n'),
      },
    })

    expect(wrapper.find('h2').text()).toBe('会议信息')
    expect(wrapper.find('ul').exists()).toBe(true)
    expect(wrapper.find('table').exists()).toBe(true)
  })

  it('normalises legacy html content instead of printing tags', () => {
    const wrapper = mount(MarkdownView, {
      props: { content: '<h2>会议信息</h2><ul><li>主题：季度评审</li></ul>' },
    })

    expect(wrapper.find('h2').text()).toBe('会议信息')
    expect(wrapper.text()).not.toContain('<h2>')
  })

  it('never injects raw html from model output', () => {
    const wrapper = mount(MarkdownView, { props: { content: '<script>alert(1)</script>' } })

    expect(wrapper.find('script').exists()).toBe(false)
    expect(wrapper.html()).not.toContain('<script')
  })
})
