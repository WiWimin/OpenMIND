<template>
  <section class="home">
    <!-- Hero 横幅：问候 + 快捷动作，右侧 IP -->
    <section class="home__hero">
      <div class="home__hero-copy">
        <h1 class="home__greeting">{{ greeting }}，{{ userName }}</h1>
        <p class="home__summary">
          还有 <strong>{{ stats.scheduled }}</strong> 场会议待开 ·
          <strong>{{ stats.todo }}</strong> 项待办任务
        </p>
        <div class="home__hero-actions">
          <AppButton size="sm" @click="openCreate">新建会议</AppButton>
          <AppButton
            v-if="recentMeetings.length > 0"
            variant="ghost"
            size="sm"
            @click="continueLatestMeeting"
          >
            继续上次会议
          </AppButton>
          <AppButton variant="ghost" size="sm" @click="goUploadAudio">上传音频</AppButton>
        </div>
      </div>
      <!-- 鹦鹉 IP：欢迎介绍姿态 + 旁边对话气泡 -->
      <div class="home__hero-ip-wrap">
        <span class="home__hero-bubble" aria-hidden="true">
          <span class="home__hero-bubble-title">开会啦～</span>
          <span class="home__hero-bubble-text">记录要点 · 跟进待办</span>
        </span>
        <img class="home__hero-ip" :src="parrotUrl" alt="" aria-hidden="true" />
      </div>
    </section>

    <ErrorMessage
      v-if="statsError"
      :error="statsError"
      fallback="统计数据加载失败。"
      retryable
      @retry="loadStats"
    />

    <!-- 统计卡：数值优先，图标靠右，四列同一基线 -->
    <section v-else class="home__stats" aria-label="数据概览">
      <div class="home__stat-grid">
        <button type="button" class="home__stat" @click="goMeetings">
          <span class="home__stat-main">
            <span class="home__stat-value">{{ stats.scheduled }}</span>
            <span class="home__stat-label">已安排会议</span>
          </span>
          <span class="home__stat-icon home__stat-icon--primary" aria-hidden="true">
            <NavIcon name="video" :size="16" />
          </span>
        </button>
        <button type="button" class="home__stat" @click="goTasks">
          <span class="home__stat-main">
            <span class="home__stat-value">{{ stats.todo }}</span>
            <span class="home__stat-label">待办任务</span>
          </span>
          <span class="home__stat-icon home__stat-icon--accent" aria-hidden="true">
            <NavIcon name="tasks" :size="16" />
          </span>
        </button>
        <button type="button" class="home__stat" @click="goMeetings">
          <span class="home__stat-main">
            <span class="home__stat-value">{{ stats.archived }}</span>
            <span class="home__stat-label">已归档会议</span>
          </span>
          <span class="home__stat-icon home__stat-icon--muted" aria-hidden="true">
            <NavIcon name="archive" :size="16" />
          </span>
        </button>
        <button type="button" class="home__stat" @click="goTasks">
          <span class="home__stat-main">
            <span
              class="home__stat-value"
              :class="{ 'home__stat-value--danger': stats.overdue > 0 }"
            >
              {{ stats.overdue }}
            </span>
            <span class="home__stat-label">逾期任务</span>
          </span>
          <span class="home__stat-icon home__stat-icon--danger" aria-hidden="true">
            <NavIcon name="clock" :size="16" />
          </span>
        </button>
      </div>
    </section>

    <!-- 分隔线 -->
    <div class="home__divider" />

    <!-- 我的会议（上下堆叠） -->
    <section id="my-meetings" class="home__section">
      <header class="home__section-head">
        <h2 class="home__section-title">我的会议</h2>
        <RouterLink class="home__section-link" :to="{ name: ROUTE_NAMES.meetings }">
          查看全部
          <NavIcon name="chevron" :size="14" />
        </RouterLink>
      </header>

      <LoadingSpinner
        v-if="store.loading && store.items.length === 0"
        class="home__state"
      />

      <ErrorMessage
        v-else-if="store.error"
        :error="store.error"
        retryable
        @retry="store.fetchList()"
      />

      <EmptyState
        v-else-if="recentMeetings.length === 0"
        title="还没有会议"
        description="从新建第一场会议开始：导入资料、生成纪要、跟进待办。"
      >
        <AppButton @click="openCreate">新建会议</AppButton>
      </EmptyState>

      <div v-else class="home__meeting-list">
        <button
          v-for="meeting in recentMeetings"
          :key="meeting.meeting_id"
          type="button"
          class="home__meeting"
          @click="openDetail(meeting.meeting_id)"
        >
          <span class="home__meeting-icon" aria-hidden="true">
            <NavIcon name="video" :size="14" />
          </span>
          <span class="home__meeting-title">{{ meeting.title }}</span>
          <span class="home__meeting-time">{{ formatMeetingTime(meeting.meeting_time) }}</span>
          <StatusBadge
            class="home__meeting-badge"
            :label="meetingStatusMeta[meeting.status].label"
            :tone="meetingStatusMeta[meeting.status].tone"
          />
          <span class="home__meeting-arrow" aria-hidden="true">
            <NavIcon name="chevron" :size="14" />
          </span>
        </button>
      </div>
    </section>

    <!-- 分隔线 -->
    <div class="home__divider" />

    <!-- 待办任务（上下堆叠） -->
    <section id="todo-tasks" class="home__section">
      <header class="home__section-head">
        <h2 class="home__section-title">待办任务</h2>
        <RouterLink class="home__section-link" :to="{ name: ROUTE_NAMES.tasks }">
          查看全部
          <NavIcon name="chevron" :size="14" />
        </RouterLink>
      </header>

      <LoadingSpinner
        v-if="tasksLoading && tasks.length === 0"
        class="home__state"
      />

      <ErrorMessage
        v-else-if="tasksError"
        :error="tasksError"
        retryable
        @retry="loadTasks"
      />

      <EmptyState
        v-else-if="tasks.length === 0"
        title="暂无待办任务"
        description="在纪要页确认行动项并转为任务后，会显示在这里。"
      >
        <RouterLink :to="{ name: ROUTE_NAMES.meetings }">
          <AppButton variant="ghost">去查看会议</AppButton>
        </RouterLink>
      </EmptyState>

      <div v-else class="home__task-list">
        <label
          v-for="task in tasks"
          :key="task.task_id"
          class="home__task"
          :class="{ 'home__task--leaving': leavingIds.has(task.task_id) }"
        >
          <span class="home__task-check-wrap">
            <input
              type="checkbox"
              class="home__task-check"
              :checked="checkedIds.has(task.task_id)"
              :disabled="savingTaskId === task.task_id"
              :aria-label="`完成任务：${task.title}`"
              @change="completeTask(task)"
            />
            <span class="home__task-check-mark" aria-hidden="true" />
          </span>
          <span
            class="home__task-title"
            :class="{ 'home__task-title--done': checkedIds.has(task.task_id) }"
          >
            {{ task.title }}
          </span>
          <span
            class="home__task-due"
            :class="{ 'home__task-due--overdue': isOverdue(task) }"
          >
            <NavIcon name="clock" :size="11" />
            {{
              task.due_date
                ? (isOverdue(task) ? `逾期 ${formatDueDate(task.due_date)}` : formatDueDate(task.due_date))
                : '未设置'
            }}
          </span>
        </label>
      </div>
    </section>

    <CreateMeetingDialog ref="createDialog" />
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { listMeetings } from '@/api/meetings'
import { listTasks, updateTask } from '@/api/tasks'
import parrotUrl from '@/assets/ip/parrot-welcome.png'
import AppButton from '@/components/AppButton.vue'
import CreateMeetingDialog from '@/components/CreateMeetingDialog.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import NavIcon from '@/components/NavIcon.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useToast } from '@/composables/useToast'
import { ROUTE_NAMES } from '@/constants/routeNames'
import { useAuthStore } from '@/stores/auth'
import { useMeetingsStore } from '@/stores/meetings'
import type { PersonalTask } from '@/types/task'
import { meetingStatusMeta } from '@/utils/statusLabels'

const MEETING_LIMIT = 5
const TASK_LIMIT = 5

const store = useMeetingsStore()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const toast = useToast()

const stats = ref({ scheduled: 0, archived: 0, todo: 0, overdue: 0 })
const statsLoading = ref(true)
const statsError = ref<unknown>(null)

const tasks = ref<PersonalTask[]>([])
const tasksLoading = ref(true)
const tasksError = ref<unknown>(null)
const savingTaskId = ref<string | null>(null)
const checkedIds = ref(new Set<string>())
const leavingIds = ref(new Set<string>())
const createDialog = ref<InstanceType<typeof CreateMeetingDialog> | null>(null)

const userName = computed(() => auth.user?.name ?? '朋友')

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 9) return '早上好'
  if (hour < 12) return '上午好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

const recentMeetings = computed(() => store.items.slice(0, MEETING_LIMIT))

function formatMeetingTime(value: string | null): string {
  const date = new Date(value ?? '')
  if (!value || Number.isNaN(date.getTime())) {
    return '未安排时间'
  }
  const startOfDay = (input: Date): number =>
    new Date(input.getFullYear(), input.getMonth(), input.getDate()).getTime()
  const dayOffset = Math.round((startOfDay(date) - startOfDay(new Date())) / 86_400_000)
  const time = `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
  if (dayOffset === 0) return `今天 ${time}`
  if (dayOffset === 1) return `明天 ${time}`
  if (dayOffset === -1) return `昨天 ${time}`
  return `${date.getMonth() + 1}月${date.getDate()}日 ${time}`
}

/** 截止日期按「今天 / 明天 / M月D日」展示，避免整串 ISO 日期占宽 */
function formatDueDate(value: string): string {
  const date = new Date(`${value}T00:00:00`)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  const startOfDay = (input: Date): number =>
    new Date(input.getFullYear(), input.getMonth(), input.getDate()).getTime()
  const dayOffset = Math.round((startOfDay(date) - startOfDay(new Date())) / 86_400_000)
  if (dayOffset === 0) return '今天'
  if (dayOffset === 1) return '明天'
  if (dayOffset === -1) return '昨天'
  return `${date.getMonth() + 1}月${date.getDate()}日`
}

/** 逾期判定：截止日期早于今天 23:59:59 且未完成 */
function isTaskDueBefore(task: PersonalTask, deadline: number): boolean {
  if (!task.due_date) {
    return false
  }
  const due = new Date(`${task.due_date}T23:59:59`)
  return !Number.isNaN(due.getTime()) && due.getTime() < deadline
}

async function loadStats(): Promise<void> {
  statsLoading.value = true
  statsError.value = null
  try {
    const [scheduled, archived, todo] = await Promise.all([
      listMeetings({ status: 'scheduled', page: 1, page_size: 1 }),
      listMeetings({ status: 'archived', page: 1, page_size: 1 }),
      listTasks({ status: 'todo', page: 1, page_size: 100 }),
    ])
    stats.value = {
      scheduled: scheduled.pagination.total,
      archived: archived.pagination.total,
      todo: todo.pagination.total,
      // 逾期数按当前返回的待办计算（不做跨页全量统计，避免口径夸大）
      overdue: todo.items.filter((task) => isTaskDueBefore(task, Date.now())).length,
    }
  } catch (error) {
    statsError.value = error
  } finally {
    statsLoading.value = false
  }
}

async function loadTasks(): Promise<void> {
  tasksLoading.value = true
  tasksError.value = null
  try {
    const result = await listTasks({ status: 'todo', page: 1, page_size: TASK_LIMIT })
    tasks.value = result.items
  } catch (error) {
    tasksError.value = error
  } finally {
    tasksLoading.value = false
  }
}

async function completeTask(task: PersonalTask): Promise<void> {
  if (savingTaskId.value) {
    return
  }
  savingTaskId.value = task.task_id
  checkedIds.value.add(task.task_id)
  try {
    await updateTask(task.task_id, { status: 'completed' })
    toast.success('任务已完成，已移入已归档任务')
    stats.value = { ...stats.value, todo: Math.max(stats.value.todo - 1, 0) }
    leavingIds.value.add(task.task_id)
    window.setTimeout(() => {
      tasks.value = tasks.value.filter((item) => item.task_id !== task.task_id)
      checkedIds.value.delete(task.task_id)
      leavingIds.value.delete(task.task_id)
    }, 1200)
  } catch (error) {
    checkedIds.value.delete(task.task_id)
    tasksError.value = error
  } finally {
    savingTaskId.value = null
  }
}

function isOverdue(task: PersonalTask): boolean {
  if (!task.due_date || checkedIds.value.has(task.task_id)) {
    return false
  }
  const due = new Date(`${task.due_date}T23:59:59`)
  if (Number.isNaN(due.getTime())) {
    return false
  }
  return due.getTime() < Date.now()
}

function openCreate(): void {
  createDialog.value?.open()
}

function openDetail(meetingId: string): void {
  // 点击会议直达工作台（资料预处理），不再经过文件列表页
  void router.push({ name: ROUTE_NAMES.preprocess, query: { meetingId } })
}

function continueLatestMeeting(): void {
  const latest = recentMeetings.value[0]
  if (latest) {
    openDetail(latest.meeting_id)
  }
}

function goUploadAudio(): void {
  // 录音转写页会自动选中最近一场会议；无会议时展示空状态引导
  void router.push({ name: ROUTE_NAMES.asr })
}

function goMeetings(): void {
  void router.push({ name: ROUTE_NAMES.meetings })
}

function goTasks(): void {
  void router.push({ name: ROUTE_NAMES.tasks })
}

onMounted(() => {
  void loadStats()
  void loadTasks()
  void store.fetchList()
  scrollToHashSection()
})

function scrollToHashSection(): void {
  if (!route.hash) {
    return
  }
  window.requestAnimationFrame(() => {
    document.querySelector(route.hash)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
}

watch(
  () => route.fullPath,
  () => {
    scrollToHashSection()
  },
)
</script>

<style scoped>
.home {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

/* === Hero 横幅：问候 + 快捷动作，右侧 IP === */
.home__hero {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-5);
  padding: 1.35rem 1.75rem;
  background: var(--color-primary-soft);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl);
}

.home__hero-copy {
  position: relative;
  z-index: 1;
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.home__greeting {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--color-foreground);
}

.home__summary {
  margin: var(--space-1) 0 0;
  color: var(--color-muted-foreground);
  font-size: var(--text-base);
}

.home__summary strong {
  padding: 0 2px;
  color: var(--color-primary-strong);
  font-size: 1.0625rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

/* 快捷动作：新建会议 / 继续上次会议 / 上传音频 */
.home__hero-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin-top: var(--space-3);
}

/* IP 形象：贴住横幅底边，气泡在其左侧，避免遮住脸 */
.home__hero-ip-wrap {
  position: relative;
  z-index: 1;
  flex: 0 0 auto;
  align-self: flex-end;
  margin-bottom: -1.35rem;
}

.home__hero-ip {
  position: relative;
  z-index: 1;
  display: block;
  width: 9.5rem;
  height: auto;
  pointer-events: none;
}

/* 鹦鹉左侧的对话气泡：小尾巴指向鹦鹉 */
.home__hero-bubble {
  position: absolute;
  right: calc(100% - 1.2rem);
  bottom: 42%;
  z-index: 2;
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: max-content;
  max-width: 11rem;
  padding: 10px 14px;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
}

.home__hero-bubble::after {
  content: "";
  position: absolute;
  right: -6px;
  bottom: 14px;
  width: 12px;
  height: 12px;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
  transform: rotate(-45deg);
}

.home__hero-bubble-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: var(--color-primary-strong);
  line-height: 1.3;
}

.home__hero-bubble-text {
  font-size: var(--text-xs);
  color: var(--color-muted-foreground);
  line-height: 1.4;
}

/* === 统计卡：数据概览 === */
.home__stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-3);
}

.home__stat {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-3) var(--space-4);
  color: inherit;
  font: inherit;
  text-align: left;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast);
}

.home__stat-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.home__stat:hover {
  border-color: var(--color-primary-border);
  background: var(--color-surface-strong);
}

.home__stat:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.home__stat-icon {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  width: 2.1rem;
  height: 2.1rem;
  border-radius: var(--radius-md);
}

.home__stat-icon--primary {
  color: var(--color-primary);
  background: var(--color-primary-soft);
}

.home__stat-icon--accent {
  color: var(--color-accent-strong);
  background: var(--color-accent-soft);
}

.home__stat-icon--muted {
  color: var(--color-muted-foreground);
  background: var(--color-surface-muted);
}

.home__stat-icon--danger {
  color: var(--color-down);
  background: var(--color-down-soft);
}

.home__stat-value {
  font-size: 1.375rem;
  font-weight: 700;
  line-height: 1.2;
  color: var(--color-foreground);
}

.home__stat-value--danger {
  color: var(--color-down);
}

.home__stat-label {
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
}

/* === 分隔线 === */
.home__divider {
  height: 1px;
  background: var(--color-border);
}

/* === 区块通用 === */
.home__section {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  scroll-margin-top: 5rem;
}

.home__section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding-bottom: 0.4rem;
  margin-bottom: 0.25rem;
  border-bottom: 1px solid var(--color-border);
}

.home__section-title {
  margin: 0;
  font-size: 0.875rem;
  font-weight: 650;
  color: var(--color-foreground);
}

.home__section-link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--color-primary-strong);
  font-size: 0.75rem;
  font-weight: 600;
  text-decoration: none;
}

.home__section-link:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.home__state {
  display: flex;
  justify-content: center;
  padding: var(--space-5);
}

/* === 会议列表 === */
.home__meeting-list {
  display: flex;
  flex-direction: column;
}

.home__meeting {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) 7rem auto auto;
  align-items: center;
  gap: 0.6rem;
  width: 100%;
  padding: 0.5rem 0.4rem;
  color: inherit;
  font: inherit;
  text-align: left;
  background: transparent;
  border: 0;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.home__meeting:hover {
  background: var(--color-surface-muted);
}

.home__meeting:focus-visible {
  outline: none;
  background: var(--color-primary-soft);
  box-shadow: var(--focus-ring);
}

.home__meeting:hover .home__meeting-title,
.home__meeting:focus-visible .home__meeting-title {
  color: var(--color-primary-strong);
}

.home__meeting-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 1.75rem;
  height: 1.75rem;
  color: var(--color-subtle-foreground);
  background: var(--color-surface-muted);
  border-radius: var(--radius-sm);
  flex-shrink: 0;
}

.home__meeting-title {
  font-size: var(--text-base);
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.home__meeting-time {
  font-size: 0.75rem;
  color: var(--color-muted-foreground);
  text-align: center;
  white-space: nowrap;
}

.home__meeting-badge {
  flex-shrink: 0;
}

.home__meeting-arrow {
  color: var(--color-subtle-foreground);
  opacity: 0;
  transition: opacity var(--transition-fast);
  flex-shrink: 0;
}

.home__meeting:hover .home__meeting-arrow,
.home__meeting:focus-visible .home__meeting-arrow {
  opacity: 1;
}

/* === 待办任务列表 === */
.home__task-list {
  display: flex;
  flex-direction: column;
}

.home__task {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) 7rem;
  align-items: center;
  gap: 0.6rem;
  padding: 0.5rem 0.4rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.home__task:hover {
  background: var(--color-surface-muted);
}

.home__task:focus-within {
  background: var(--color-primary-soft);
  box-shadow: var(--focus-ring);
}

.home__task--leaving {
  opacity: 0;
  transform: translateX(8px);
  transition:
    opacity 0.6s ease,
    transform 0.6s ease;
}

.home__task-check-wrap {
  position: relative;
  flex: 0 0 auto;
  display: inline-flex;
  width: 1.1rem;
  height: 1.1rem;
}

.home__task-check {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  margin: 0;
  appearance: none;
  background: var(--color-surface);
  border: 1.5px solid var(--color-border-strong);
  border-radius: 0.25rem;
  cursor: pointer;
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.home__task-check:hover:not(:disabled) {
  border-color: var(--color-primary);
}

.home__task-check:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.home__task-check:disabled {
  cursor: progress;
}

.home__task-check-mark {
  position: absolute;
  top: 0.1rem;
  left: 0.3rem;
  width: 0.28rem;
  height: 0.55rem;
  border: solid var(--color-primary-contrast);
  border-width: 0 2px 2px 0;
  transform: rotate(45deg) scale(0);
  pointer-events: none;
  transition: transform 0.16s ease;
}

.home__task-check:checked {
  background: var(--color-ok);
  border-color: var(--color-ok);
}

.home__task-check:checked + .home__task-check-mark {
  transform: rotate(45deg) scale(1);
}

.home__task-title {
  font-size: 0.8125rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color var(--transition-fast);
}

.home__task-title--done {
  color: var(--color-muted-foreground);
  text-decoration: line-through;
}

.home__task-due {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  justify-content: center;
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
  white-space: nowrap;
}

.home__task-due--overdue {
  color: var(--color-down);
  font-weight: 600;
}

@media (max-width: 900px) {
  .home__hero-ip {
    width: 10rem;
  }

  .home__stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .home__hero {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-3);
  }

  .home__hero-ip-wrap {
    display: none;
  }

  .home__meeting {
    grid-template-columns: auto minmax(0, 1fr) auto;
  }

  .home__meeting-time,
  .home__meeting-arrow {
    display: none;
  }

  .home__task {
    grid-template-columns: auto minmax(0, 1fr);
  }

  .home__task-due {
    display: none;
  }
}
</style>
