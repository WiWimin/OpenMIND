<template>
  <section class="home">
    <!-- Hero 横幅：渐变背景融入页面，保留鹦鹉 IP -->
    <section class="home__hero">
      <div class="home__hero-mask" aria-hidden="true" />
      <div class="home__hero-copy">
        <h1 class="home__greeting">{{ greeting }}，{{ userName }} <span aria-hidden="true">👋</span></h1>
        <p class="home__summary">
          今天有 <strong>{{ stats.scheduled }}</strong> 场会议和
          <strong>{{ stats.todo }}</strong> 项待办任务
        </p>
        <span class="home__tag">
          <NavIcon name="sparkle" :size="14" />
          专注高效 · 从每一场会议开始
        </span>
      </div>
      <!-- 鹦鹉 IP -->
      <img class="home__hero-ip" :src="parrotUrl" alt="" aria-hidden="true" />
    </section>

    <ErrorMessage
      v-if="statsError"
      :error="statsError"
      fallback="统计数据加载失败。"
      retryable
      @retry="loadStats"
    />

    <!-- 今日概览数据条：2 个指标，无边框，分隔线区分 -->
    <div class="home__stats-bar">
      <div class="home__stat">
        <span class="home__stat-icon home__stat-icon--blue">
          <NavIcon name="video" :size="16" />
        </span>
        <div>
          <div class="home__stat-num">{{ stats.scheduled }}</div>
          <div class="home__stat-label">今日会议</div>
        </div>
      </div>
      <div class="home__stat">
        <span class="home__stat-icon home__stat-icon--amber">
          <NavIcon name="tasks" :size="16" />
        </span>
        <div>
          <div class="home__stat-num">{{ stats.todo }}</div>
          <div class="home__stat-label">待办任务</div>
        </div>
      </div>
    </div>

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

      <EmptyState v-else-if="recentMeetings.length === 0" title="还没有会议">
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

      <EmptyState v-else-if="tasks.length === 0" title="暂无待办任务">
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
                ? (isOverdue(task) ? '已逾期' : formatDate(task.due_date))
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
import parrotUrl from '@/assets/ip/assistant-parrot.png'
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
import { formatDate } from '@/utils/datetime'
import { meetingStatusMeta } from '@/utils/statusLabels'

const MEETING_LIMIT = 5
const TASK_LIMIT = 5

const store = useMeetingsStore()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const toast = useToast()

const stats = ref({ scheduled: 0, todo: 0 })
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

async function loadStats(): Promise<void> {
  statsLoading.value = true
  statsError.value = null
  try {
    const [scheduled, todo] = await Promise.all([
      listMeetings({ status: 'scheduled', page: 1, page_size: 1 }),
      listTasks({ status: 'todo', page: 1, page_size: 1 }),
    ])
    stats.value = {
      scheduled: scheduled.pagination.total,
      todo: todo.pagination.total,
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

/* === Hero 横幅：融入背景，保留鹦鹉 IP === */
.home__hero {
  position: relative;
  overflow: hidden;
  padding: 1.75rem 2rem 2rem;
  background: linear-gradient(118deg, #2b7bf6 0%, #4f97ff 52%, #8fc7ff 100%);
  border-radius: var(--radius-xl);
  box-shadow: 0 12px 32px rgba(21, 94, 239, 0.15);
}

.home__hero-mask {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    90deg,
    rgba(31, 107, 245, 0.88) 0%,
    rgba(43, 123, 246, 0.55) 45%,
    rgba(43, 123, 246, 0) 72%
  );
  pointer-events: none;
}

.home__hero-copy {
  position: relative;
  z-index: 1;
  max-width: 60%;
}

.home__greeting {
  margin: 0;
  font-family: var(--font-display);
  font-size: 1.5rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: #ffffff;
}

.home__summary {
  margin: var(--space-1) 0 0;
  color: rgba(255, 255, 255, 0.9);
  font-size: 0.875rem;
}

.home__summary strong {
  padding: 0 2px;
  color: #ffffff;
  font-size: 1rem;
  font-weight: 700;
}

.home__tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: var(--space-3);
  padding: 0.3rem 0.8rem;
  color: #ffffff;
  font-size: 0.75rem;
  font-weight: 600;
  background: rgba(255, 255, 255, 0.14);
  border: 1px solid rgba(255, 255, 255, 0.24);
  border-radius: var(--radius-pill);
  -webkit-backdrop-filter: blur(8px);
  backdrop-filter: blur(8px);
}

/* 鹦鹉 IP：右侧浮在 Hero 上 */
.home__hero-ip {
  position: absolute;
  right: 1.5rem;
  bottom: -0.3rem;
  z-index: 2;
  width: 6.5rem;
  height: auto;
  filter: drop-shadow(0 6px 16px rgba(0, 0, 0, 0.12));
  pointer-events: none;
}

/* === 今日概览数据条：2 个指标，无边框，分隔线区分 === */
.home__stats-bar {
  display: flex;
  align-items: center;
  padding: 0 0.25rem;
}

.home__stat {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.35rem 1.25rem;
  position: relative;
}

.home__stat:not(:last-child)::after {
  content: '';
  position: absolute;
  right: 0;
  top: 25%;
  bottom: 25%;
  width: 1px;
  background: var(--color-border);
}

.home__stat-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 2rem;
  height: 2rem;
  border-radius: var(--radius-sm);
}

.home__stat-icon--blue {
  background: var(--color-primary-soft);
  color: var(--color-primary);
}

.home__stat-icon--amber {
  background: #fef3c7;
  color: #b45309;
}

.home__stat-num {
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1;
  color: var(--color-foreground);
}

.home__stat-label {
  font-size: 0.6875rem;
  color: var(--color-muted-foreground);
  margin-top: 2px;
}

/* === 分隔线 === */
.home__divider {
  height: 1px;
  background: linear-gradient(90deg, transparent 5%, var(--color-border) 50%, transparent 95%);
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
  opacity: 0.8;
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
  font-size: 0.8125rem;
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

.home__meeting:hover .home__meeting-arrow {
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
  border: solid #ffffff;
  border-width: 0 2px 2px 0;
  transform: rotate(45deg) scale(0);
  pointer-events: none;
  transition: transform 0.16s ease;
}

.home__task-check:checked {
  background: #16a34a;
  border-color: #16a34a;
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
  font-size: 0.6875rem;
  white-space: nowrap;
}

.home__task-due--overdue {
  color: var(--color-down);
  font-weight: 600;
}

@media (max-width: 640px) {
  .home__hero-copy {
    max-width: 100%;
  }

  .home__hero-ip {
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
