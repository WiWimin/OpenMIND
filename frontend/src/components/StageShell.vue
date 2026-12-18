<template>
  <section class="stage-shell">
    <!-- 当前会议：始终显示在页面最上方，避免进入流程后不知道在操作哪场会议 -->
    <div v-if="meeting" class="stage-shell__context">
      <!-- 返回：左侧一枚箭头 + 「返回」，随当前步自动指向上一环节 -->
      <button
        v-if="prevTarget"
        type="button"
        class="stage-shell__back"
        :aria-label="`返回：${prevLabel}`"
        @click="goPrev"
      >
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" aria-hidden="true">
          <path
            d="M20 12H5m0 0 5.5-5.5M5 12l5.5 5.5"
            stroke="currentColor"
            stroke-width="1.7"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        <span>返回</span>
      </button>
      <span v-if="prevTarget" class="stage-shell__context-divider" aria-hidden="true" />
      <div class="stage-shell__context-main">
        <span class="stage-shell__context-label">当前会议</span>
        <select
          class="stage-shell__select"
          aria-label="切换会议"
          :value="meetingId"
          @change="onPickMeeting"
        >
          <option v-for="item in meetings" :key="item.meeting_id" :value="item.meeting_id">
            {{ item.title }}
          </option>
        </select>
        <StatusBadge
          class="stage-shell__context-badge"
          :label="meetingStatusMeta[meeting.status].label"
          :tone="meetingStatusMeta[meeting.status].tone"
        />
        <span v-if="meeting.status === 'archived'" class="stage-shell__context-hint">
          已归档会议为只读，不能导入资料或编辑
        </span>
      </div>

      <!-- 三步流程进度条：当前步高亮，已走过的步骤可点回，避免靠侧栏猜顺序 -->
      <nav class="stage-shell__steps" aria-label="流程步骤">
        <template v-for="(step, index) in STEPS" :key="step.key">
          <RouterLink
            class="stage-step"
            :class="{
              'stage-step--active': index === currentIndex,
              'stage-step--done': index < currentIndex,
            }"
            :to="stepTarget(step)"
            :title="step.label"
          >
            <span class="stage-step__index">{{ index + 1 }}</span>
            <span class="stage-step__label">{{ step.label }}</span>
          </RouterLink>
          <span v-if="index < STEPS.length - 1" class="stage-step__sep" aria-hidden="true" />
        </template>
      </nav>
    </div>

    <!-- 流程返回 + 页面级操作：左侧一枚「返回」，右侧留给页面自己的动作 -->
    <div v-if="$slots.actions" class="stage-shell__actions">
      <slot name="actions" />
    </div>

    <ErrorMessage v-if="error" :error="error" retryable @retry="loadMeeting" />

    <div class="stage-shell__body" :aria-busy="loading">
      <LoadingSpinner v-if="loading" class="stage-shell__state" />

      <EmptyState v-else-if="!meeting" title="先选择一场会议">
        <AppButton @click="openCreate">新建会议</AppButton>
      </EmptyState>

      <template v-else>
        <slot :meeting="meeting" :meeting-id="meeting.meeting_id" />
      </template>
    </div>

    <!-- 新建会议窗口 -->
    <CreateMeetingDialog ref="createDialog" />
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import * as meetingsApi from '@/api/meetings'
import AppButton from '@/components/AppButton.vue'
import CreateMeetingDialog from '@/components/CreateMeetingDialog.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { ROUTE_NAMES } from '@/constants/routeNames'
import type { Meeting } from '@/types/meeting'
import { meetingStatusMeta } from '@/utils/statusLabels'

type StageKey = 'preprocess' | 'asr' | 'minutes'

const props = defineProps<{
  stage: StageKey
  title: string
  description?: string
}>()

/** 流程步骤顺序：资料预处理 → 录音转写 → 会后处理 */
const STEPS: { key: StageKey; label: string; route: string }[] = [
  { key: 'preprocess', label: '资料预处理', route: ROUTE_NAMES.preprocess },
  { key: 'asr', label: '录音转写', route: ROUTE_NAMES.asr },
  { key: 'minutes', label: '会后处理', route: ROUTE_NAMES.minutesGenerate },
]

const currentIndex = computed(() => STEPS.findIndex((step) => step.key === props.stage))

const route = useRoute()
const router = useRouter()

const meetings = ref<Meeting[]>([])
const meetingsLoading = ref(false)
const meetingId = ref(String(route.query.meetingId ?? ''))
const meeting = ref<Meeting | null>(null)
const loading = ref(false)
const error = ref<unknown>(null)
const createDialog = ref<InstanceType<typeof CreateMeetingDialog> | null>(null)

function syncQuery(): void {
  const current = String(route.query.meetingId ?? '')
  if (current === meetingId.value) {
    return
  }
  const query = { ...route.query }
  if (meetingId.value) {
    query.meetingId = meetingId.value
  } else {
    delete query.meetingId
  }
  void router.replace({ query })
}

async function loadMeeting(): Promise<void> {
  if (!meetingId.value) {
    meeting.value = null
    return
  }
  loading.value = true
  error.value = null
  try {
    meeting.value = await meetingsApi.getMeeting(meetingId.value)
  } catch (caught) {
    meeting.value = null
    error.value = caught
  } finally {
    loading.value = false
  }
}

async function loadMeetings(): Promise<void> {
  meetingsLoading.value = true
  try {
    const result = await meetingsApi.listMeetings({ page: 1, page_size: 50 })
    meetings.value = result.items
    if (!meetingId.value && result.items.length > 0) {
      const preferred = result.items.find((item) => item.status === 'scheduled') ?? result.items[0]
      select(preferred.meeting_id)
    }
  } catch {
    meetings.value = []
  } finally {
    meetingsLoading.value = false
  }
}

function select(id: string): void {
  meetingId.value = id
  syncQuery()
  void loadMeeting()
}

/** 顶部会议下拉切换：选择后保持在当前流程步骤 */
function onPickMeeting(event: Event): void {
  const id = (event.target as HTMLSelectElement).value
  if (id && id !== meetingId.value) {
    select(id)
  }
}

/** 步骤跳转：始终带上当前会议，避免换步骤时被换成另一场会议 */
function stepTarget(step: { route: string }): RouteLocationRaw {
  return { name: step.route, query: meetingId.value ? { meetingId: meetingId.value } : {} }
}

/**
 * 返回的目标：第一步之前是「会议管理」，之后各步回退到上一环节。
 * 会议管理不隐藏侧栏之外的上下文，直接带列表页，不带 meetingId。
 */
const prevTarget = computed<{ name: string; label: string; query?: Record<string, string> } | null>(() => {
  if (currentIndex.value < 0) {
    return null
  }
  if (currentIndex.value === 0) {
    return { name: ROUTE_NAMES.meetings, label: '会议管理' }
  }
  const step = STEPS[currentIndex.value - 1]
  return {
    name: step.route,
    label: step.label,
    ...(meetingId.value ? { query: { meetingId: meetingId.value } } : {}),
  }
})

const prevLabel = computed(() => prevTarget.value?.label ?? '')

function goPrev(): void {
  const target = prevTarget.value
  if (!target) {
    return
  }
  void router.push({ name: target.name, ...(target.query ? { query: target.query } : {}) })
}

function openCreate(): void {
  // 新建统一走创建会议窗口（弹窗），创建完成后进入会议流程页
  createDialog.value?.open()
}

watch(
  () => route.query.meetingId,
  (value) => {
    const next = String(value ?? '')
    if (next && next !== meetingId.value) {
      meetingId.value = next
      void loadMeeting()
    }
  },
)

onMounted(() => {
  void loadMeetings()
  if (meetingId.value) {
    void loadMeeting()
  }
})
</script>

<style scoped>
.stage-shell {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  height: 100%;
}

/* 当前会议行：一条轻描淡写的上下文字，不做卡片 */
.stage-shell__context {
  flex: 0 0 auto;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.stage-shell__context-label {
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 600;
  letter-spacing: 0.04em;
}

.stage-shell__context-main {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  min-width: 0;
}

.stage-shell__select {
  max-width: 22rem;
  min-height: 2.1rem;
  padding: 0 var(--space-2);
  color: var(--color-foreground);
  font: inherit;
  font-size: var(--text-base);
  font-weight: 620;
  background: var(--color-surface-strong);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
}

.stage-shell__select:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: var(--focus-ring);
}

.stage-shell__context-badge {
  flex-shrink: 0;
}

.stage-shell__context-hint {
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
}

/* 流程步骤进度条：靠右排列 */
.stage-shell__steps {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  margin-left: auto;
}

.stage-step {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0.25rem 0.5rem;
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
  font-weight: 600;
  text-decoration: none;
  border-radius: var(--radius-sm);
  transition:
    color var(--transition-fast),
    background var(--transition-fast);
}

.stage-step:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.stage-step__index {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.15rem;
  height: 1.15rem;
  border: 1px solid var(--color-border-strong);
  border-radius: 50%;
  font-size: var(--text-xs);
  font-weight: 650;
}

.stage-step--active {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.stage-step--active .stage-step__index {
  color: var(--color-primary-contrast);
  background: var(--color-primary);
  border-color: var(--color-primary);
}

.stage-step--done .stage-step__index {
  color: var(--color-accent-strong);
  border-color: var(--color-accent-border);
  background: var(--color-accent-soft);
}

.stage-step__sep {
  width: 1rem;
  height: 1px;
  background: var(--color-border-strong);
}

/* 页面级操作行：左侧「返回」，右侧页面动作，无卡片、无边框 */
.stage-shell__actions {
  flex: 0 0 auto;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}

.stage-shell__actions-main {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin-left: auto;
}

/* 返回与「当前会议」之间的发丝分隔：只到文字高度，不画满整行 */
.stage-shell__context-divider {
  width: 1px;
  height: 1rem;
  margin: 0 0.15rem 0 0.35rem;
  background: var(--color-border);
}

/* 返回：只有一根箭头和两个字，不做按钮底色 */
.stage-shell__back {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  height: 1.9rem;
  padding: 0 0.5rem 0 0.35rem;
  color: var(--color-muted-foreground);
  font: inherit;
  font-size: var(--text-xs);
  font-weight: 600;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition:
    color var(--transition-fast),
    border-color var(--transition-fast),
    background var(--transition-fast);
}

.stage-shell__back svg {
  transition: transform var(--transition-fast);
}

.stage-shell__back:hover {
  color: var(--color-primary-strong);
  background: var(--color-surface);
  border-color: var(--color-border);
}

.stage-shell__back:hover svg {
  transform: translateX(-2px);
}

.stage-shell__back:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 内容区：撑满剩余高度，内部滚动交给各页面 */
.stage-shell__body {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}

.stage-shell__body > :deep(.stage-shell__state) {
  flex: 1;
}

.stage-shell__body > :deep(.empty-state) {
  flex: 1;
}

.stage-shell__state {
  display: flex;
  justify-content: center;
  padding: var(--space-6);
}
</style>
