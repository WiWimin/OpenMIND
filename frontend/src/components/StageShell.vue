<template>
  <section class="stage-shell">
    <div class="stage-shell__card">
      <div class="stage-shell__head">
        <div class="stage-shell__intro">
          <h1 class="stage-shell__title">{{ title }}</h1>
          <p v-if="description" class="stage-shell__description">{{ description }}</p>
        </div>

        <div class="stage-shell__meeting">
          <label class="stage-bar__select">
            <span class="stage-bar__sr">选择会议</span>
            <select
              :value="meetingId"
              :disabled="meetingsLoading || meetings.length === 0"
              :title="meeting ? `当前会议：${meeting.title}` : '选择一场会议'"
              @change="onSelect"
            >
              <option v-if="meetings.length === 0" value="">暂无会议</option>
              <option v-for="item in meetings" :key="item.meeting_id" :value="item.meeting_id">
                {{ item.title }}（{{ statusLabel(item.status) }}）
              </option>
            </select>
          </label>
          <button type="button" class="stage-bar__create" @click="openCreate">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" aria-hidden="true">
              <path
                d="M12 5.5v13M5.5 12h13"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
              />
            </svg>
            新建会议
          </button>
          <slot name="actions" />
        </div>
      </div>

    </div>

    <ErrorMessage v-if="error" :error="error" retryable @retry="loadMeeting" />

    <div class="stage-shell__body" :aria-busy="loading">
      <LoadingSpinner v-if="loading" class="stage-shell__state" />

      <EmptyState
        v-else-if="!meeting"
        title="先选择一场会议"
      >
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
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import * as meetingsApi from '@/api/meetings'
import AppButton from '@/components/AppButton.vue'
import CreateMeetingDialog from '@/components/CreateMeetingDialog.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import type { Meeting, MeetingStatus } from '@/types/meeting'
import { meetingStatusMeta } from '@/utils/statusLabels'

type StageKey = 'preprocess' | 'asr' | 'minutes'

defineProps<{
  stage: StageKey
  title: string
  description?: string
}>()

const route = useRoute()
const router = useRouter()

const meetings = ref<Meeting[]>([])
const meetingsLoading = ref(false)
const meetingId = ref(String(route.query.meetingId ?? ''))
const meeting = ref<Meeting | null>(null)
const loading = ref(false)
const error = ref<unknown>(null)
const createDialog = ref<InstanceType<typeof CreateMeetingDialog> | null>(null)

function statusLabel(status: MeetingStatus): string {
  return meetingStatusMeta[status]?.label ?? status
}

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

function onSelect(event: Event): void {
  const target = event.target as HTMLSelectElement
  if (target.value) {
    select(target.value)
  }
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

/* 页头卡片：左侧阶段标题，右侧当前会议选择与新建入口 */
.stage-shell__card {
  flex: 0 0 auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-4) var(--space-5);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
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

.stage-shell__head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-3);
}

.stage-shell__intro {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.stage-shell__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: 1.3125rem;
  font-weight: 700;
  letter-spacing: -0.01em;
}

.stage-shell__description {
  margin: 0;
  color: var(--color-muted-foreground);
  font-size: 0.8125rem;
  line-height: 1.6;
}

.stage-shell__meeting {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}

.stage-bar__select {
  position: relative;
  display: inline-flex;
}

.stage-bar__sr {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.stage-bar__select select {
  max-width: 15rem;
  min-height: 2rem;
  padding: 0 1.75rem 0 var(--space-2);
  color: var(--color-foreground);
  font: inherit;
  font-size: 0.8125rem;
  font-weight: 550;
  background: var(--color-surface-strong);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
}

.stage-bar__select select:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: var(--focus-ring);
}

.stage-bar__create {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 2rem;
  padding: 0 var(--space-2);
  color: var(--color-primary-strong);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.stage-bar__create:hover {
  background: var(--color-primary-soft);
}

.stage-shell__state {
  display: flex;
  justify-content: center;
  padding: var(--space-6);
}

@media (max-width: 900px) {
  .stage-shell__card {
    padding: var(--space-3) var(--space-3);
  }
}
</style>
