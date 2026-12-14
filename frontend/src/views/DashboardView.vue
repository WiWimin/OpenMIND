<template>
  <section class="home">
    <!-- Hero 横幅：问候 + 主张 + IP -->
    <section class="home__hero">
      <!-- 右侧：与 IP 融合的会议圆桌环形背景 -->
      <div class="home__hero-art" aria-hidden="true">
        <svg viewBox="0 0 320 320" fill="none">
          <g stroke="#ffffff" stroke-opacity="0.22">
            <circle cx="160" cy="160" r="74" />
            <circle cx="160" cy="160" r="116" stroke-dasharray="3 11" stroke-opacity="0.26" />
            <circle cx="160" cy="160" r="156" stroke-opacity="0.1" />
          </g>
          <g fill="#ffffff" fill-opacity="0.34">
            <circle cx="160" cy="86" r="4" />
            <circle cx="234" cy="160" r="4" />
            <circle cx="160" cy="234" r="4" />
            <circle cx="86" cy="160" r="4" />
            <circle cx="212" cy="108" r="3" />
            <circle cx="212" cy="212" r="3" />
            <circle cx="108" cy="212" r="3" />
            <circle cx="108" cy="108" r="3" />
          </g>
        </svg>
      </div>

      <div class="home__hero-head">
        <p class="home__greeting">{{ greeting }}，{{ userName }}</p>
        <p class="home__summary" :aria-busy="statsLoading">
          已安排 <strong>{{ stats.scheduled }}</strong> 场会议 ·
          <strong>{{ stats.todo }}</strong> 项待办任务
        </p>
      </div>
      <!-- 主张：细瘦字体两行错落 -->
      <p class="home__slogan">
        <span class="home__slogan-main">专注高效</span>
        <span class="home__slogan-sub">从每一场会议开始</span>
      </p>

      <!-- 鹦鹉 IP：头顶气泡 -->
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

    <!-- 三块列表共用一张背景，弱化单卡的分割感 -->
    <div class="home__panels">
      <!-- 下一场会议：只提醒最近的一场，避免与下方「我的会议」重复 -->
      <section v-if="upcomingMeetings.length > 0" class="home__section" aria-label="下一场会议">
        <header class="home__section-head">
          <h2 class="home__section-title">下一场会议</h2>
          <RouterLink class="home__section-link" :to="{ name: ROUTE_NAMES.meetings }">
            全部会议
            <NavIcon name="chevron" :size="14" />
          </RouterLink>
        </header>
        <div class="home__resume-list">
          <button
            v-for="meeting in upcomingMeetings"
            :key="meeting.meeting_id"
            type="button"
            class="home__resume-item"
            @click="openDetail(meeting.meeting_id)"
          >
            <span class="home__resume-main">
              <span class="home__resume-dot" aria-hidden="true" />
              <span class="home__resume-name">{{ meeting.title }}</span>
            </span>
            <span class="home__resume-meta">{{ formatMeetingTime(meeting.meeting_time) }}</span>
            <span class="home__resume-go">
              继续
              <NavIcon name="chevron" :size="13" />
            </span>
          </button>
        </div>
        <img
          class="home__watermark home__watermark--ip"
          :src="resumeParrotUrl"
          alt=""
          aria-hidden="true"
        />
      </section>

      <!-- 我的会议：全部会议（含已归档）按最近更新排序 -->
      <section id="my-meetings" class="home__section">
        <header class="home__section-head">
          <h2 class="home__section-title">我的会议</h2>
          <RouterLink class="home__section-link" :to="{ name: ROUTE_NAMES.meetings }">
            查看全部
            <NavIcon name="chevron" :size="14" />
          </RouterLink>
        </header>

        <LoadingSpinner v-if="store.loading && store.items.length === 0" class="home__state" />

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
            <span class="home__meeting-main">
              <span class="home__meeting-icon" aria-hidden="true">
                <NavIcon name="video" :size="14" />
              </span>
              <span class="home__meeting-title">{{ meeting.title }}</span>
            </span>
            <span class="home__meeting-time">{{ formatMeetingTime(meeting.meeting_time) }}</span>
            <span class="home__meeting-tail">
              <StatusBadge
                class="home__meeting-badge"
                :label="meetingStatusMeta[meeting.status].label"
                :tone="meetingStatusMeta[meeting.status].tone"
              />
              <span class="home__meeting-arrow" aria-hidden="true">
                <NavIcon name="chevron" :size="14" />
              </span>
            </span>
          </button>
        </div>
        <span class="home__watermark home__watermark--brand" aria-hidden="true">OpenMIND</span>
      </section>

      <!-- 待办任务（上下堆叠） -->
      <section id="todo-tasks" class="home__section">
        <header class="home__section-head">
          <h2 class="home__section-title">待办任务</h2>
          <RouterLink class="home__section-link" :to="{ name: ROUTE_NAMES.tasks }">
            查看全部
            <NavIcon name="chevron" :size="14" />
          </RouterLink>
        </header>

        <LoadingSpinner v-if="tasksLoading && tasks.length === 0" class="home__state" />

        <ErrorMessage v-else-if="tasksError" :error="tasksError" retryable @retry="loadTasks" />

        <EmptyState v-else-if="tasks.length === 0" title="暂无待办任务">
          <RouterLink :to="{ name: ROUTE_NAMES.meetings }">
            <AppButton variant="ghost">去查看会议</AppButton>
          </RouterLink>
        </EmptyState>

        <div v-else class="home__task-list">
          <div
            v-for="task in tasks"
            :key="task.task_id"
            class="home__task"
            :class="{ 'home__task--leaving': leavingIds.has(task.task_id) }"
          >
            <span class="home__task-main">
              <label class="home__task-check-wrap" :title="`完成任务：${task.title}`">
                <input
                  type="checkbox"
                  class="home__task-check"
                  :checked="checkedIds.has(task.task_id)"
                  :disabled="savingTaskId === task.task_id"
                  :aria-label="`完成任务：${task.title}`"
                  @change="completeTask(task)"
                />
                <span class="home__task-check-mark" aria-hidden="true" />
              </label>
              <span
                class="home__task-title"
                :class="{ 'home__task-title--done': checkedIds.has(task.task_id) }"
              >
                {{ task.title }}
              </span>
              <span v-if="task.status === 'in_progress'" class="home__task-tag">进行中</span>
            </span>
            <span class="home__task-due" :class="{ 'home__task-due--overdue': isOverdue(task) }">
              <NavIcon name="clock" :size="11" />
              {{
                task.due_date
                  ? isOverdue(task)
                    ? `逾期 ${formatDueDate(task.due_date)}`
                    : formatDueDate(task.due_date)
                  : '未设置'
              }}
            </span>
          </div>
        </div>
        <span class="home__watermark home__watermark--slogan" aria-hidden="true">专注高效</span>
      </section>
    </div>

    <CreateMeetingDialog ref="createDialog" />
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { listMeetings } from '@/api/meetings'
import { listTasks, updateTask } from '@/api/tasks'
import parrotUrl from '@/assets/ip/parrot-welcome.png'
import resumeParrotUrl from '@/assets/ip/memory-parrot.png'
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
const UPCOMING_LIMIT = 1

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

/** 下一场会议：已安排且尚未开始的会议里最近的一场 */
const upcomingMeetings = computed(() => {
  const now = Date.now()
  return store.items
    .filter((meeting) => {
      if (meeting.status !== 'scheduled' || !meeting.meeting_time) {
        return false
      }
      const start = new Date(meeting.meeting_time).getTime()
      return !Number.isNaN(start) && start >= now
    })
    .slice()
    .sort((a, b) => new Date(a.meeting_time!).getTime() - new Date(b.meeting_time!).getTime())
    .slice(0, UPCOMING_LIMIT)
})

/** 我的会议：全部会议（含已归档）按最近更新排序，不再与上面切分同一份数据 */
const recentMeetings = computed(() =>
  store.items
    .slice()
    .sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())
    .slice(0, MEETING_LIMIT),
)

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

async function loadStats(): Promise<void> {
  statsLoading.value = true
  statsError.value = null
  try {
    const [scheduled, todo, inProgress] = await Promise.all([
      listMeetings({ status: 'scheduled', page: 1, page_size: 1 }),
      listTasks({ status: 'todo', page: 1, page_size: 1 }),
      listTasks({ status: 'in_progress', page: 1, page_size: 1 }),
    ])
    stats.value = {
      scheduled: scheduled.pagination.total,
      todo: todo.pagination.total + inProgress.pagination.total,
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
    // 待办页签之内的「进行中」也要出现在首页，否则只剩从未开始的那些
    const [todo, inProgress] = await Promise.all([
      listTasks({ status: 'todo', page: 1, page_size: TASK_LIMIT }),
      listTasks({ status: 'in_progress', page: 1, page_size: TASK_LIMIT }),
    ])
    tasks.value = [...inProgress.items, ...todo.items].sort(compareTask).slice(0, TASK_LIMIT)
  } catch (error) {
    tasksError.value = error
  } finally {
    tasksLoading.value = false
  }
}

/** 排序：进行中优先，其次按截止日期（无截止日期排后），最后按更新时间 */
function compareTask(a: PersonalTask, b: PersonalTask): number {
  if (a.status !== b.status) {
    return a.status === 'in_progress' ? -1 : 1
  }
  const dueA = a.due_date ?? '9999-12-31'
  const dueB = b.due_date ?? '9999-12-31'
  if (dueA !== dueB) {
    return dueA < dueB ? -1 : 1
  }
  return new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
}

async function completeTask(task: PersonalTask): Promise<void> {
  if (savingTaskId.value) {
    return
  }
  savingTaskId.value = task.task_id
  checkedIds.value.add(task.task_id)
  try {
    await updateTask(task.task_id, { status: 'completed' })
    stats.value = { ...stats.value, todo: Math.max(stats.value.todo - 1, 0) }
    leavingIds.value.add(task.task_id)
    const removal = window.setTimeout(() => {
      tasks.value = tasks.value.filter((item) => item.task_id !== task.task_id)
      checkedIds.value.delete(task.task_id)
      leavingIds.value.delete(task.task_id)
    }, 1200)
    toast.success('任务已完成，已移入已归档任务', {
      action: { label: '撤销', run: () => void undoCompleteTask(task, removal) },
    })
  } catch (error) {
    checkedIds.value.delete(task.task_id)
    tasksError.value = error
  } finally {
    savingTaskId.value = null
  }
}

/** 撤销「完成任务」：把状态改回原来的待办 / 进行中，并让任务重新出现在列表里 */
async function undoCompleteTask(task: PersonalTask, removal: number): Promise<void> {
  window.clearTimeout(removal)
  leavingIds.value.delete(task.task_id)
  checkedIds.value.delete(task.task_id)
  try {
    await updateTask(task.task_id, {
      status: task.status === 'in_progress' ? 'in_progress' : 'todo',
    })
    stats.value = { ...stats.value, todo: stats.value.todo + 1 }
    if (!tasks.value.some((item) => item.task_id === task.task_id)) {
      tasks.value = [task, ...tasks.value].sort(compareTask).slice(0, TASK_LIMIT)
    }
    toast.success('已撤销，任务回到待办列表')
  } catch (error) {
    tasksError.value = error
    void loadTasks()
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

/* === Hero 横幅：主色底 + 细瘦主张 + IP === */
.home__hero {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 13.5rem;
  padding: 1.5rem 1.75rem 1.75rem;
  background: linear-gradient(102deg, #2f6bf2 0%, #4a83f7 56%, #74a4fb 100%);
  border-radius: var(--radius-xl);
}

/* 右侧光晕 + 圆桌环形：向外淡出，和鹦鹉蓝自然衔接 */
.home__hero-art {
  position: absolute;
  right: -7rem;
  bottom: -10rem;
  width: 32rem;
  height: 32rem;
  pointer-events: none;
  background: radial-gradient(closest-side, rgba(255, 255, 255, 0.42), rgba(255, 255, 255, 0) 68%);
}

.home__hero-art svg {
  display: block;
  width: 100%;
  height: 100%;
}

/* 顶部信息：时间问候 + 今日压力 */
.home__hero-head {
  position: absolute;
  top: 50%;
  left: 1.75rem;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  padding: 0.95rem 1.5rem 0.95rem 1.05rem;
  transform: translateY(-50%);
  isolation: isolate;
}

/* 文字底：一层柔光 + 半透明渐变的磨砂底，像一张浮在主色上的会议面板 */
.home__hero-head::before {
  content: '';
  position: absolute;
  z-index: -2;
  inset: -1.4rem -2.6rem -1.4rem -1.9rem;
  background: radial-gradient(
    60% 100% at 22% 50%,
    rgba(255, 255, 255, 0.22) 0%,
    rgba(255, 255, 255, 0.06) 48%,
    rgba(255, 255, 255, 0) 76%
  );
  filter: blur(22px);
  pointer-events: none;
}

.home__hero-head::after {
  content: '';
  position: absolute;
  z-index: -1;
  inset: 0;
  background: linear-gradient(
    148deg,
    rgba(255, 255, 255, 0.2) 0%,
    rgba(255, 255, 255, 0.07) 46%,
    rgba(255, 255, 255, 0.02) 100%
  );
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: var(--radius-lg);
  -webkit-mask-image: linear-gradient(90deg, #000 58%, rgba(0, 0, 0, 0) 100%);
  mask-image: linear-gradient(90deg, #000 58%, rgba(0, 0, 0, 0) 100%);
  pointer-events: none;
}
.home__greeting {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: #fff;
}

.home__summary {
  margin: 0;
  font-size: var(--text-base);
  color: rgba(255, 255, 255, 0.84);
}

.home__summary strong {
  padding: 0 1px;
  color: #fff;
  font-size: 1.0625rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

/* 主张：两行细瘦字，上一行靠左、下一行右移，形成错落 */
.home__slogan {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.15rem;
  margin: 0 auto;
  padding-left: 1.5rem;
}

.home__slogan-main {
  font-family: var(--font-slogan);
  font-size: 3rem;
  font-weight: 400;
  line-height: 1.1;
  letter-spacing: 0.32em;
  text-indent: 0.32em;
  color: #fff;
}

.home__slogan-sub {
  margin-left: 6.25rem;
  font-family: var(--font-slogan);
  font-size: 1.125rem;
  line-height: 1.4;
  letter-spacing: 0.44em;
  text-indent: 0.44em;
  color: rgba(255, 255, 255, 0.95);
}

/* IP 形象：贴住横幅底边，头顶为对话气泡 */
.home__hero-ip-wrap {
  position: absolute;
  right: 1.75rem;
  bottom: 0;
  z-index: 1;
  width: 10.5rem;
}

.home__hero-ip {
  position: relative;
  z-index: 1;
  display: block;
  width: 100%;
  height: auto;
  pointer-events: none;
  filter: drop-shadow(0 10px 18px rgba(9, 38, 102, 0.28));
}

.home__hero-bubble {
  position: absolute;
  z-index: 2;
  right: 4.2rem;
  bottom: calc(100% - 0.25rem);
  display: flex;
  flex-direction: column;
  gap: 1px;
  width: max-content;
  max-width: 10.5rem;
  padding: 8px 12px;
  background: var(--color-surface);
  border-radius: var(--radius-md);
  box-shadow: 0 8px 20px rgba(9, 38, 102, 0.18);
}

.home__hero-bubble::after {
  content: '';
  position: absolute;
  right: 2.7rem;
  bottom: -5px;
  width: 10px;
  height: 10px;
  background: var(--color-surface);
  border-radius: 1px;
  transform: rotate(45deg);
}

.home__hero-bubble-title {
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--color-primary-strong);
  line-height: 1.35;
}

.home__hero-bubble-text {
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
  line-height: 1.4;
  white-space: nowrap;
}

@media (max-width: 900px) {
  .home__hero-ip-wrap {
    width: 9.5rem;
  }
}

@media (max-width: 760px) {
  .home__hero {
    flex-direction: column;
    align-items: flex-start;
    min-height: 0;
    padding: 1.25rem 1.25rem 1.5rem;
  }

  .home__hero-head {
    position: static;
    margin-bottom: 1.75rem;
    padding: 0.85rem 1.25rem 0.85rem 0.9rem;
    transform: none;
  }

  .home__hero-head::before {
    opacity: 0.85;
    inset: -1rem -1.6rem -1rem -1.4rem;
  }

  .home__hero-head::after {
    -webkit-mask-image: linear-gradient(90deg, #000 62%, rgba(0, 0, 0, 0) 100%);
    mask-image: linear-gradient(90deg, #000 62%, rgba(0, 0, 0, 0) 100%);
  }

  .home__greeting {
    font-size: 1.25rem;
  }

  .home__slogan {
    margin: 0;
    padding-left: 0;
  }

  .home__slogan-main {
    font-size: 2.25rem;
  }

  .home__slogan-sub {
    margin-left: 3rem;
    font-size: 1rem;
  }

  .home__hero-ip-wrap {
    display: none;
  }

  .home__hero-art {
    display: none;
  }
}

/* === 未完成会议：可直接续开 === */
.home__resume-list {
  display: flex;
  flex-direction: column;
}

.home__resume-item {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 6.5rem minmax(0, 1.35fr);
  align-items: center;
  gap: 0.6rem;
  width: 100%;
  padding: 0.55rem 0.4rem;
  color: inherit;
  font: inherit;
  text-align: left;
  background: transparent;
  border: 0;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.home__resume-item:hover {
  background: var(--color-surface-muted);
}

.home__resume-item:hover .home__resume-name {
  color: var(--color-primary-strong);
}

.home__resume-item:focus-visible {
  outline: none;
  background: var(--color-primary-soft);
  box-shadow: var(--focus-ring);
}

.home__resume-dot {
  flex: 0 0 auto;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-primary);
}

.home__resume-main {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}

.home__resume-name {
  overflow: hidden;
  color: var(--color-foreground);
  font-size: var(--text-base);
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color var(--transition-fast);
}

.home__resume-meta {
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
  text-align: center;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.home__resume-go {
  display: inline-flex;
  align-items: center;
  justify-self: end;
  gap: 1px;
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
}

.home__resume-item:hover .home__resume-go {
  color: var(--color-primary);
}

/* === 列表背景：三块列表共用一张卡片面，弱化单卡感 === */
.home__panels {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  padding: 0.75rem 1.15rem 1.15rem;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl);
  box-shadow: 0 1px 2px rgba(15, 35, 70, 0.03);
}

/* === 区块通用 === */
.home__section {
  position: relative;
  isolation: isolate;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding-bottom: 3.85rem;
  scroll-margin-top: 5rem;
}

/* 列表右下角的水印：与会议办公相关的淡灰装饰，不参与交互 */
.home__watermark {
  position: absolute;
  right: 0.4rem;
  bottom: 0.35rem;
  z-index: 0;
  pointer-events: none;
  user-select: none;
}

.home__watermark--ip {
  right: 0.5rem;
  bottom: -1px;
  width: 8.75rem;
  filter: grayscale(1);
  opacity: 0.36;
}

.home__watermark--brand {
  bottom: 1.15rem;
  font-family: var(--font-display);
  font-size: 1.5rem;
  font-weight: 600;
  letter-spacing: 0.12em;
  color: var(--color-muted-foreground);
  opacity: 0.45;
}

.home__watermark--slogan {
  right: 0.5rem;
  bottom: 1.1rem;
  font-family: var(--font-slogan);
  font-size: 1.375rem;
  letter-spacing: 0.18em;
  color: var(--color-muted-foreground);
  opacity: 0.4;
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
  font-size: 0.9375rem;
  font-weight: 620;
  letter-spacing: -0.01em;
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
  grid-template-columns: minmax(0, 1fr) 6.5rem minmax(0, 1.35fr);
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

.home__meeting-main {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-width: 0;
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
  font-size: var(--text-xs);
  color: var(--color-subtle-foreground);
  font-variant-numeric: tabular-nums;
  text-align: center;
  white-space: nowrap;
}

.home__meeting-tail {
  display: inline-flex;
  align-items: center;
  justify-self: end;
  gap: 0.5rem;
  min-width: 0;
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
  grid-template-columns: minmax(0, 1fr) 6.5rem minmax(0, 1.35fr);
  align-items: center;
  gap: 0.6rem;
  padding: 0.5rem 0.4rem;
  border-radius: var(--radius-sm);
  cursor: default;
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

.home__task-main {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-width: 0;
}

.home__task-check-wrap {
  position: relative;
  flex: 0 0 auto;
  display: inline-flex;
  width: 1.1rem;
  height: 1.1rem;
  cursor: pointer;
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
  font-size: var(--text-base);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color var(--transition-fast);
}

.home__task-title--done {
  color: var(--color-muted-foreground);
  text-decoration: line-through;
}

/* 进行中：一枚极轻的状态标记，不抢标题 */
.home__task-tag {
  flex: 0 0 auto;
  padding: 0 0.35rem;
  color: var(--color-primary-strong);
  font-size: 0.6875rem;
  font-weight: 600;
  line-height: 1.5;
  background: var(--color-primary-soft);
  border-radius: var(--radius-sm);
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

@media (max-width: 640px) {
  .home__meeting {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .home__meeting-time,
  .home__meeting-arrow {
    display: none;
  }

  .home__task {
    grid-template-columns: minmax(0, 1fr);
  }

  .home__task-due {
    display: none;
  }

  .home__resume-item {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .home__resume-meta {
    display: none;
  }

  .home__watermark--ip {
    width: 5.5rem;
  }

  .home__panels {
    padding: 0.6rem 0.85rem 0.85rem;
  }
}
</style>
