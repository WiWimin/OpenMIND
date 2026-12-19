import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import * as meetingsApi from '@/api/meetings'
import * as materialsApi from '@/api/materials'
import * as tasksApi from '@/api/tasks'
import CommandPalette from '@/components/CommandPalette.vue'
import type { ListData } from '@/types/api'
import type { Material } from '@/types/material'
import type { Meeting } from '@/types/meeting'
import type { PersonalTask } from '@/types/task'

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }))

vi.mock('vue-router', () => ({ useRouter: () => ({ push: pushMock }) }))
vi.mock('@/api/meetings', () => ({ listMeetings: vi.fn() }))
vi.mock('@/api/materials', () => ({ listMaterials: vi.fn() }))
vi.mock('@/api/tasks', () => ({ listTasks: vi.fn() }))

const meeting: Meeting = {
  meeting_id: 'mtg_1',
  title: '项目周会',
  topic: null,
  meeting_time: '2026-12-16T10:00:00+08:00',
  status: 'scheduled',
  has_minutes: false,
  created_at: '2026-12-01T10:00:00+08:00',
  updated_at: '2026-12-01T10:00:00+08:00',
  archived_at: null,
}

const material: Material = {
  material_id: 'mat_1',
  meeting_id: 'mtg_1',
  file_name: '需求评审记录.pdf',
  type: 'pdf',
  source: null,
  processing_status: 'processed',
  parse_error: null,
  created_at: '2026-12-01T10:00:00+08:00',
}

const task: PersonalTask = {
  task_id: 'tsk_1',
  user_id: 'usr_1',
  meeting_id: null,
  action_id: null,
  title: '整理纪要',
  status: 'todo',
  priority: 'medium',
  due_date: '2026-12-20',
  meeting_title: null,
  created_at: '2026-12-01T10:00:00+08:00',
  updated_at: '2026-12-01T10:00:00+08:00',
}

function listOf<T>(items: T[]): ListData<T> {
  return { items, pagination: { page: 1, page_size: 20, total: items.length, total_pages: 1 } }
}

async function mountOpen() {
  vi.mocked(meetingsApi.listMeetings).mockResolvedValue(listOf([meeting]))
  vi.mocked(materialsApi.listMaterials).mockResolvedValue(listOf([material]))
  vi.mocked(tasksApi.listTasks).mockResolvedValue(listOf([task]))

  const wrapper = mount(CommandPalette, { props: { open: false } })
  // 面板由快捷键打开：watch 在 open 变化时才拉数据
  await wrapper.setProps({ open: true })
  await flushPromises()
  return wrapper
}

describe('CommandPalette', () => {
  it('searches tasks and jumps to the task page with focus', async () => {
    const wrapper = await mountOpen()

    await wrapper.get('.cmdk__input').setValue('整理')
    await flushPromises()

    const taskItem = wrapper.findAll('.cmdk__item').find((node) => node.text().includes('整理纪要'))
    expect(taskItem).toBeTruthy()

    await taskItem?.trigger('click')
    expect(pushMock).toHaveBeenCalledWith({ name: 'tasks', query: { focus: 'tsk_1' } })
  })

  it('searches meeting materials and opens the owning meeting', async () => {
    const wrapper = await mountOpen()

    await wrapper.get('.cmdk__input').setValue('需求评审')
    await flushPromises()

    expect(wrapper.text()).toContain('资料')
    const materialItem = wrapper
      .findAll('.cmdk__item')
      .find((node) => node.text().includes('需求评审记录.pdf'))
    expect(materialItem).toBeTruthy()

    await materialItem?.trigger('click')
    expect(pushMock).toHaveBeenCalledWith({ name: 'meetings', query: { meeting: 'mtg_1' } })
  })

  it('hides task and material groups before typing a keyword', async () => {
    const wrapper = await mountOpen()

    const groups = wrapper.findAll('.cmdk__group-label').map((node) => node.text())
    expect(groups).not.toContain('任务')
    expect(groups).not.toContain('资料')
  })
})
