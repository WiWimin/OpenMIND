import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'

import LocalSyncBar from '@/components/meetings/LocalSyncBar.vue'

const state = vi.hoisted(() => ({
  status: null as unknown as ReturnType<typeof ref<string>>,
  directoryName: null as unknown as ReturnType<typeof ref<string>>,
  lastSyncAt: null as unknown as ReturnType<typeof ref<string | null>>,
  lastError: null as unknown as ReturnType<typeof ref<string | null>>,
  pendingActions: null as unknown as ReturnType<typeof ref<unknown[]>>,
  conflicts: null as unknown as ReturnType<typeof ref<unknown[]>>,
  syncing: null as unknown as ReturnType<typeof ref<boolean>>,
  init: vi.fn(),
  syncNow: vi.fn(),
  startWatch: vi.fn(),
  stopWatch: vi.fn(),
  pushPending: vi.fn(),
  dismissPending: vi.fn(),
  pushConflict: vi.fn(),
  pullConflict: vi.fn(),
  dismissConflict: vi.fn(),
}))

const supported = vi.hoisted(() => ({ value: true }))

vi.mock('@/composables/useLocalWorkspace', () => ({
  useLocalWorkspace: () => ({
    status: state.status,
    directoryName: state.directoryName,
    lastSyncAt: state.lastSyncAt,
    lastError: state.lastError,
    pendingActions: state.pendingActions,
    conflicts: state.conflicts,
    syncing: state.syncing,
    init: state.init,
    syncNow: state.syncNow,
    startWatch: state.startWatch,
    stopWatch: state.stopWatch,
    pushPending: state.pushPending,
    dismissPending: state.dismissPending,
    pushConflict: state.pushConflict,
    pullConflict: state.pullConflict,
    dismissConflict: state.dismissConflict,
  }),
}))

vi.mock('@/utils/localFileSystem', () => ({
  isLocalWorkspaceSupported: () => supported.value,
}))

vi.mock('@/components/settings/WorkspaceSetupDialog.vue', () => ({
  default: { props: { open: Boolean }, template: '<div class="setup-stub" />' },
}))

function mountBar(props: Record<string, unknown> = {}) {
  return mount(LocalSyncBar, {
    props: { meetingId: 'mtg_1', meetingTitle: '项目周会', ...props },
  })
}

describe('LocalSyncBar', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    supported.value = true
    state.status = ref('unconfigured')
    state.directoryName = ref('')
    state.lastSyncAt = ref<string | null>(null)
    state.lastError = ref<string | null>(null)
    state.pendingActions = ref<unknown[]>([])
    state.conflicts = ref<unknown[]>([])
    state.syncing = ref(false)
    state.syncNow.mockResolvedValue({
      meetingId: 'mtg_1',
      startedAt: '',
      finishedAt: '',
      pulled: 0,
      pushed: 0,
      deleted: 0,
      skipped: 0,
      conflicts: 0,
      failed: 0,
    })
  })

  it('未绑定时提示绑定，且不启动监听', async () => {
    const wrapper = mountBar()
    await flushPromises()
    expect(wrapper.text()).toContain('尚未绑定本地文件夹')
    expect(wrapper.get('button').text()).toContain('绑定本地文件夹')
    expect(state.startWatch).not.toHaveBeenCalled()
  })

  it('已绑定时启动监听并立即对账一次', async () => {
    state.status = ref('connected')
    state.directoryName = ref('会议资料')
    await mountBar().vm.$nextTick()
    await flushPromises()
    expect(state.startWatch).toHaveBeenCalledWith('mtg_1', '项目周会')
    expect(state.syncNow).toHaveBeenCalledWith('mtg_1', '项目周会')
    expect(state.stopWatch).not.toHaveBeenCalled()
  })

  it('显示上次同步时间、待确认与冲突计数', async () => {
    state.status = ref('connected')
    state.directoryName = ref('会议资料')
    state.lastSyncAt = ref(new Date('2026-12-23T09:05:00+08:00').toISOString())
    state.pendingActions = ref([{ relPath: 'a.pdf' }, { relPath: 'b.docx' }])
    state.conflicts = ref([{ conflictId: 'cf_1' }])
    const wrapper = mountBar()
    await flushPromises()
    const text = wrapper.text()
    expect(text).toContain('本地文件夹：会议资料')
    expect(text).toMatch(/上次同步 \d{2}:\d{2}/)
    expect(text).toContain('待确认 2')
    expect(text).toContain('冲突 1')
  })

  it('权限过期时给出恢复入口', async () => {
    state.status = ref('needs-permission')
    const wrapper = mountBar()
    await flushPromises()
    expect(wrapper.text()).toContain('权限已过期')
    expect(wrapper.get('button').text()).toContain('恢复权限')
  })

  it('浏览器不支持时降级提示且按钮禁用', async () => {
    supported.value = false
    const wrapper = mountBar()
    await flushPromises()
    expect(wrapper.text()).toContain('本地文件夹不可用')
    expect(wrapper.get('button').attributes('disabled')).toBeDefined()
  })

  it('同步失败时展示具体原因而不是笼统提示', async () => {
    state.status = ref('connected')
    state.syncNow.mockResolvedValue(null)
    state.lastError = ref('文件夹权限已失效，请点「恢复权限」重新授权')
    const wrapper = mountBar()
    await flushPromises()
    expect(wrapper.text()).toContain('文件夹权限已失效')

    const syncButton = wrapper.findAll('button').find((button) => button.text() === '同步')
    await syncButton!.trigger('click')
    await flushPromises()
    expect(state.syncNow).toHaveBeenCalled()
  })

  it('卸载时停止监听', async () => {
    state.status = ref('connected')
    const wrapper = mountBar()
    await flushPromises()
    wrapper.unmount()
    expect(state.stopWatch).toHaveBeenCalled()
  })

  it('展开待确认队列后可按条目导入到会议', async () => {
    state.status = ref('connected')
    state.pendingActions = ref([
      {
        kind: 'push-create',
        relPath: '资料/周报.pdf',
        category: 'material',
        remoteId: null,
        reason: '本地新增文件，可导入为会议资料',
      },
    ])
    state.pushPending.mockResolvedValue(true)
    const wrapper = mountBar()
    await flushPromises()
    await wrapper.get('.sync-queue__toggle').trigger('click')

    expect(wrapper.text()).toContain('本地新增')
    expect(wrapper.text()).toContain('资料/周报.pdf')

    const importButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('导入到会议'))
    expect(importButton).toBeTruthy()
    await importButton!.trigger('click')
    await flushPromises()
    expect(state.pushPending).toHaveBeenCalledWith(
      'mtg_1',
      expect.objectContaining({ relPath: '资料/周报.pdf' }),
      '项目周会',
    )
  })

  it('冲突可用服务端覆盖，二进制文件不允许本地覆盖', async () => {
    state.status = ref('connected')
    state.conflicts = ref([
      {
        conflictId: 'cf_pdf',
        meetingId: 'mtg_1',
        relPath: '资料/纲要.pdf',
        kind: 'same-name',
        detail: '同名文件内容不一致',
        detectedAt: '',
        resolved: false,
        remoteId: 'mat_1',
        category: 'material',
      },
    ])
    state.pullConflict.mockResolvedValue(true)
    const wrapper = mountBar()
    await flushPromises()
    await wrapper.get('.sync-queue__toggle').trigger('click')

    const pullButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('用服务端覆盖'))
    expect(pullButton).toBeTruthy()
    await pullButton!.trigger('click')
    await flushPromises()
    expect(state.pullConflict).toHaveBeenCalledWith(
      expect.objectContaining({ conflictId: 'cf_pdf' }),
    )

    const pushButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('用本地覆盖'))
    expect(pushButton!.attributes('disabled')).toBeDefined()
  })

  it('保留两端会移除冲突标记', async () => {
    state.status = ref('connected')
    state.conflicts = ref([
      {
        conflictId: 'cf_md',
        meetingId: 'mtg_1',
        relPath: '纪要/项目周会.md',
        kind: 'both-modified',
        detail: '两端都改过',
        detectedAt: '',
        resolved: false,
        remoteId: 'min_1',
        category: 'minutes',
      },
    ])
    state.dismissConflict.mockResolvedValue(undefined)
    const wrapper = mountBar()
    await flushPromises()
    await wrapper.get('.sync-queue__toggle').trigger('click')

    const keepButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('保留两端'))
    await keepButton!.trigger('click')
    await flushPromises()
    expect(state.dismissConflict).toHaveBeenCalledWith('cf_md')
  })
})
