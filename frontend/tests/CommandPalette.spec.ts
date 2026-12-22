import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import * as meetingsApi from '@/api/meetings'
import * as searchApi from '@/api/search'
import CommandPalette from '@/components/CommandPalette.vue'
import type { ListData } from '@/types/api'
import type { Meeting } from '@/types/meeting'
import type { SearchHit, SearchResult } from '@/types/search'

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }))

vi.mock('vue-router', () => ({ useRouter: () => ({ push: pushMock }) }))
vi.mock('@/api/meetings', () => ({ listMeetings: vi.fn() }))
vi.mock('@/api/search', () => ({ searchAll: vi.fn() }))

const meeting: Meeting = {
  meeting_id: 'mtg_recent',
  title: '最近的周会',
  topic: null,
  meeting_time: '2026-12-20T10:00:00+08:00',
  status: 'scheduled',
  created_at: '2026-12-19T09:00:00+08:00',
  updated_at: '2026-12-19T09:00:00+08:00',
  archived_at: null,
}

function listOf<T>(items: T[]): ListData<T> {
  return { items, pagination: { page: 1, page_size: 6, total: items.length, total_pages: 1 } }
}

function hit(
  overrides: Partial<SearchHit> & Pick<SearchHit, 'hit_type' | 'hit_id' | 'title'>,
): SearchHit {
  return {
    subtitle: null,
    snippet: null,
    meeting_id: null,
    meeting_title: null,
    updated_at: null,
    ...overrides,
  }
}

function resultOf(items: SearchHit[], counts: Partial<SearchResult['counts']>): SearchResult {
  return {
    query: '预算',
    returned: items.length,
    counts: { meeting: 0, record: 0, minutes: 0, material: 0, task: 0, ...counts },
    items,
  }
}

const meetingHit = hit({
  hit_type: 'meeting',
  hit_id: 'mtg_budget',
  title: 'Q3 预算评审会',
  subtitle: '已排期 · 2026-12-10 14:00',
  meeting_id: 'mtg_budget',
  meeting_title: 'Q3 预算评审会',
})

const recordHit = hit({
  hit_type: 'record',
  hit_id: 'rec_1',
  title: 'Q3 预算评审会',
  subtitle: '语音转写 · 2026-12-10 15:00',
  snippet: '后端确认预算审批接口本周上线',
  meeting_id: 'mtg_budget',
  meeting_title: 'Q3 预算评审会',
})

const taskHit = hit({
  hit_type: 'task',
  hit_id: 'tsk_1',
  title: '补预算明细表',
  subtitle: '待办 · 截止 2026-12-31',
})

async function mountOpen() {
  vi.mocked(meetingsApi.listMeetings).mockResolvedValue(listOf([meeting]))
  const wrapper = mount(CommandPalette, { props: { open: false } })
  // 面板由快捷键打开：watch 在 open 变化时才拉数据
  await wrapper.setProps({ open: true })
  await flushPromises()
  return wrapper
}

type Palette = Awaited<ReturnType<typeof mountOpen>>

/** 输入关键词并推进防抖（面板对输入做了 250ms 防抖） */
async function typeKeyword(wrapper: Palette, text: string) {
  await wrapper.get('.cmdk__input').setValue(text)
  await vi.advanceTimersByTimeAsync(300)
  await flushPromises()
}

describe('CommandPalette', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    pushMock.mockReset()
    vi.mocked(meetingsApi.listMeetings).mockReset()
    vi.mocked(searchApi.searchAll).mockReset()
    vi.mocked(searchApi.searchAll).mockResolvedValue(
      resultOf([meetingHit, recordHit, taskHit], { meeting: 1, record: 6, task: 2 }),
    )
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('空关键词只展示页面/动作与最近会议，不打搜索接口', async () => {
    const wrapper = await mountOpen()

    expect(wrapper.text()).toContain('跳转')
    expect(wrapper.text()).toContain('动作')
    expect(wrapper.text()).toContain('最近会议')
    expect(wrapper.text()).toContain('最近的周会')
    expect(searchApi.searchAll).not.toHaveBeenCalled()
  })

  it('输入关键词后按分组成组展示命中的会议、记录与任务', async () => {
    const wrapper = await mountOpen()

    await typeKeyword(wrapper, '预算')

    expect(searchApi.searchAll).toHaveBeenCalledWith({ q: '预算', limit: 5 })
    const labels = wrapper.findAll('.cmdk__group-label').map((node) => node.text())
    expect(labels.some((label) => label.startsWith('会议'))).toBe(true)
    expect(labels.some((label) => label.startsWith('会议记录') && label.includes('共 6 条'))).toBe(
      true,
    )
    expect(wrapper.text()).toContain('Q3 预算评审会')
    expect(wrapper.text()).toContain('预算审批接口')
    expect(wrapper.text()).toContain('补预算明细表')
  })

  it('命中总数大于展示条数时给出截断提示，并高亮关键词', async () => {
    const wrapper = await mountOpen()

    await typeKeyword(wrapper, '预算')

    // 命中 9 条、实际展示 3 条
    expect(wrapper.get('.cmdk__summary').text()).toContain('当前展示 3 条')
    expect(wrapper.findAll('mark.cmdk__mark').length).toBeGreaterThan(0)
  })

  it('点击记录命中跳到录音转写页并带上会议 ID', async () => {
    const wrapper = await mountOpen()
    await typeKeyword(wrapper, '预算')

    const recordItem = wrapper
      .findAll('.cmdk__item')
      .find((node) => node.text().includes('语音转写'))
    expect(recordItem).toBeTruthy()

    await recordItem?.trigger('click')
    expect(pushMock).toHaveBeenCalledWith({
      name: 'new-meeting-asr',
      query: { meetingId: 'mtg_budget' },
    })
    expect(wrapper.emitted('close')).toBeTruthy()
  })

  it('点击任务命中跳到任务页并聚焦该任务', async () => {
    const wrapper = await mountOpen()
    await typeKeyword(wrapper, '预算')

    const taskItem = wrapper.findAll('.cmdk__item').find((node) => node.text().includes('补预算明细表'))
    await taskItem?.trigger('click')

    expect(pushMock).toHaveBeenCalledWith({ name: 'tasks', query: { focus: 'tsk_1' } })
  })

  it('搜索失败时展示错误并可重试', async () => {
    vi.mocked(searchApi.searchAll).mockRejectedValueOnce(new Error('网络异常'))
    const wrapper = await mountOpen()

    await typeKeyword(wrapper, '预算')
    expect(wrapper.get('.cmdk__hint--error').text()).toContain('网络异常')

    vi.mocked(searchApi.searchAll).mockResolvedValueOnce(
      resultOf([meetingHit], { meeting: 1 }),
    )
    await wrapper.get('.cmdk__retry').trigger('click')
    await flushPromises()

    expect(wrapper.find('.cmdk__hint--error').exists()).toBe(false)
    expect(wrapper.text()).toContain('Q3 预算评审会')
  })

  it('连续输入只发起最后一次查询', async () => {
    const wrapper = await mountOpen()

    await wrapper.get('.cmdk__input').setValue('预')
    await vi.advanceTimersByTimeAsync(100)
    await typeKeyword(wrapper, '预算')

    expect(searchApi.searchAll).toHaveBeenCalledTimes(1)
    expect(searchApi.searchAll).toHaveBeenCalledWith({ q: '预算', limit: 5 })
  })

  it('焦点不在输入框时方向键与 Esc 依然生效', async () => {
    const wrapper = await mountOpen()

    // 模拟点击列表后焦点离开输入框：按键只落在 document 上
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown' }))
    await flushPromises()
    expect(wrapper.find('.cmdk__item--active').exists()).toBe(true)

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(wrapper.emitted('close')).toBeTruthy()
    wrapper.unmount()
  })
})
