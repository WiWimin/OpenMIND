<template>
  <section class="stage-shell">
    <!-- 当前会议：始终显示在页面最上方，避免进入流程后不知道在操作哪场会议 -->
    <div v-if="meeting" class="stage-shell__context">
      <span class="stage-shell__context-label">当前会议</span>
      <RouterLink
        class="stage-shell__context-title"
        :to="{ name: ROUTE_NAMES.meetings, query: { meeting: meeting.meeting_id } }"
        :title="meeting.title"
      >
        {{ meeting.title }}
      </RouterLink>
      <StatusBadge
        class="stage-shell__context-badge"
        :label="meetingStatusMeta[meeting.status].label"
        :tone="meetingStatusMeta[meeting.status].tone"
      />
      <span v-if="meeting.status === 'archived'" class="stage-shell__context-hint">
        已归档会议为只读，不能导入资料或编辑
      </span>

      <!-- 上一步 / 下一步：三步流程在同一场会议上前后走，不再靠侧栏猜顺序 -->
      <nav class="stage-shell__steps" aria-label="流程步骤">
        <RouterLink
          v-if="prevStep"
          class="stage-shell__step"
          :to="stepTarget(prevStep)"
          :title="`上一步：${prevStep.label}`"
        >
          <NavIcon
            name="chevron"
            :size="13"
            class="stage-shell__step-icon stage-shell__step-icon--prev"
          />
          {{ prevStep.label }}
        </RouterLink>
        <span v-if="prevStep && nextStep" class="stage-shell__step-sep" aria-hidden="true">/</span>
        <RouterLink
          v-if="nextStep"
          class="stage-shell__step"
          :to="stepTarget(nextStep)"
          :title="`下一步：${nextStep.label}`"
        >
          {{ nextStep.label }}
          <NavIcon name="chevron" :size="13" class="stage-shell__step-icon" />
        </RouterLink>
      </nav>
    </div>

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
import NavIcon from '@/components/NavIcon.vue'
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
const prevStep = computed(() => (currentIndex.value > 0 ? STEPS[currentIndex.value - 1] : null))
const nextStep = computed(() => {
  const next = STEPS[currentIndex.value + 1]
  return next ?? null
})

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

/** 步骤跳转：始终带上当前会议，避免换步骤时被换成另一场会议 */
function stepTarget(step: { route: string }): RouteLocationRaw {
  return { name: step.route, query: meetingId.value ? { meetingId: meetingId.value } : {} }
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

.stage-shell__context-title {
  max-width: 32rem;
  overflow: hidden;
  color: var(--color-foreground);
  font-size: var(--text-base);
  font-weight: 620;
  text-decoration: none;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.stage-shell__context-title:hover {
  color: var(--color-primary-strong);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.stage-shell__context-hint {
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
}

/* 流程步骤：靠右的两枚轻链接 */
.stage-shell__steps {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  margin-left: auto;
}

.stage-shell__step {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 0.15rem 0.4rem;
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
  font-weight: 600;
  text-decoration: none;
  border-radius: var(--radius-sm);
  transition:
    color var(--transition-fast),
    background var(--transition-fast);
}

.stage-shell__step:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.stage-shell__step-sep {
  color: var(--color-border-strong);
  font-size: var(--text-xs);
}

.stage-shell__step-icon {
  flex: 0 0 auto;
  opacity: 0.7;
}

.stage-shell__step-icon--prev {
  transform: rotate(180deg);
}

/* 页面级操作行：只在页面提供了 actions 时出现，无卡片、无边框 */
.stage-shell__actions {
  flex: 0 0 auto;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-2);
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
