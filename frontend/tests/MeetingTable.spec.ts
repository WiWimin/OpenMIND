import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import MeetingTable from '@/components/meetings/MeetingTable.vue'
import type { Meeting } from '@/types/meeting'

function meeting(overrides: Partial<Meeting> & Pick<Meeting, 'meeting_id' | 'title'>): Meeting {
  return {
    topic: null,
    meeting_time: null,
    status: 'scheduled',
    has_minutes: false,
    created_at: '2026-10-01T10:00:00+08:00',
    updated_at: '2026-10-01T10:00:00+08:00',
    archived_at: null,
    ...overrides,
  }
}

const beta = meeting({
  meeting_id: 'mtg_b',
  title: 'B 会议',
  meeting_time: '2026-12-20T10:00:00+08:00',
})
const alpha = meeting({
  meeting_id: 'mtg_a',
  title: 'A 会议',
  meeting_time: '2026-11-01T10:00:00+08:00',
})
const noTime = meeting({ meeting_id: 'mtg_n', title: '未排期会议', meeting_time: null })

function titles(wrapper: ReturnType<typeof mount>): string[] {
  return wrapper.findAll('.meeting-row__title').map((node) => node.text())
}

describe('MeetingTable 排序', () => {
  it('keeps the incoming order until a header is clicked', () => {
    const wrapper = mount(MeetingTable, { props: { meetings: [beta, noTime, alpha] } })
    expect(titles(wrapper)).toEqual(['B 会议', '未排期会议', 'A 会议'])
  })

  it('sorts by name and toggles direction', async () => {
    const wrapper = mount(MeetingTable, { props: { meetings: [beta, alpha] } })
    const sortName = wrapper.findAll('.meeting-list__sort')[0]

    await sortName.trigger('click')
    expect(titles(wrapper)).toEqual(['A 会议', 'B 会议'])

    await sortName.trigger('click')
    expect(titles(wrapper)).toEqual(['B 会议', 'A 会议'])
  })

  it('sorts by time and keeps meetings without a time at the bottom', async () => {
    const wrapper = mount(MeetingTable, { props: { meetings: [beta, noTime, alpha] } })
    const sortTime = wrapper
      .findAll('.meeting-list__sort')
      .find((node) => node.text().includes('会议时间'))

    await sortTime?.trigger('click')
    expect(titles(wrapper)).toEqual(['A 会议', 'B 会议', '未排期会议'])

    await sortTime?.trigger('click')
    expect(titles(wrapper)).toEqual(['B 会议', 'A 会议', '未排期会议'])
  })

  it('sorts by category when the category column is present', async () => {
    const wrapper = mount(MeetingTable, {
      props: {
        meetings: [beta, alpha],
        categoryOf: (item: Meeting) => (item.meeting_id === 'mtg_a' ? '项目例会' : '比赛答辩'),
      },
    })
    const sortCategory = wrapper
      .findAll('.meeting-list__sort')
      .find((node) => node.text().includes('分类'))

    await sortCategory?.trigger('click')
    // 「比赛答辩」拼音序在「项目例会」之前
    expect(titles(wrapper)).toEqual(['B 会议', 'A 会议'])
  })
})
