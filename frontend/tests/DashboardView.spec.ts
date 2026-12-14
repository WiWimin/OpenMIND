import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as meetingsApi from '@/api/meetings'
import * as tasksApi from '@/api/tasks'
import type { ListData } from '@/types/api'
import type { Meeting } from '@/types/meeting'
import type { PersonalTask } from '@/types/task'
import { useAuthStore } from '@/stores/auth'
import DashboardView from '@/views/DashboardView.vue'

const { pushMock, replaceMock, routeState } = vi.hoisted(() => ({
  pushMock: vi.fn(),
  replaceMock: vi.fn(),
  routeState: { query: {} as Record<string, string | undefined> },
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

vi.mock('@/api/tasks', () => ({
  listTasks: vi.fn(),
  updateTask: vi.fn(),
  cancelTask: vi.fn(),
}))

const meeting: Meeting = {
  meeting_id: 'mtg_1',
  title: '项目周会',
  topic: '进度与风险',
  // 固定「两天后」，保证它落在首页「即将开始」里
  meeting_time: new Date(Date.now() + 2 * 86_400_000).toISOString(),
  status: 'scheduled',
  created_at: '2026-10-01T09:00:00+08:00',
  updated_at: '2026-10-01T09:00:00+08:00',
  archived_at: null,
}

const archivedMeeting: Meeting = {
  ...meeting,
  meeting_id: 'mtg_2',
  title: '已归档的项目评审',
  status: 'archived',
  updated_at: '2026-09-28T09:00:00+08:00',
}

const task: PersonalTask = {
  task_id: 'tsk_1',
  user_id: 'u1',
  meeting_id: 'mtg_1',
  action_id: 'act_1',
  title: '整理周会议程',
  status: 'todo',
  priority: 'medium',
  due_date: null,
  created_at: '2026-10-01T09:00:00+08:00',
  updated_at: '2026-10-01T09:00:00+08:00',
}

function listOf<T>(items: T[], total = items.length): ListData<T> {
  return { items, pagination: { page: 1, page_size: 20, total, total_pages: 1 } }
}

// 首页同时拉取：统计数（page_size=1）与列表（页内 page_size=5）
function mockMeetings(items: Meeting[], total = items.length) {
  vi.mocked(meetingsApi.listMeetings).mockImplementation(async (params = {}) => {
    if (params.page_size === 1) {
      const scheduled = items.filter((item) => item.status === 'scheduled')
      return listOf(scheduled, scheduled.length)
    }
    return listOf(items, total)
  })
}

// 首页待办同时查「待处理」与「进行中」，这里按状态如实过滤
function mockTasks(items: PersonalTask[]) {
  vi.mocked(tasksApi.listTasks).mockImplementation(async (params = {}) => {
    const matching = params.status ? items.filter((item) => item.status === params.status) : items
    return listOf(matching, matching.length)
  })
}

function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().user = {
    user_id: 'u1',
    name: 'Alice',
    created_at: '2026-10-01T00:00:00+08:00',
  }
  return mount(DashboardView, {
    global: {
      plugins: [pinia],
      stubs: { RouterLink: true },
      renderStubDefaultSlot: true,
    },
  })
}

describe('DashboardView', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    routeState.query = {}
  })

  it('renders the hero, upcoming list, meeting list and todo list', async () => {
    mockMeetings([meeting, archivedMeeting], 5)
    mockTasks([task])

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('.home__hero').exists()).toBe(true)
    expect(wrapper.find('.home__hero-ip').exists()).toBe(true)
    expect(wrapper.find('.home__summary').text()).toMatch(
      /已安排\s+1\s+场会议\s*·\s*1\s+项待办任务/,
    )
    expect(wrapper.find('.home__slogan').text()).toContain('专注高效')
    expect(wrapper.find('.home__slogan').text()).toContain('从每一场会议开始')

    const sections = wrapper.findAll('.home__section')
    expect(sections).toHaveLength(3)
    expect(wrapper.text()).toContain('下一场会议')
    // 「即将开始」只放未来的会议
    expect(wrapper.findAll('.home__resume-item')).toHaveLength(1)
    expect(wrapper.text()).toContain('项目周会')
    // 「我的会议」是全部会议的最近更新视图，不再与上面切分同一份数据
    expect(wrapper.findAll('.home__meeting')).toHaveLength(2)
    expect(wrapper.text()).toContain('整理周会议程')
    expect(wrapper.findAll('.home__task')).toHaveLength(1)
  })

  it('opens the create dialog from the empty state button', async () => {
    mockMeetings([])
    mockTasks([task])

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('.meeting-form').exists()).toBe(false)

    // 空会议状态下的「新建会议」按钮触发创建弹窗
    const emptyButton = wrapper.findAll('button').find((node) => node.text() === '新建会议')
    await emptyButton?.trigger('click')
    await flushPromises()

    expect(wrapper.find('.meeting-form').exists()).toBe(true)
    expect(pushMock).not.toHaveBeenCalled()
    expect(meetingsApi.createMeeting).not.toHaveBeenCalled()
  })

  it('opens the preprocess workbench from the resume row', async () => {
    mockMeetings([meeting, archivedMeeting])
    mockTasks([task])

    const wrapper = mountView()
    await flushPromises()

    await wrapper.get('.home__resume-item').trigger('click')

    // 会议点击直达工作台（资料预处理），不再经过文件列表页
    expect(pushMock).toHaveBeenCalledWith({
      name: 'new-meeting-preprocess',
      query: { meetingId: 'mtg_1' },
    })
  })

  it('shows the empty state when there are no meetings', async () => {
    mockMeetings([])
    mockTasks([])

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('还没有会议')
  })

  it('completes a task from the checklist', async () => {
    vi.useFakeTimers()
    try {
      mockMeetings([meeting])
      mockTasks([task])
      vi.mocked(tasksApi.updateTask).mockResolvedValue({ ...task, status: 'completed' })

      const wrapper = mountView()
      await vi.advanceTimersByTimeAsync(0)

      await wrapper.get('.home__task-check').setValue(true)
      await vi.advanceTimersByTimeAsync(0)

      expect(tasksApi.updateTask).toHaveBeenCalledWith('tsk_1', { status: 'completed' })
      // 完成后先呈现勾选态（绿色√），延迟后才淡出移除
      expect(wrapper.findAll('.home__task')).toHaveLength(1)
      expect((wrapper.get('.home__task-check').element as HTMLInputElement).checked).toBe(true)
      expect(wrapper.find('.home__task-title--done').exists()).toBe(true)

      await vi.advanceTimersByTimeAsync(1300)
      await vi.advanceTimersByTimeAsync(0)

      expect(wrapper.findAll('.home__task')).toHaveLength(0)
    } finally {
      vi.useRealTimers()
    }
  })

  it('surfaces a meeting list error and retries', async () => {
    let listCalls = 0
    vi.mocked(meetingsApi.listMeetings).mockImplementation(async (params = {}) => {
      if (params.page_size === 1) {
        return { items: [], pagination: { page: 1, page_size: 1, total: 0, total_pages: 0 } }
      }
      listCalls += 1
      if (listCalls === 1) {
        throw { error_code: 'INTERNAL_ERROR', message: '服务异常' }
      }
      return listOf([], 0)
    })
    mockTasks([])

    const wrapper = mountView()
    await flushPromises()

    const retryButton = wrapper.get('.error-message button')
    await retryButton.trigger('click')
    await flushPromises()

    expect(wrapper.find('.error-message').exists()).toBe(false)
    expect(wrapper.text()).toContain('还没有会议')
  })

  it('surfaces a stats error and retries', async () => {
    mockMeetings([])
    vi.mocked(tasksApi.listTasks)
      .mockRejectedValueOnce({ error_code: 'INTERNAL_ERROR', message: '服务异常' })
      .mockResolvedValue(listOf([], 0))

    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.text()).toContain('服务异常')

    const retryButtons = wrapper.findAll('.error-message button')
    await retryButtons[0]?.trigger('click')
    await flushPromises()

    expect(wrapper.text()).not.toContain('服务异常')
  })
})
