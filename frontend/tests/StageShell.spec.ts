import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as meetingsApi from '@/api/meetings'
import StageShell from '@/components/StageShell.vue'
import type { Meeting } from '@/types/meeting'

const { pushMock, replaceMock, routeState } = vi.hoisted(() => ({
  pushMock: vi.fn(),
  replaceMock: vi.fn(),
  routeState: {
    name: 'new-meeting-preprocess',
    fullPath: '/new-meeting/preprocess',
    query: {} as Record<string, string>,
    params: {},
    meta: {},
  },
}))

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  useRoute: () => routeState,
}))

vi.mock('@/api/meetings', () => ({
  listMeetings: vi.fn(),
  createMeeting: vi.fn(),
  getMeeting: vi.fn(),
  updateMeeting: vi.fn(),
  deleteMeeting: vi.fn(),
  archiveMeeting: vi.fn(),
}))

const meeting: Meeting = {
  meeting_id: 'mtg_1',
  title: '项目启动会',
  topic: '里程碑与分工',
  meeting_time: '2026-10-18T10:00:00+08:00',
  status: 'scheduled',
  created_at: '2026-10-01T09:00:00+08:00',
  updated_at: '2026-10-10T09:00:00+08:00',
  archived_at: null,
}

function mountShell(stage: 'preprocess' | 'asr' | 'minutes' = 'preprocess') {
  return mount(StageShell, {
    props: { stage, title: '资料预处理' },
    slots: {
      default: '<p data-test="stage-slot">stage content</p>',
    },
    global: {
      stubs: {
        RouterLink: { template: '<a><slot /></a>' },
      },
    },
  })
}

describe('StageShell', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    routeState.query = {}
  })

  it('auto-selects the first scheduled meeting and renders the stage slot', async () => {
    vi.mocked(meetingsApi.listMeetings).mockResolvedValue({
      items: [meeting],
      pagination: { page: 1, page_size: 50, total: 1, total_pages: 1 },
    })
    vi.mocked(meetingsApi.getMeeting).mockResolvedValue(meeting)

    const wrapper = mountShell()
    await flushPromises()

    expect(meetingsApi.getMeeting).toHaveBeenCalledWith('mtg_1')
    expect(replaceMock).toHaveBeenCalledWith({ query: { meetingId: 'mtg_1' } })
    expect(wrapper.find('[data-test="stage-slot"]').exists()).toBe(true)
    // 顶部横条已移除：页面只保留内容区与可选的操作行
    expect(wrapper.find('.stage-shell__card').exists()).toBe(false)
    // 当前会议由下拉选择器呈现，自动选中第一场会议
    const select = wrapper.find('select')
    expect(select.exists()).toBe(true)
    expect((select.element as HTMLSelectElement).value).toBe('mtg_1')
  })

  it('shows the current meeting so the user knows which meeting they are working on', async () => {
    vi.mocked(meetingsApi.listMeetings).mockResolvedValue({
      items: [meeting],
      pagination: { page: 1, page_size: 50, total: 1, total_pages: 1 },
    })
    vi.mocked(meetingsApi.getMeeting).mockResolvedValue(meeting)

    const wrapper = mountShell()
    await flushPromises()

    const context = wrapper.get('.stage-shell__context')
    expect(context.text()).toContain('当前会议')
    expect(context.text()).toContain('项目启动会')
    expect(wrapper.find('.stage-shell__select').exists()).toBe(true)
  })

  it('marks an archived meeting as read-only', async () => {
    const archived: Meeting = {
      ...meeting,
      status: 'archived',
      archived_at: '2026-10-20T10:00:00+08:00',
    }
    vi.mocked(meetingsApi.listMeetings).mockResolvedValue({
      items: [archived],
      pagination: { page: 1, page_size: 50, total: 1, total_pages: 1 },
    })
    vi.mocked(meetingsApi.getMeeting).mockResolvedValue(archived)

    const wrapper = mountShell()
    await flushPromises()

    expect(wrapper.text()).toContain('只读')
  })

  it('offers the next step of the flow, keeping the same meeting', async () => {
    vi.mocked(meetingsApi.listMeetings).mockResolvedValue({
      items: [meeting],
      pagination: { page: 1, page_size: 50, total: 1, total_pages: 1 },
    })
    vi.mocked(meetingsApi.getMeeting).mockResolvedValue(meeting)

    const wrapper = mountShell()
    await flushPromises()

    const steps = wrapper.get('.stage-shell__steps')
    // 进度条展示全部三步，当前步高亮
    expect(steps.text()).toContain('资料预处理')
    expect(steps.text()).toContain('录音转写')
    expect(steps.text()).toContain('会后处理')
    expect(steps.find('.stage-step--active').text()).toContain('资料预处理')
  })

  it('shows the empty state when the user has no meetings', async () => {
    vi.mocked(meetingsApi.listMeetings).mockResolvedValue({
      items: [],
      pagination: { page: 1, page_size: 50, total: 0, total_pages: 1 },
    })

    const wrapper = mountShell()
    await flushPromises()

    expect(wrapper.text()).toContain('先选择一场会议')
    expect(wrapper.find('[data-test="stage-slot"]').exists()).toBe(false)
  })

  it('goes back to the meeting list from the first step', async () => {
    vi.mocked(meetingsApi.listMeetings).mockResolvedValue({
      items: [meeting],
      pagination: { page: 1, page_size: 50, total: 1, total_pages: 1 },
    })
    vi.mocked(meetingsApi.getMeeting).mockResolvedValue(meeting)

    const wrapper = mountShell('preprocess')
    await flushPromises()

    const back = wrapper.get('.stage-shell__back')
    // 第一步之前没有环节，回退语义是「会议管理」列表，且不带 meetingId
    expect(back.text()).toBe('返回')
    expect(back.attributes('aria-label')).toBe('返回：会议管理')

    await back.trigger('click')
    expect(pushMock).toHaveBeenCalledWith({ name: 'meetings' })
  })

  it('goes back to the previous step, keeping the same meeting', async () => {
    vi.mocked(meetingsApi.listMeetings).mockResolvedValue({
      items: [meeting],
      pagination: { page: 1, page_size: 50, total: 1, total_pages: 1 },
    })
    vi.mocked(meetingsApi.getMeeting).mockResolvedValue(meeting)

    const wrapper = mountShell('asr')
    await flushPromises()

    const back = wrapper.get('.stage-shell__back')
    // 按钮只显示「返回」两字，目标环节只进 aria-label
    expect(back.text()).toBe('返回')
    expect(back.attributes('aria-label')).toBe('返回：资料预处理')

    await back.trigger('click')
    expect(pushMock).toHaveBeenCalledWith({
      name: 'new-meeting-preprocess',
      query: { meetingId: 'mtg_1' },
    })
  })
})
