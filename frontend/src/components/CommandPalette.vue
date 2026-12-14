<template>
  <div v-if="open" class="cmdk" @click.self="emit('close')">
    <div
      ref="panelEl"
      class="cmdk__panel"
      role="dialog"
      aria-modal="true"
      aria-label="快速搜索与跳转"
    >
      <div class="cmdk__search">
        <span class="cmdk__search-icon" aria-hidden="true">
          <NavIcon name="search" :size="16" />
        </span>
        <input
          ref="inputEl"
          v-model="query"
          class="cmdk__input"
          type="text"
          role="combobox"
          aria-expanded="true"
          aria-controls="cmdk-listbox"
          aria-label="搜索页面、动作、会议或任务"
          placeholder="搜索页面、动作、会议或任务…"
          @keydown="onInputKeydown"
        />
        <kbd class="cmdk__esc">Esc</kbd>
      </div>

      <ul id="cmdk-listbox" class="cmdk__list" role="listbox" aria-label="搜索结果">
        <li v-for="group in groups" :key="group.label" class="cmdk__group">
          <p class="cmdk__group-label">{{ group.label }}</p>
          <button
            v-for="command in group.commands"
            :key="command.id"
            type="button"
            class="cmdk__item"
            :class="{ 'cmdk__item--active': command.id === results[activeIndex]?.id }"
            role="option"
            :aria-selected="command.id === results[activeIndex]?.id"
            :data-command-id="command.id"
            @click="runCommand(command)"
            @mousemove="activeIndex = resultIndexById(command.id)"
          >
            <span class="cmdk__item-icon" aria-hidden="true">
              <NavIcon :name="command.icon" :size="15" />
            </span>
            <span class="cmdk__item-main">
              <span class="cmdk__item-label">{{ command.label }}</span>
              <span v-if="command.hint" class="cmdk__item-hint">{{ command.hint }}</span>
            </span>
            <span
              v-if="command.id === results[activeIndex]?.id"
              class="cmdk__item-enter"
              aria-hidden="true"
            >
              <kbd class="cmdk__kbd">↵</kbd>
            </span>
          </button>
        </li>

        <li v-if="groups.length === 0" class="cmdk__empty" aria-live="polite">
          没有匹配的页面、动作、会议或任务
        </li>
      </ul>

      <footer class="cmdk__foot" aria-hidden="true">
        <span><kbd class="cmdk__kbd">↑</kbd><kbd class="cmdk__kbd">↓</kbd> 选择</span>
        <span><kbd class="cmdk__kbd">↵</kbd> 打开</span>
        <span><kbd class="cmdk__kbd">Esc</kbd> 关闭</span>
      </footer>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { listMeetings } from '@/api/meetings'
import { listMaterials } from '@/api/materials'
import { listTasks } from '@/api/tasks'
import NavIcon from '@/components/NavIcon.vue'
import { ROUTE_NAMES } from '@/constants/routeNames'
import type { Material } from '@/types/material'
import type { Meeting } from '@/types/meeting'
import type { PersonalTask } from '@/types/task'
import { formatDateTime, formatRelativeDate } from '@/utils/datetime'

const props = defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  close: []
  /** 打开「新建会议」窗口（复用外壳中已挂载的弹窗） */
  'create-meeting': []
  /** 打开设置面板：model / memory / knowledge */
  'open-panel': [panel: 'model' | 'memory' | 'knowledge']
}>()

const router = useRouter()

const query = ref('')
const activeIndex = ref(0)
const meetings = ref<Meeting[]>([])
const meetingsLoading = ref(false)
const tasks = ref<PersonalTask[]>([])
const tasksLoading = ref(false)
/** 最近几场会议的资料：资料接口按会议取，这里只预热最近几场，控制请求量 */
const materials = ref<{ material: Material; meeting: Meeting }[]>([])
const materialsLoading = ref(false)

const inputEl = ref<HTMLInputElement | null>(null)
const panelEl = ref<HTMLElement | null>(null)

interface PaletteCommand {
  id: string
  label: string
  hint?: string
  icon: string
  group: string
  run: () => void
}

const pageCommands: PaletteCommand[] = [
  {
    id: 'go-dashboard',
    label: '主页 · 仪表盘',
    hint: '会议概览与待办',
    icon: 'home',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.dashboard }),
  },
  {
    id: 'go-meetings',
    label: '会议列表',
    hint: '全部会议与资料',
    icon: 'list',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.meetings }),
  },
  {
    id: 'go-templates',
    label: '会议模板中心',
    hint: '内置与自定义模板',
    icon: 'folder',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.templateManage }),
  },
  {
    id: 'go-tasks',
    label: '任务总览',
    hint: '待办与进行中',
    icon: 'tasks',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.tasks }),
  },
  {
    id: 'go-task-archive',
    label: '已归档任务',
    hint: '已完成任务',
    icon: 'archive',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.taskArchive }),
  },
  {
    id: 'go-preprocess',
    label: '资料预处理',
    hint: '上传资料、生成会前准备',
    icon: 'file',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.preprocess }),
  },
  {
    id: 'go-asr',
    label: '录音转写',
    hint: '上传音频、记录与标记',
    icon: 'mic',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.asr }),
  },
  {
    id: 'go-minutes',
    label: '纪要生成',
    hint: '生成纪要、提取行动项',
    icon: 'clipboard',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.minutesGenerate }),
  },
]

const actionCommands: PaletteCommand[] = [
  {
    id: 'create-meeting',
    label: '新建会议',
    hint: '弹出创建窗口',
    icon: 'plus',
    group: '动作',
    run: () => emit('create-meeting'),
  },
  {
    id: 'open-model',
    label: '模型配置',
    hint: '自备模型密钥与用途路由',
    icon: 'cpu',
    group: '动作',
    run: () => emit('open-panel', 'model'),
  },
  {
    id: 'open-memory',
    label: '记忆中心',
    hint: '角色、场景与表达偏好',
    icon: 'user',
    group: '动作',
    run: () => emit('open-panel', 'memory'),
  },
  {
    id: 'open-knowledge',
    label: '知识库',
    hint: '个人文档与语义检索',
    icon: 'book',
    group: '动作',
    run: () => emit('open-panel', 'knowledge'),
  },
]

const staticCommands = [...pageCommands, ...actionCommands]

const meetingCommands = computed<PaletteCommand[]>(() =>
  meetings.value.slice(0, 6).map((meeting) => ({
    id: `meeting-${meeting.meeting_id}`,
    label: meeting.title,
    hint: meeting.meeting_time ? formatDateTime(meeting.meeting_time) : '时间未设置',
    icon: 'video',
    group: '会议',
    run: () =>
      void router.push({
        name: ROUTE_NAMES.preprocess,
        query: { meetingId: meeting.meeting_id },
      }),
  })),
)

/** 未完成的任务才值得在面板里出现：完成/取消的都进归档页了 */
const taskCommands = computed<PaletteCommand[]>(() =>
  tasks.value.slice(0, 6).map((task) => ({
    id: `task-${task.task_id}`,
    label: task.title,
    hint: task.due_date ? `截止 ${formatRelativeDate(task.due_date)}` : '未设截止时间',
    icon: 'tasks',
    group: '任务',
    run: () =>
      void router.push({
        name: ROUTE_NAMES.tasks,
        query: { focus: task.task_id },
      }),
  })),
)

/** 会议资料：搜文件名，回车跳到所属会议的文件列表 */
const materialCommands = computed<PaletteCommand[]>(() =>
  materials.value.slice(0, 8).map(({ material, meeting }) => ({
    id: `material-${material.material_id}`,
    label: material.file_name,
    hint: meeting.title,
    icon: 'file',
    group: '资料',
    run: () =>
      void router.push({
        name: ROUTE_NAMES.meetings,
        query: { meeting: meeting.meeting_id },
      }),
  })),
)

function matchesQuery(command: PaletteCommand): boolean {
  const keyword = query.value.trim().toLowerCase()
  if (!keyword) {
    return true
  }
  return (
    command.label.toLowerCase().includes(keyword) ||
    (command.hint ?? '').toLowerCase().includes(keyword)
  )
}

const results = computed<PaletteCommand[]>(() => {
  const isMeetingQuery = query.value.trim().length > 0
  const matchedStatic = staticCommands.filter(matchesQuery)
  const matchedMeetings = meetingCommands.value.filter(matchesQuery)
  const matchedTasks = taskCommands.value.filter(matchesQuery)
  // 无关键词时会议组只展示最近会议；有关键词时与页面/动作一起参与匹配
  const meetingPart = isMeetingQuery || meetings.value.length > 0 ? matchedMeetings : []
  // 任务条目多，只在输入关键词时才出现，避免一打开就一大片
  const taskPart = isMeetingQuery ? matchedTasks : []
  const matchedMaterials = materialCommands.value.filter(matchesQuery)
  const materialPart = isMeetingQuery ? matchedMaterials : []
  return [...matchedStatic, ...meetingPart, ...taskPart, ...materialPart]
})

const groups = computed(() => {
  const byGroup = new Map<string, PaletteCommand[]>()
  for (const command of results.value) {
    const bucket = byGroup.get(command.group) ?? []
    bucket.push(command)
    byGroup.set(command.group, bucket)
  }
  return [...byGroup.entries()].map(([label, commands]) => ({ label, commands }))
})

function resultIndexById(id: string): number {
  return results.value.findIndex((command) => command.id === id)
}

function runCommand(command: PaletteCommand): void {
  emit('close')
  command.run()
}

function moveActive(delta: number): void {
  const total = results.value.length
  if (total === 0) {
    return
  }
  activeIndex.value = (activeIndex.value + delta + total) % total
  void nextTick(() => {
    const currentId = results.value[activeIndex.value]?.id
    const element = currentId
      ? panelEl.value?.querySelector<HTMLElement>(`[data-command-id="${currentId}"]`)
      : null
    element?.scrollIntoView({ block: 'nearest' })
  })
}

function onInputKeydown(event: KeyboardEvent): void {
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    moveActive(1)
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    moveActive(-1)
  } else if (event.key === 'Enter') {
    event.preventDefault()
    const command = results.value[activeIndex.value]
    if (command) {
      runCommand(command)
    }
  } else if (event.key === 'Escape') {
    event.preventDefault()
    emit('close')
  }
}

async function loadMeetings(): Promise<void> {
  if (meetingsLoading.value) {
    return
  }
  meetingsLoading.value = true
  try {
    const result = await listMeetings({ page: 1, page_size: 20 })
    meetings.value = result.items
  } catch {
    // 面板中会议组拉取失败时静默降级为仅页面/动作命令
    meetings.value = []
  } finally {
    meetingsLoading.value = false
  }
}

async function loadTasks(): Promise<void> {
  if (tasksLoading.value) {
    return
  }
  tasksLoading.value = true
  try {
    const result = await listTasks({ page: 1, page_size: 30 })
    tasks.value = result.items.filter(
      (task) => task.status !== 'completed' && task.status !== 'cancelled',
    )
  } catch {
    // 任务组失败同样静默降级，不影响页面跳转与会议搜索
    tasks.value = []
  } finally {
    tasksLoading.value = false
  }
}

/** 资料按会议取：只预热最近 6 场会议，单场失败不影响其他会议 */
async function loadMaterials(): Promise<void> {
  if (materialsLoading.value) {
    return
  }
  materialsLoading.value = true
  try {
    const targets = meetings.value.slice(0, 6)
    const settled = await Promise.allSettled(
      targets.map((meeting) => listMaterials(meeting.meeting_id, { page: 1, page_size: 20 })),
    )
    const collected: { material: Material; meeting: Meeting }[] = []
    settled.forEach((result, index) => {
      if (result.status === 'fulfilled') {
        const meeting = targets[index]
        for (const material of result.value.items) {
          collected.push({ material, meeting })
        }
      }
    })
    materials.value = collected
  } catch {
    materials.value = []
  } finally {
    materialsLoading.value = false
  }
}

watch(
  () => props.open,
  (open) => {
    if (open) {
      query.value = ''
      activeIndex.value = 0
      void loadTasks()
      // 资料依赖会议列表，等会议加载完再预热，避免拿到空列表
      void loadMeetings().then(() => loadMaterials())
      void nextTick(() => inputEl.value?.focus())
    }
  },
)
</script>

<style scoped>
.cmdk {
  position: fixed;
  inset: 0;
  z-index: 110;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 12vh var(--space-4) var(--space-4);
  background: rgba(15, 23, 42, 0.42);
  -webkit-backdrop-filter: blur(6px);
  backdrop-filter: blur(6px);
}

.cmdk__panel {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 36rem;
  max-height: min(60vh, 32rem);
  overflow: hidden;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  animation: cmdk-rise var(--transition);
}

@keyframes cmdk-rise {
  from {
    opacity: 0;
    transform: translateY(8px) scale(0.99);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.cmdk__search {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: 0.8rem var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.cmdk__search-icon {
  display: inline-flex;
  color: var(--color-muted-foreground);
}

.cmdk__input {
  flex: 1;
  min-width: 0;
  color: var(--color-foreground);
  font: inherit;
  font-size: 0.9375rem;
  background: transparent;
  border: 0;
}

.cmdk__input:focus {
  outline: none;
}

.cmdk__esc,
.cmdk__kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 5px;
  color: var(--color-subtle-foreground);
  font-family: var(--font-mono);
  font-size: var(--text-xs);
  line-height: 1.4rem;
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  border-radius: 4px;
}

.cmdk__list {
  flex: 1;
  margin: 0;
  padding: var(--space-2);
  overflow-y: auto;
  list-style: none;
}

.cmdk__group + .cmdk__group {
  margin-top: var(--space-2);
}

.cmdk__group-label {
  margin: 0;
  padding: 0.35rem var(--space-2);
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 650;
  letter-spacing: 0.04em;
}

.cmdk__item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  padding: 0.5rem var(--space-2);
  color: var(--color-foreground);
  font: inherit;
  font-size: 0.875rem;
  text-align: left;
  background: transparent;
  border: 0;
  border-radius: var(--radius-md);
  cursor: pointer;
}

.cmdk__item--active {
  background: var(--color-primary-soft);
}

.cmdk__item-icon {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  width: 1.75rem;
  height: 1.75rem;
  color: var(--color-primary);
  background: rgba(21, 94, 239, 0.08);
  border-radius: var(--radius-sm);
}

.cmdk__item-main {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.cmdk__item-label {
  overflow: hidden;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cmdk__item-hint {
  overflow: hidden;
  color: var(--color-muted-foreground);
  font-size: 0.75rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cmdk__item-enter {
  flex: 0 0 auto;
}

.cmdk__empty {
  padding: var(--space-6) var(--space-4);
  color: var(--color-muted-foreground);
  font-size: 0.875rem;
  text-align: center;
}

.cmdk__foot {
  display: flex;
  gap: var(--space-4);
  padding: 0.55rem var(--space-4);
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  border-top: 1px solid var(--color-border);
}

.cmdk__foot span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

@media (max-width: 640px) {
  .cmdk {
    padding-top: 8vh;
  }

  .cmdk__foot {
    display: none;
  }
}
</style>
