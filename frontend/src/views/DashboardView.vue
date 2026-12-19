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
        <h1 class="home__greeting">{{ greeting }}，{{ userName }}</h1>
        <p class="home__summary" :aria-busy="statsLoading">
          已安排 <strong>{{ stats.scheduled }}</strong> 场会议 ·
          <strong>{{ stats.todo }}</strong> 项待办任务
        </p>
        <!-- Agent 口吻的状态行：让首屏有"有人在替你工作"的存在感 -->
        <p class="home__agent-line">
          <span class="home__agent-dot" aria-hidden="true" />
          {{ agentLine }}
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
          <h2 class="home__section-title">
            <span class="app-icon-chip"><NavIcon name="clock" :size="14" /></span>
            下一场会议
          </h2>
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
            <span class="home__resume-when">
              <span class="home__resume-clock">{{ formatTime(meeting.meeting_time) }}</span>
              <span
                class="home__resume-until"
                :class="{ 'home__resume-until--soon': startsSoon(meeting.meeting_time) }"
              >
                {{ countdownLabel(meeting.meeting_time) }}
              </span>
            </span>
            <span class="home__resume-go">
              继续
              <NavIcon name="chevron" :size="13" />
            </span>
          </button>
        </div>
      </section>

      <!-- 我的会议：全部会议（含已归档）按最近更新排序 -->
      <section id="my-meetings" class="home__section">
        <header class="home__section-head">
          <h2 class="home__section-title">
            <span class="app-icon-chip"><NavIcon name="video" :size="14" /></span>
            我的会议
          </h2>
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
            :class="{ 'home__meeting--focus': meeting.meeting_id === focusMeetingId }"
            @click="openDetail(meeting.meeting_id)"
          >
            <span class="home__meeting-main">
              <span class="home__meeting-icon" aria-hidden="true">
                <NavIcon name="video" :size="14" />
              </span>
              <span class="home__meeting-title">{{ meeting.title }}</span>
            </span>
            <!-- 首场会议已在上面放大过一次，这里不再重复时间，只留一句指路 -->
            <span v-if="meeting.meeting_id === focusMeetingId" class="home__meeting-echo">
              已在上方聚焦
            </span>
            <span v-else class="home__meeting-time">{{ formatMeetingTime(meeting.meeting_time) }}</span>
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
      </section>

      <!-- 待办任务（上下堆叠） -->
      <section id="todo-tasks" class="home__section">
        <header class="home__section-head">
          <h2 class="home__section-title">
            <span class="app-icon-chip"><NavIcon name="tasks" :size="14" /></span>
            待办任务
          </h2>
          <RouterLink class="home__section-link" :to="{ name: ROUTE_NAMES.tasks }">
            查看全部
            <NavIcon name="chevron" :size="14" />
          </RouterLink>
        </header>

        <LoadingSpinner v-if="tasksLoading && tasks.length === 0" class="home__state" />

        <ErrorMessage v-else-if="tasksError" :error="tasksError" retryable @retry="loadTasks" />

        <EmptyState
          v-else-if="tasks.length === 0"
          title="暂无待办任务"
          description="确认会议纪要中的行动项并转为任务后，会出现在这里。"
        >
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
      </section>

      <!-- 面板角标：本站的「信笺落款」，全站唯一的品牌落款位 -->
      <div class="home__letterhead" aria-hidden="true">
        <span class="home__letterhead-rule" />
        <span class="home__letterhead-brand">OpenMIND</span>
        <span class="home__letterhead-dot" />
        <span class="home__letterhead-slogan">专注高效</span>
      </div>
    </div>

    <CreateMeetingDialog ref="createDialog" />
  </section>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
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
import {
  formatRelativeDate,
  formatRelativeDateTime,
  formatTime,
  isOverdueByDueDate,
} from '@/utils/datetime'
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

/**
 * Agent 状态行：只陈述"我已经替你做完的事"和"还等你拍板的事"，
 * 用可控的真实数字，不写寒暄、不加感叹号。
 */
const agentLine = computed(() => {
  const withMinutes = store.items.filter((meeting) => meeting.has_minutes).length
  const pending = tasks.value.length
  if (withMinutes === 0 && pending === 0) {
    return 'Agent 待命：新建一场会议，我从记录开始接手'
  }
  const parts: string[] = []
  if (withMinutes > 0) parts.push(`已整理 ${withMinutes} 份纪要`)
  if (pending > 0) parts.push(`${pending} 项待办待你确认`)
  return `Agent ${parts.join(' · ')}`
})

/** 会议时间与截止日期统一用 utils/datetime 的人话格式，避免各页面写法不一致 */
function formatMeetingTime(value: string | null): string {
  return value ? formatRelativeDateTime(value, { placeholder: '未安排时间' }) : '未安排时间'
}

function formatDueDate(value: string): string {
  return formatRelativeDate(value, { placeholder: value })
}

/* 首场会议是首屏焦点：显示具体时刻 +「还有多久」，每分钟自己走一格 */
const focusMeetingId = computed(() => upcomingMeetings.value[0]?.meeting_id ?? '')

const nowTick = ref(Date.now())
let tickTimer: number | undefined

function minutesUntil(value: string | null): number {
  if (!value) return Number.NaN
  return Math.round((new Date(value).getTime() - nowTick.value) / 60000)
}

function startsSoon(value: string | null): boolean {
  const minutes = minutesUntil(value)
  return minutes > 0 && minutes <= 60
}

function countdownLabel(value: string | null): string {
  const minutes = minutesUntil(value)
  if (Number.isNaN(minutes)) return ''
  if (minutes <= 0) return '即将开始'
  if (minutes < 60) return `${minutes} 分钟后`
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return rest === 0 ? `${hours} 小时后` : `${hours} 小时 ${rest} 分后`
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
  if (checkedIds.value.has(task.task_id)) {
    return false
  }
  return isOverdueByDueDate(task.due_date)
}

function openCreate(): void {
  createDialog.value?.open()
}

/** 首屏主动作：有下一场会就进工作台，没有才新建——避免和顶栏的「新建会议」重复 */
function openDetail(meetingId: string): void {
  // 点击会议直达工作台（资料预处理），不再经过文件列表页
  void router.push({ name: ROUTE_NAMES.preprocess, query: { meetingId } })
}

onMounted(() => {
  void loadStats()
  void loadTasks()
  void store.fetchList()
  scrollToHashSection()
  tickTimer = window.setInterval(() => {
    nowTick.value = Date.now()
  }, 30000)
})

onBeforeUnmount(() => {
  if (tickTimer !== undefined) {
    window.clearInterval(tickTimer)
    tickTimer = undefined
  }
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
  justify-content: flex-start;
  min-height: 13.5rem;
  /* 左侧留出问候栏的独立轨道，主张不再被长用户名 / 长句压到 */
  padding: 1.5rem 1.75rem 1.75rem 23rem;
  background:
    /* 一条贯穿全幅的桌沿细线：问候、主张、IP 都站在同一条面上 */
    linear-gradient(
        180deg,
        rgba(255, 255, 255, 0) calc(100% - 0.62rem),
        rgba(255, 255, 255, 0.22) calc(100% - 0.62rem),
        rgba(255, 255, 255, 0.22) calc(100% - 0.62rem + 1px),
        rgba(255, 255, 255, 0) calc(100% - 0.62rem + 1px)
      )
      no-repeat,
    linear-gradient(
        102deg,
        #12348f 0%,
        #1f56cf 30%,
        #3f7cf3 64%,
        #7aa8fc 100%
      );
  border-radius: var(--radius-xl);
  box-shadow:
    0 26px 58px -34px rgba(21, 94, 239, 0.55),
    inset 0 0 0 1px rgba(255, 255, 255, 0.16);
}

/* Hero 的质感交给横幅图本身，这里不再叠纹理层 */

/* 一条横向的柔光带：从左端问候一直铺到右端 IP，把三处串在同一层空气里 */
.home__hero::before {
  content: '';
  position: absolute;
  inset: 16% 0 20% 0;
  pointer-events: none;
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0.14) 0%,
    rgba(255, 255, 255, 0.07) 34%,
    rgba(255, 255, 255, 0.1) 60%,
    rgba(255, 255, 255, 0.18) 84%,
    rgba(255, 255, 255, 0.24) 100%
  );
  filter: blur(24px);
}

/* 整块横幅：一条底托 + 一层斜光，让左右中三处落在同一张“会议桌”上 */
.home__hero::after {
  content: '';
  position: absolute;
  inset: auto 0 0 0;
  height: 46%;
  pointer-events: none;
  background: linear-gradient(180deg, rgba(9, 38, 102, 0) 0%, rgba(9, 38, 102, 0.12) 100%);
  box-shadow: inset 0 -1px 0 rgba(255, 255, 255, 0.12);
}

/* 圆桌环形：圆心压住 IP，一圈圈向左淡出，弧线正好穿过中段留白 */
.home__hero-art {
  position: absolute;
  top: 50%;
  right: -17.75rem;
  width: 52rem;
  height: 52rem;
  transform: translateY(-50%);
  pointer-events: none;
  background: radial-gradient(closest-side, rgba(255, 255, 255, 0.32), rgba(255, 255, 255, 0) 72%);
}

.home__hero-art svg {
  display: block;
  width: 100%;
  height: 100%;
}

/* 顶部信息：直接压在渐变上，用一条竖线起头，不再做成独立卡片 */
.home__hero-head {
  position: absolute;
  top: 50%;
  left: 1.75rem;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  /* 固定在左侧轨道内，超长用户名 / 长句只在自身内部收束，不侵占主张 */
  max-width: 20rem;
  padding: 0.35rem 0 0.35rem 1rem;
  border-left: 1px solid rgba(255, 255, 255, 0.42);
  transform: translateY(-50%);
}

/* 竖线向下淡出，牵着问候落到桌沿线 */
.home__hero-head::after {
  content: '';
  position: absolute;
  left: -1px;
  top: calc(100% + 0.2rem);
  width: 1px;
  height: 2.4rem;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.4), rgba(255, 255, 255, 0));
  pointer-events: none;
}
.home__greeting {
  margin: 0;
  max-width: 100%;
  overflow: hidden;
  font-size: 1.5rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  text-overflow: ellipsis;
  white-space: nowrap;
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

/* Agent 状态行：一点呼吸光 + 一句陈述句，不额外加底色 */
.home__agent-line {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0.15rem 0 0;
  color: rgba(255, 255, 255, 0.74);
  font-size: 0.75rem;
  line-height: 1.5;
  letter-spacing: 0.02em;
}

.home__agent-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #b9f2d8;
  box-shadow: 0 0 0 3px rgba(185, 242, 216, 0.18);
  animation: home-agent-pulse 2.8s ease-in-out infinite;
}

@keyframes home-agent-pulse {
  0%,
  100% {
    opacity: 0.55;
    transform: scale(0.9);
  }
  50% {
    opacity: 1;
    transform: scale(1);
  }
}

/* 主张：两行细瘦字，上一行靠左、下一行右移，形成错落 */
.home__slogan {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.15rem;
  margin: 0;
}

/* 主张背后一层内光，接住左右两处，避免中段空掉 */
.home__slogan::before {
  content: '';
  position: absolute;
  z-index: -1;
  inset: -2.2rem -3rem -2rem -2.4rem;
  background: radial-gradient(58% 66% at 42% 50%, rgba(255, 255, 255, 0.2), rgba(255, 255, 255, 0) 72%);
  filter: blur(16px);
  pointer-events: none;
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
  margin-left: 0.15rem;
  font-family: var(--font-slogan);
  font-size: 1.0625rem;
  line-height: 1.4;
  letter-spacing: 0.4em;
  text-indent: 0.4em;
  color: rgba(255, 255, 255, 0.9);
}

/* IP 形象：贴住横幅底边，头顶为对话气泡 */
.home__hero-ip-wrap {
  position: absolute;
  right: 2.75rem;
  bottom: 0;
  z-index: 1;
  width: 11rem;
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

@media (max-width: 1180px) {
  .home__hero {
    padding-left: 18rem;
  }

  .home__hero-head {
    max-width: 15.5rem;
  }

  .home__slogan-main {
    font-size: 2.5rem;
  }

  .home__hero-art {
    right: -11.75rem;
    width: 40rem;
    height: 40rem;
  }

  .home__hero-ip-wrap {
    width: 9.5rem;
  }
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
    max-width: none;
    margin-bottom: 1.75rem;
    padding: 0.2rem 0 0.2rem 0.9rem;
    transform: none;
  }

  .home__hero-head::after {
    display: none;
  }

  .home__greeting {
    font-size: 1.25rem;
  }

  .home__slogan {
    margin: 0;
  }

  .home__slogan-main {
    font-size: 2.25rem;
  }

  .home__slogan-sub {
    margin-left: 0;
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
  position: relative;
  display: grid;
  /* 宽屏下时间/状态贴右列，标题独享剩余宽度，避免中间出现大段空档 */
  grid-template-columns: minmax(0, 1fr) 12rem auto;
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

/* 可点击的行：悬停时左缘亮起一道 2px 竖条，提示"这里是入口" */
.home__resume-item::before,
.home__meeting::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 0.05rem;
  width: 2px;
  height: 0.95rem;
  border-radius: 2px;
  background: var(--color-primary);
  opacity: 0;
  transform: translateY(-50%);
  transition: opacity var(--transition-fast);
  pointer-events: none;
}

.home__resume-item:hover::before,
.home__resume-item:focus-visible::before,
.home__meeting:hover::before,
.home__meeting:focus-visible::before {
  opacity: 0.85;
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
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: radial-gradient(circle at 34% 30%, #7aa8fc, #155eef 78%);
  box-shadow: 0 0 0 3px rgba(21, 94, 239, 0.1);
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

/* 首场会议的时刻做首屏焦点：大字时刻 + 小字「还有多久」 */
.home__resume-when {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
  line-height: 1.15;
}

.home__resume-clock {
  font-family: var(--font-display);
  font-size: 1.0625rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.01em;
  color: var(--color-foreground);
}

.home__resume-until {
  font-size: 0.6875rem;
  letter-spacing: 0.02em;
  color: var(--color-subtle-foreground);
  white-space: nowrap;
}

.home__resume-until--soon {
  color: var(--color-primary-strong);
  font-weight: 600;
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
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  padding: 0.85rem 1.25rem 1.25rem;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(213, 220, 232, 0.85);
  border-radius: var(--radius-xl);
  box-shadow:
    0 1px 2px rgba(15, 35, 70, 0.03),
    0 24px 48px -42px rgba(18, 42, 88, 0.38);
}

/* === 区块通用 === */
.home__section {
  position: relative;
  isolation: isolate;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding-bottom: 1.35rem;
  scroll-margin-top: 5rem;
}

/* 面板右下角的信笺落款：细线 + 品牌 + 主张，全站唯一 */
.home__letterhead {
  position: absolute;
  right: 1.35rem;
  bottom: 0.95rem;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  pointer-events: none;
  user-select: none;
}

.home__letterhead-rule {
  width: 2.1rem;
  height: 1px;
  background: linear-gradient(90deg, rgba(20, 32, 47, 0), rgba(20, 32, 47, 0.24));
}

.home__letterhead-brand {
  font-family: var(--font-display);
  font-size: 0.625rem;
  font-weight: 500;
  letter-spacing: 0.34em;
  text-transform: uppercase;
  color: rgba(20, 32, 47, 0.28);
}

.home__letterhead-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: rgba(21, 94, 239, 0.4);
}

.home__letterhead-slogan {
  font-family: var(--font-slogan);
  font-size: 0.75rem;
  letter-spacing: 0.18em;
  color: rgba(20, 32, 47, 0.2);
}

/* 右下角的同心弧：以纸角为圆心，被纸边裁掉，像信笺的角标 */
.home__panels::after {
  content: '';
  position: absolute;
  right: -1.2rem;
  bottom: -1.2rem;
  z-index: 0;
  width: 15rem;
  height: 15rem;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='240' height='240' fill='none'%3E%3Cg stroke='%232f6bf2' stroke-width='1'%3E%3Ccircle cx='240' cy='240' r='58' stroke-opacity='0.13'/%3E%3Ccircle cx='240' cy='240' r='104' stroke-opacity='0.08'/%3E%3C/g%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-size: 100% 100%;
  pointer-events: none;
}

.home__section-head {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding-bottom: 0.55rem;
  margin-bottom: 0.35rem;
}

/* 一条从左实到右虚的细线，比整条实线更轻 */
.home__section-head::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  height: 1px;
  background: linear-gradient(90deg, var(--color-border) 0%, var(--color-border) 52%, rgba(231, 235, 241, 0) 100%);
}

.home__section-title {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0;
  font-size: 0.875rem;
  font-weight: 600;
  letter-spacing: 0.01em;
  color: var(--color-foreground);
}

.home__section-title :deep(svg) {
  flex: 0 0 auto;
}

.home__section-link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--color-subtle-foreground);
  font-family: var(--font-display);
  font-size: 0.6875rem;
  font-weight: 500;
  letter-spacing: 0.08em;
  text-decoration: none;
  transition: color var(--transition-fast);
}

.home__section-link:hover {
  color: var(--color-primary-strong);
  text-decoration: none;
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
  position: relative;
  display: grid;
  /* 宽屏下时间/状态贴右列，标题独享剩余宽度，避免中间出现大段空档 */
  grid-template-columns: minmax(0, 1fr) 12rem auto;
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
  width: 1.5rem;
  height: 1.5rem;
  color: var(--color-subtle-foreground);
  border-radius: 0.45rem;
  box-shadow: inset 0 0 0 1px rgba(20, 32, 47, 0.09);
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
  text-align: right;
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

/* 首场会议在列表里不再复述一遍自己：让位、变淡，只留一句指路 */
.home__meeting--focus .home__meeting-title {
  font-weight: 500;
  color: var(--color-subtle-foreground);
}

.home__meeting--focus .home__meeting-icon {
  opacity: 0.6;
}

.home__meeting-echo {
  font-size: 0.6875rem;
  letter-spacing: 0.02em;
  color: var(--color-subtle-foreground);
  opacity: 0.72;
  text-align: right;
  white-space: nowrap;
}

.home__meeting--focus:hover .home__meeting-title,
.home__meeting--focus:focus-visible .home__meeting-title {
  color: var(--color-primary-strong);
}

/* 行与行之间只留一根发丝线，靠留白分组而不是靠盒子 */
.home__meeting + .home__meeting,
.home__task + .home__task {
  box-shadow: 0 -1px 0 rgba(20, 32, 47, 0.08);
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
  /* 宽屏下时间/状态贴右列，标题独享剩余宽度，避免中间出现大段空档 */
  grid-template-columns: minmax(0, 1fr) 12rem auto;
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
  justify-content: flex-end;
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

  .home__section-orn {
    width: 4.5rem;
    height: 4.5rem;
  }

  .home__letterhead-slogan {
    display: none;
  }

  .home__panels {
    padding: 0.6rem 0.85rem 0.85rem;
  }
}
</style>
