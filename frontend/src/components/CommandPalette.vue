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
          aria-autocomplete="list"
          aria-label="搜索会议、记录、纪要、资料或任务，也可跳转页面"
          placeholder="搜索会议、记录、纪要、资料、任务…"
          @keydown="onInputKeydown"
        />
        <span v-if="searching" class="cmdk__status" role="status">搜索中…</span>
        <kbd v-else class="cmdk__esc">Esc</kbd>
      </div>

      <p v-if="searchSummary" class="cmdk__summary">{{ searchSummary }}</p>

      <ul id="cmdk-listbox" class="cmdk__list" role="listbox" aria-label="搜索结果">
        <li v-for="group in groups" :key="group.label" class="cmdk__group">
          <p class="cmdk__group-label">
            {{ group.label }}
            <span v-if="group.count !== undefined" class="cmdk__group-count">
              共 {{ group.count }} 条
            </span>
          </p>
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
            <span class="cmdk__item-icon" :class="`cmdk__item-icon--${command.tone}`" aria-hidden="true">
              <NavIcon :name="command.icon" :size="15" />
            </span>
            <span class="cmdk__item-main">
              <span class="cmdk__item-label">
                <template v-for="(part, index) in highlightParts(command.label)" :key="index">
                  <mark v-if="part.match" class="cmdk__mark">{{ part.text }}</mark>
                  <template v-else>{{ part.text }}</template>
                </template>
              </span>
              <span v-if="command.snippet" class="cmdk__item-snippet">
                <template v-for="(part, index) in highlightParts(command.snippet)" :key="index">
                  <mark v-if="part.match" class="cmdk__mark">{{ part.text }}</mark>
                  <template v-else>{{ part.text }}</template>
                </template>
              </span>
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

        <li v-if="searchError" class="cmdk__hint cmdk__hint--error" aria-live="polite">
          {{ searchError }}
          <button type="button" class="cmdk__retry" @click="runSearch(keyword)">重试</button>
        </li>

        <li v-else-if="!searching && groups.length === 0" class="cmdk__empty" aria-live="polite">
          {{ keyword ? `没有找到与「${query.trim()}」相关的会议、记录、纪要、资料或任务` : '没有匹配的页面或动作' }}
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
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { listMeetings } from '@/api/meetings'
import { searchAll } from '@/api/search'
import NavIcon from '@/components/NavIcon.vue'
import { ROUTE_NAMES } from '@/constants/routeNames'
import type { Meeting } from '@/types/meeting'
import type { SearchHit, SearchHitType, SearchResult } from '@/types/search'
import { formatDateTime } from '@/utils/datetime'
import { resolveErrorMessage } from '@/utils/errors'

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

/** 输入防抖：避免每敲一个字都打接口 */
const SEARCH_DEBOUNCE_MS = 250
/** 每种类型最多取多少条（后端 limit 参数上限 20） */
const HITS_PER_TYPE = 5
/** 空关键词时展示的最近会议数量 */
const RECENT_MEETING_COUNT = 6

const query = ref('')
const keyword = ref('')
const activeIndex = ref(0)
const recentMeetings = ref<Meeting[]>([])

const searchResult = ref<SearchResult | null>(null)
const searching = ref(false)
const searchError = ref('')

const inputEl = ref<HTMLInputElement | null>(null)
const panelEl = ref<HTMLElement | null>(null)

type ItemTone = 'primary' | 'accent' | 'neutral'

interface PaletteCommand {
  id: string
  label: string
  hint?: string
  /** 正文命中片段（仅搜索结果有） */
  snippet?: string
  icon: string
  tone: ItemTone
  group: string
  run: () => void
}

const pageCommands: PaletteCommand[] = [
  {
    id: 'go-dashboard',
    label: '主页 · 仪表盘',
    hint: '会议概览与待办',
    icon: 'home',
    tone: 'primary',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.dashboard }),
  },
  {
    id: 'go-meetings',
    label: '会议列表',
    hint: '全部会议与资料',
    icon: 'list',
    tone: 'primary',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.meetings }),
  },
  {
    id: 'go-templates',
    label: '会议模板中心',
    hint: '内置与自定义模板',
    icon: 'folder',
    tone: 'primary',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.templateManage }),
  },
  {
    id: 'go-tasks',
    label: '任务总览',
    hint: '待办与进行中',
    icon: 'tasks',
    tone: 'primary',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.tasks }),
  },
  {
    id: 'go-task-archive',
    label: '已归档任务',
    hint: '已完成任务',
    icon: 'archive',
    tone: 'primary',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.taskArchive }),
  },
  {
    id: 'go-preprocess',
    label: '资料预处理',
    hint: '上传资料、生成会前准备',
    icon: 'file',
    tone: 'primary',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.preprocess }),
  },
  {
    id: 'go-asr',
    label: '录音转写',
    hint: '上传音频、记录与标记',
    icon: 'mic',
    tone: 'primary',
    group: '跳转',
    run: () => void router.push({ name: ROUTE_NAMES.asr }),
  },
  {
    id: 'go-minutes',
    label: '纪要生成',
    hint: '生成纪要、提取行动项',
    icon: 'clipboard',
    tone: 'primary',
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
    tone: 'primary',
    group: '动作',
    run: () => emit('create-meeting'),
  },
  {
    id: 'open-model',
    label: '模型配置',
    hint: '自备模型密钥与用途路由',
    icon: 'cpu',
    tone: 'primary',
    group: '动作',
    run: () => emit('open-panel', 'model'),
  },
  {
    id: 'open-memory',
    label: '记忆中心',
    hint: '角色、场景与表达偏好',
    icon: 'user',
    tone: 'primary',
    group: '动作',
    run: () => emit('open-panel', 'memory'),
  },
  {
    id: 'open-knowledge',
    label: '知识库',
    hint: '个人文档与语义检索',
    icon: 'book',
    tone: 'primary',
    group: '动作',
    run: () => emit('open-panel', 'knowledge'),
  },
]

const staticCommands = [...pageCommands, ...actionCommands]

const HIT_META: Record<
  SearchHitType,
  { group: string; icon: string; tone: ItemTone; open: (hit: SearchHit) => void }
> = {
  meeting: {
    group: '会议',
    icon: 'video',
    tone: 'primary',
    open: (hit) =>
      void router.push({
        name: ROUTE_NAMES.preprocess,
        query: { meetingId: hit.hit_id },
      }),
  },
  record: {
    group: '会议记录',
    icon: 'mic',
    tone: 'accent',
    open: (hit) =>
      void router.push({
        name: ROUTE_NAMES.asr,
        query: { meetingId: hit.meeting_id ?? '' },
      }),
  },
  minutes: {
    group: '纪要',
    icon: 'clipboard',
    tone: 'accent',
    open: (hit) =>
      void router.push({
        name: ROUTE_NAMES.minutesGenerate,
        query: { meetingId: hit.meeting_id ?? '' },
      }),
  },
  material: {
    group: '资料',
    icon: 'file',
    tone: 'neutral',
    open: (hit) =>
      void router.push({
        name: ROUTE_NAMES.meetings,
        query: { meeting: hit.meeting_id ?? '' },
      }),
  },
  task: {
    group: '任务',
    icon: 'tasks',
    tone: 'neutral',
    open: (hit) =>
      void router.push({
        name: ROUTE_NAMES.tasks,
        query: { focus: hit.hit_id },
      }),
  },
}

/** 命中顺序与后端一致：会议 → 记录 → 纪要 → 资料 → 任务 */
const HIT_ORDER: SearchHitType[] = ['meeting', 'record', 'minutes', 'material', 'task']

function matchesQuery(command: PaletteCommand, needle: string): boolean {
  if (!needle) {
    return true
  }
  return (
    command.label.toLowerCase().includes(needle) ||
    (command.hint ?? '').toLowerCase().includes(needle)
  )
}

const recentMeetingCommands = computed<PaletteCommand[]>(() =>
  recentMeetings.value.slice(0, RECENT_MEETING_COUNT).map((meeting) => ({
    id: `meeting-${meeting.meeting_id}`,
    label: meeting.title,
    hint: meeting.meeting_time
      ? formatDateTime(meeting.meeting_time)
      : '时间未设置',
    icon: 'video',
    tone: 'primary' as ItemTone,
    group: '最近会议',
    run: () =>
      void router.push({
        name: ROUTE_NAMES.preprocess,
        query: { meetingId: meeting.meeting_id },
      }),
  })),
)

const hitCommands = computed<PaletteCommand[]>(() => {
  const result = searchResult.value
  if (!result) {
    return []
  }
  const ordered = [...result.items].sort(
    (left, right) => HIT_ORDER.indexOf(left.hit_type) - HIT_ORDER.indexOf(right.hit_type),
  )
  return ordered.map((hit) => {
    const meta = HIT_META[hit.hit_type]
    return {
      id: `hit-${hit.hit_type}-${hit.hit_id}`,
      label: hit.title,
      // 记录/纪要/资料的标题是会议名，用副标题交代类型，正文命中再给片段
      hint: hit.subtitle ?? undefined,
      snippet: hit.snippet ?? undefined,
      icon: meta.icon,
      tone: meta.tone,
      group: meta.group,
      run: () => meta.open(hit),
    }
  })
})

const results = computed<PaletteCommand[]>(() => {
  const needle = keyword.value.toLowerCase()
  const matchedStatic = staticCommands.filter((command) => matchesQuery(command, needle))
  if (!needle) {
    return [...matchedStatic, ...recentMeetingCommands.value]
  }
  return [...matchedStatic, ...hitCommands.value]
})

/** 分组标题上的真实命中数（后端 counts，不受 per-type limit 截断影响） */
const groupCounts = computed<Record<string, number>>(() => {
  const counts = searchResult.value?.counts
  if (!counts) {
    return {}
  }
  return HIT_ORDER.reduce<Record<string, number>>((acc, type) => {
    acc[HIT_META[type].group] = counts[type] ?? 0
    return acc
  }, {})
})

const groups = computed(() => {
  const byGroup = new Map<string, PaletteCommand[]>()
  for (const command of results.value) {
    const bucket = byGroup.get(command.group) ?? []
    bucket.push(command)
    byGroup.set(command.group, bucket)
  }
  return [...byGroup.entries()].map(([label, commands]) => ({
    label,
    commands,
    count: keyword.value ? groupCounts.value[label] : undefined,
  }))
})

/** 顶部一行汇总：命中总数 + 未显示的条数，避免让人以为只有这几条 */
const searchSummary = computed(() => {
  const result = searchResult.value
  if (!keyword.value || !result) {
    return ''
  }
  const total = Object.values(result.counts).reduce((sum, value) => sum + value, 0)
  if (total === 0) {
    return ''
  }
  const hidden = total - result.items.length
  return hidden > 0
    ? `共 ${total} 条命中，当前展示 ${result.items.length} 条最相关的，输入更具体的关键词可缩小范围`
    : `共 ${total} 条命中`
})

/** 关键词高亮：把文本切成命中/非命中片段 */
function highlightParts(text: string): { text: string; match: boolean }[] {
  const needle = keyword.value
  if (!needle) {
    return [{ text, match: false }]
  }
  const lowerText = text.toLowerCase()
  const lowerNeedle = needle.toLowerCase()
  const parts: { text: string; match: boolean }[] = []
  let cursor = 0
  let index = lowerText.indexOf(lowerNeedle)
  while (index >= 0) {
    if (index > cursor) {
      parts.push({ text: text.slice(cursor, index), match: false })
    }
    parts.push({ text: text.slice(index, index + needle.length), match: true })
    cursor = index + needle.length
    index = lowerText.indexOf(lowerNeedle, cursor)
  }
  if (cursor < text.length) {
    parts.push({ text: text.slice(cursor), match: false })
  }
  return parts.length > 0 ? parts : [{ text, match: false }]
}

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
    // jsdom 等环境没有 scrollIntoView，做能力检测避免抛错打断键盘导航
    if (element && typeof element.scrollIntoView === 'function') {
      element.scrollIntoView({ block: 'nearest' })
    }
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

/**
 * 面板打开期间，焦点也可能不在输入框（例如点过列表或点了面板空白处），
 * 此时方向键/回车/Esc 仍应可用，因此在 document 上补一层兜底监听。
 */
function onDocumentKeydown(event: KeyboardEvent): void {
  if (!props.open || event.defaultPrevented || event.isComposing) {
    return
  }
  // 输入框内的按键已由 onInputKeydown 处理，避免重复执行
  if (event.target === inputEl.value) {
    return
  }
  onInputKeydown(event)
}

/* ===== 数据加载 ===== */

let debounceTimer: ReturnType<typeof setTimeout> | null = null
// 请求序号：只接受最后一次查询的响应，防止慢响应覆盖新结果
let requestSeq = 0

function clearDebounce(): void {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
    debounceTimer = null
  }
}

async function runSearch(term: string): Promise<void> {
  const trimmed = term.trim()
  if (!trimmed) {
    searchResult.value = null
    searching.value = false
    searchError.value = ''
    return
  }
  const seq = ++requestSeq
  searching.value = true
  searchError.value = ''
  try {
    const result = await searchAll({ q: trimmed, limit: HITS_PER_TYPE })
    if (seq !== requestSeq) {
      return
    }
    searchResult.value = result
    activeIndex.value = 0
  } catch (caught) {
    if (seq !== requestSeq) {
      return
    }
    searchResult.value = null
    searchError.value = resolveErrorMessage(caught, '搜索失败，请稍后重试')
  } finally {
    if (seq === requestSeq) {
      searching.value = false
    }
  }
}

function scheduleSearch(term: string): void {
  clearDebounce()
  const trimmed = term.trim()
  if (!trimmed) {
    requestSeq += 1
    searchResult.value = null
    searching.value = false
    searchError.value = ''
    keyword.value = ''
    activeIndex.value = 0
    return
  }
  searching.value = true
  debounceTimer = setTimeout(() => {
    debounceTimer = null
    keyword.value = trimmed
    activeIndex.value = 0
    void runSearch(trimmed)
  }, SEARCH_DEBOUNCE_MS)
}

async function loadRecentMeetings(): Promise<void> {
  try {
    const result = await listMeetings({ page: 1, page_size: RECENT_MEETING_COUNT })
    recentMeetings.value = result.items
  } catch {
    // 拉取失败时面板降级为仅页面/动作命令
    recentMeetings.value = []
  }
}

watch(
  () => props.open,
  (open) => {
    document.removeEventListener('keydown', onDocumentKeydown)
    if (!open) {
      clearDebounce()
      return
    }
    document.addEventListener('keydown', onDocumentKeydown)
    query.value = ''
    keyword.value = ''
    activeIndex.value = 0
    searchResult.value = null
    searchError.value = ''
    searching.value = false
    void loadRecentMeetings()
    void nextTick(() => inputEl.value?.focus())
  },
  { immediate: true },
)

watch(query, (value) => {
  scheduleSearch(value)
})

// 结果变短（如换关键词）后，避免高亮索引停在越界位置
watch(
  () => results.value.length,
  (length) => {
    if (activeIndex.value >= length) {
      activeIndex.value = 0
    }
  },
)

onBeforeUnmount(() => {
  clearDebounce()
  document.removeEventListener('keydown', onDocumentKeydown)
})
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
  max-height: min(64vh, 34rem);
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

.cmdk__status {
  flex: 0 0 auto;
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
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

/* 命中汇总：小字说明条，不抢结果区的注意力 */
.cmdk__summary {
  margin: 0;
  padding: 0.45rem var(--space-4) 0;
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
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
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin: 0;
  padding: 0.35rem var(--space-2);
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 650;
  letter-spacing: 0.04em;
}

.cmdk__group-count {
  color: var(--color-subtle-foreground);
  font-weight: 500;
  letter-spacing: 0;
}

.cmdk__item {
  display: flex;
  align-items: flex-start;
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
  border-radius: var(--radius-sm);
}

.cmdk__item-icon--primary {
  color: var(--color-primary);
  background: rgba(21, 94, 239, 0.08);
}

.cmdk__item-icon--accent {
  color: var(--color-accent-strong);
  background: var(--color-accent-soft);
}

.cmdk__item-icon--neutral {
  color: var(--color-muted-foreground);
  background: var(--color-surface-muted);
}

.cmdk__item-main {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.cmdk__item-label {
  overflow: hidden;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cmdk__item-snippet {
  display: -webkit-box;
  overflow: hidden;
  color: var(--color-foreground);
  font-size: 0.8125rem;
  line-height: 1.5;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.cmdk__item-hint {
  overflow: hidden;
  color: var(--color-muted-foreground);
  font-size: 0.75rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cmdk__mark {
  padding: 0 1px;
  color: inherit;
  background: rgba(250, 204, 21, 0.32);
  border-radius: 2px;
}

.cmdk__item-enter {
  flex: 0 0 auto;
}

.cmdk__hint {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-3) var(--space-4);
  font-size: 0.8125rem;
  text-align: center;
  list-style: none;
}

.cmdk__hint--error {
  justify-content: center;
  color: var(--color-down);
}

.cmdk__retry {
  padding: 0.15rem 0.6rem;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: var(--text-xs);
  font-weight: 600;
  background: var(--color-primary-soft);
  border: 1px solid rgba(21, 94, 239, 0.25);
  border-radius: var(--radius-pill);
  cursor: pointer;
}

.cmdk__empty {
  padding: var(--space-6) var(--space-4);
  color: var(--color-muted-foreground);
  font-size: 0.875rem;
  text-align: center;
  list-style: none;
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

@media (max-width: 600px) {
  .cmdk {
    padding-top: 8vh;
  }

  .cmdk__foot {
    display: none;
  }
}
</style>
