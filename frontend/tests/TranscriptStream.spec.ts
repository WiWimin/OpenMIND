import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import TranscriptStream from '@/components/TranscriptStream.vue'
import type { TranscriptEntry } from '@/types/audio'

const entries: TranscriptEntry[] = [
  { key: 'seg-1', kind: 'segment', seq: 1, time: '00:05', text: '第一段内容', marker: null },
  {
    key: 'rec-1',
    kind: 'record',
    seq: null,
    recordId: 'rec_1',
    time: '00:09',
    text: '第二条记录',
    marker: null,
  },
]

function mountStream(editingKey: string | null = null) {
  return mount(TranscriptStream, {
    props: { entries, selectable: false, editingKey },
    slots: {
      'record-edit': '<textarea class="stub-editor" />',
      'record-actions': '<button class="stub-action">编辑</button>',
    },
  })
}

describe('TranscriptStream', () => {
  it('renders every entry text when nothing is being edited', () => {
    const wrapper = mountStream()

    expect(wrapper.findAll('.stream__text')).toHaveLength(2)
    expect(wrapper.text()).toContain('第一段内容')
    expect(wrapper.find('.stub-editor').exists()).toBe(false)
  })

  it('replaces only the edited entry text with the edit slot', () => {
    const wrapper = mountStream('rec-1')

    // 原位替换：被编辑的条目不再渲染正文 <p>，只留一个编辑控件
    expect(wrapper.findAll('.stream__text')).toHaveLength(1)
    expect(wrapper.text()).toContain('第一段内容')
    expect(wrapper.text()).not.toContain('第二条记录')
    expect(wrapper.findAll('.stub-editor')).toHaveLength(1)
  })
})
