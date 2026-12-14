<template>
  <StageShell stage="minutes" title="会后智能处理">
    <template #default="{ meeting }">
      <div class="minutes-page">
        <p v-if="meeting.status === 'archived'" class="minutes-page__notice">
          会议已归档，可以继续提问与查看，新生成的内容不会写回这场会议
        </p>

        <!-- 产出概览：常驻摘要卡，点击直达对应抽屉 -->
        <div v-if="meeting.meeting_id" class="overview">
          <button
            type="button"
            class="overview__tile"
            :disabled="overviewBooting || overview.minutesCount === 0"
            @click="openMinutesDrawer"
          >
            <span class="overview__label">会议纪要</span>
            <span class="overview__value">
              <span v-if="overviewBooting" class="overview__skeleton" aria-hidden="true" />
              <template v-else>{{ minutesSummaryLabel }}</template>
            </span>
          </button>
          <button
            type="button"
            class="overview__tile"
            :disabled="overviewBooting || overview.actionTotal === 0"
            @click="openActionsDrawer"
          >
            <span class="overview__label">行动项</span>
            <span class="overview__value">
              <span v-if="overviewBooting" class="overview__skeleton" aria-hidden="true" />
              <template v-else>
                {{ overview.actionTotal }} 条 · 待确认 {{ overview.actionPending }}
              </template>
            </span>
          </button>
          <div class="overview__tile overview__tile--static">
            <span class="overview__label">待解问题</span>
            <span class="overview__value">
              <span v-if="overviewBooting" class="overview__skeleton" aria-hidden="true" />
              <template v-else>未解决 {{ overview.issueOpen }} 条</template>
            </span>
          </div>
        </div>
        <AgentChat
          ref="chatRef"
          v-model:thinking="thinking"
          class="minutes-page__chat"
          agent-name="纪要萃取，一羽搞定"
          :show-welcome-title="false"
          :mascot-src="mascotUrl"
          mascot-size="8rem"
          :meeting-id="meeting.meeting_id"
          :storage-key="meeting.meeting_id ? `minutes:${meeting.meeting_id}` : ''"
          :on-send="handleSend"
          :on-send-stream="handleSend"
          :on-task="handleAgentTask"
          :backend-session="agentEnabled && !!meeting.meeting_id"
          agent-scene="minutes"
          :agent-options="agentOptions"
          :disabled="!meeting.meeting_id"
          placeholder="生成纪要、整理记录、拆解待办，或检索会议内容…"
          @open-doc="onOpenDoc"
        >
          <!-- 高频任务卡片（欢迎区内） -->
          <template #welcome-extra>
            <div class="task-cards">
              <button
                v-for="task in taskCards"
                :key="task.key"
                type="button"
                class="task-card"
                :disabled="!meeting.meeting_id"
                @click="runTask(task)"
              >
                <span
                  class="task-card__icon"
                  :class="`task-card__icon--${task.tone ?? 'primary'}`"
                  aria-hidden="true"
                  v-html="task.icon"
                />
                <span class="task-card__body">
                  <span class="task-card__title">{{ task.label }}</span>
                  <span class="task-card__desc">{{ task.desc }}</span>
                </span>
              </button>
            </div>
          </template>

          <!-- 输入框内：模式 / 模型 / 模板选择 -->
          <template #composer-extra>
            <ModePicker v-model="chatMode" :disabled="!meeting.meeting_id" />
            <ModelPickerPopover
              :disabled="!meeting.meeting_id"
              :selected="selectedModel"
              @select="onSelectModel"
              @manage="openPanel('model')"
            />
            <TemplatePickerPopover
              :disabled="!meeting.meeting_id"
              :selected="selectedTemplateId"
              :meeting-id="meeting.meeting_id"
              return-to="minutes"
            />
          </template>
        </AgentChat>

        <!-- 点击聊天里的文件卡/清单卡：右侧打开查看与编辑 -->
        <AgentDocDrawer
          :open="drawerOpen"
          :meeting-id="meeting.meeting_id"
          :kind="drawerKind"
          :meta="drawerMeta"
          :readonly="meeting.status === 'archived'"
          @close="closeDrawer"
        />
      </div>
    </template>
  </StageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import * as actionItemsApi from '@/api/actionItems'
import * as chatApi from '@/api/chat'
import * as issuesApi from '@/api/issues'
import * as minutesApi from '@/api/minutes'
import mascotUrl from '@/assets/ip/functionthree.jpeg'
import AgentChat from '@/components/AgentChat.vue'
import AgentDocDrawer from '@/components/AgentDocDrawer.vue'
import ModePicker from '@/components/ModePicker.vue'
import ModelPickerPopover from '@/components/ModelPickerPopover.vue'
import StageShell from '@/components/StageShell.vue'
import TemplatePickerPopover from '@/components/TemplatePickerPopover.vue'
import { useSettingsPanels } from '@/composables/useSettingsPanels'
import { useToast } from '@/composables/useToast'
import { agentEnabled } from '@/config/flags'
import { MINUTES_QUICK_ACTIONS, type QuickActionSpec } from '@/config/quickActions'
import type {
  AgentDocOpenEvent,
  AgentReply,
  AgentSource,
  AgentStreamHandlers,
  AgentTurnOptions,
  MinutesDocMeta,
} from '@/types/agent'
import type { ChatMode, ChatPayload, ChatSource, OrganizeTask } from '@/types/chat'
import type { Minutes } from '@/types/minutes'
import { resolveErrorMessage } from '@/utils/errors'
import { minutesStatusMeta } from '@/utils/statusLabels'

const route = useRoute()
const toast = useToast()
const { openPanel } = useSettingsPanels()

const meetingId = computed(() => String(route.query.meetingId ?? ''))
const chatRef = ref<InstanceType<typeof AgentChat> | null>(null)
const selectedModel = ref('')
const selectedTemplateId = ref('')

// 点击聊天里的文件卡/清单卡 → 右侧文件页（头部卡片 + 文档编辑区）查看与编辑
const drawerOpen = ref(false)
const drawerKind = ref<'minutes' | 'action_items'>('minutes')
const drawerMeta = ref<MinutesDocMeta | undefined>(undefined)

function onOpenDoc(event: AgentDocOpenEvent): void {
  drawerKind.value = event.kind
  drawerMeta.value = event.meta
  drawerOpen.value = true
}

/* ---------- 产出概览：常驻摘要卡（纪要 / 行动项 / 待解问题） ---------- */

interface OverviewSummary {
  minutesCount: number
  minutesVersion: number | null
  minutesStatus: Minutes['status'] | null
  actionTotal: number
  actionPending: number
  issueOpen: number
}

const overviewLoading = ref(false)
/** 是否已成功拉取过一次计数：仅首次加载期间展示骨架，回刷时保留旧数据 */
const overviewLoaded = ref(false)
const overview = ref<OverviewSummary>({
  minutesCount: 0,
  minutesVersion: null,
  minutesStatus: null,
  actionTotal: 0,
  actionPending: 0,
  issueOpen: 0,
})

const minutesSummaryLabel = computed<string>(() => {
  if (overview.value.minutesCount === 0 || !overview.value.minutesStatus) {
    return '未生成'
  }
  const statusLabel = minutesStatusMeta[overview.value.minutesStatus]?.label ?? overview.value.minutesStatus
  return overview.value.minutesVersion ? `v${overview.value.minutesVersion} · ${statusLabel}` : statusLabel
})

/** 首次加载中（尚无任何计数）：概览卡展示骨架，避免首屏误判为「未生成 / 0 条」 */
const overviewBooting = computed(() => overviewLoading.value && !overviewLoaded.value)

/** 拉取本场会议产出物计数，用于主栏常驻摘要卡 */
async function loadOverview(): Promise<void> {
  if (!meetingId.value) {
    return
  }
  overviewLoading.value = true
  try {
    const [minutes, actions, issues] = await Promise.all([
      minutesApi.listMinutes(meetingId.value, { page: 1, page_size: 100 }),
      actionItemsApi.listActionItems(meetingId.value, { page: 1, page_size: 100 }),
      issuesApi.listIssues(meetingId.value, { page: 1, page_size: 100 }),
    ])
    const latest = minutes.items[0] ?? null
    overview.value = {
      minutesCount: minutes.items.length,
      minutesVersion: latest?.version ?? null,
      minutesStatus: latest?.status ?? null,
      actionTotal: actions.items.length,
      actionPending: actions.items.filter((item) => item.status === 'pending_confirmation').length,
      issueOpen: issues.items.filter((item) => item.status === 'open').length,
    }
    overviewLoaded.value = true
  } catch {
    // 概览计数失败不阻塞主流程，摘要卡保持上一次/空态
  } finally {
    overviewLoading.value = false
  }
}

function openMinutesDrawer(): void {
  if (!meetingId.value) {
    return
  }
  drawerKind.value = 'minutes'
  drawerMeta.value = undefined
  drawerOpen.value = true
}

function openActionsDrawer(): void {
  if (!meetingId.value) {
    return
  }
  drawerKind.value = 'action_items'
  drawerMeta.value = undefined
  drawerOpen.value = true
}

/** 关闭抽屉后回刷概览计数，避免摘要卡与抽屉内编辑结果不一致 */
function closeDrawer(): void {
  drawerOpen.value = false
  void loadOverview()
}

watch(meetingId, () => {
  void loadOverview()
})

onMounted(() => {
  void loadOverview()
})

// 支持「模板管理页 → 使用」跳转时通过路由参数预选模板
const routeTemplateId = String(route.query.templateId ?? '')
if (routeTemplateId) {
  selectedTemplateId.value = routeTemplateId
}

const chatMode = ref<ChatMode>('build')
/** 思考过程（推理链）开关：默认开启，可按次关闭（关闭后不请求思考模式） */
const thinking = ref(true)

/** 后端 Agent 单轮执行选项：页面选择随消息透传，后端按意图消费 */
const agentOptions = computed<AgentTurnOptions>(() => ({
  model: selectedModel.value || undefined,
  template_id: selectedTemplateId.value || undefined,
  mode: chatMode.value,
  context_scope: 'current_meeting',
  include_sources: true,
  include_history: true,
  include_action_items: true,
  include_materials: true,
}))

// 高频任务卡来自注册表：minutes/records/tasks/issues/search 各自声明意图与输出形态
const taskCards: QuickActionSpec[] = MINUTES_QUICK_ACTIONS

function onSelectModel(model: string): void {
  selectedModel.value = model
  toast.success(model ? `已选择模型：${model}` : '已恢复默认模型路由')
}

function runTask(card: QuickActionSpec): void {
  // 挂载注册表动作：发送时透传 intent/mode/task，由后端按通道执行
  chatRef.value?.setPendingQuickAction({
    label: card.label,
    prompt: card.prompt,
    intent: card.intent,
    mode: card.mode,
    task: card.task,
    quickTask: card.quickTask,
  })
}

function sourceLabel(source: ChatSource): string {
  if (source.document_name) {
    return source.document_name
  }
  if (source.record_id) {
    return '会议记录'
  }
  if (source.material_id) {
    return '会议资料'
  }
  if (source.meeting_id) {
    return '会议上下文'
  }
  return '来源'
}

function mapSources(sources: ChatSource[]): AgentSource[] {
  return sources.slice(0, 3).map((source) => ({
    label: sourceLabel(source),
    detail: source.excerpt.replace(/\s+/g, ' ').slice(0, 64),
  }))
}

async function askReply(
  text: string,
  signal: AbortSignal,
  withSources: boolean,
  stream?: AgentStreamHandlers,
): Promise<AgentReply> {
  const payload: ChatPayload = {
    question: text,
    context_scope: 'current_meeting',
    include_sources: withSources,
    model: selectedModel.value || undefined,
    mode: chatMode.value,
    thinking: thinking.value,
  }
  // Build 模式走同步（流式端点仅支持 plan，api.md 5.7a）；否则走 SSE 增量
  const result =
    stream && chatMode.value !== 'build'
      ? await chatApi.askMeetingStream(
          meetingId.value,
          payload,
          {
            onMeta: (meta) => stream.onMeta?.(mapSources(meta.sources), meta.trace),
            onDelta: stream.onDelta,
            onReasoning: stream.onReasoning,
          },
          signal,
        )
      : await chatApi.askMeeting(meetingId.value, payload, signal)
  return {
    content: result.answer,
    file: result.file ?? undefined,
    sources: withSources ? mapSources(result.sources) : undefined,
    reasoning: result.reasoning,
    note: result.insufficient_evidence ? '证据不足，回答仅供参考。' : undefined,
  }
}

async function handleAgentTask(
  task: string,
  prompt: string,
  signal: AbortSignal,
): Promise<AgentReply> {
  if (!meetingId.value) {
    throw new Error('请先选择一场会议。')
  }
  try {
    const result = await chatApi.organizeRecords(
      meetingId.value,
      {
        task: task as OrganizeTask,
        model: selectedModel.value || undefined,
        ...(prompt.trim() ? { instruction: prompt.trim().slice(0, 2000) } : {}),
      },
      signal,
    )
    if (result.task === 'summary' && result.structured && !Array.isArray(result.structured)) {
      return { content: '', kind: 'summary', structured: result.structured }
    }
    if (result.task === 'polish' && Array.isArray(result.structured)) {
      return {
        content: '',
        kind: 'polish',
        structured: result.structured,
        note: '请逐条确认修改建议（当前页面仅支持只读预览）。',
      }
    }
    return { content: result.organized_content, note: '整理稿仅作展示，不会覆盖原始记录。' }
  } catch (caught) {
    if (signal.aborted) {
      throw new Error('已取消本次请求。')
    }
    throw new Error(resolveErrorMessage(caught, '处理失败，请稍后重试。'))
  }
}

async function handleSend(
  text: string,
  signal: AbortSignal,
  stream?: AgentStreamHandlers,
): Promise<AgentReply> {
  if (!meetingId.value) {
    throw new Error('请先选择一场会议。')
  }
  try {
    return await askReply(text, signal, true, stream)
  } catch (caught) {
    if (signal.aborted) {
      throw new Error('已取消本次请求。')
    }
    throw new Error(resolveErrorMessage(caught, '处理失败，请稍后重试。'))
  }
}
</script>

<style scoped>
.minutes-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  flex: 1;
  min-height: 0;
}

/* 归档会议只读提示 */
.minutes-page__notice {
  margin: 0;
  padding: 0.6rem 0.9rem;
  border: 1px dashed var(--color-border-strong);
  border-radius: var(--radius-md);
  background: var(--color-surface-muted);
  color: var(--color-muted-foreground);
  font-size: var(--text-sm);
}

/* 产出概览摘要卡 */
.overview {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
}

.overview__tile {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  padding: var(--space-3);
  text-align: left;
  font: inherit;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
}

button.overview__tile:hover:not(:disabled) {
  border-color: var(--color-border-strong);
  background: var(--color-surface-strong);
}

button.overview__tile:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.overview__tile--static {
  cursor: default;
}

.overview__label {
  color: var(--color-muted-foreground);
  font-size: 0.75rem;
}

.overview__value {
  display: flex;
  align-items: center;
  min-height: 1.375rem;
  color: var(--color-foreground);
  font-size: 0.9375rem;
  font-weight: 620;
}

.overview__skeleton {
  display: block;
  width: 55%;
  height: 0.7rem;
  background: linear-gradient(
    90deg,
    var(--color-surface-muted) 0%,
    var(--color-surface-strong) 50%,
    var(--color-surface-muted) 100%
  );
  background-size: 200% 100%;
  border-radius: var(--radius-pill);
  animation: overview-skeleton-shimmer 1.4s ease-in-out infinite;
}

@keyframes overview-skeleton-shimmer {
  from {
    background-position: 160% 0;
  }

  to {
    background-position: -60% 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .overview__skeleton {
    animation: none;
  }
}

/* 对话区占满页头以下空间 */
.minutes-page__chat {
  flex: 1;
  min-height: 0;
}

/* 高频任务卡片：宽屏 5 张一行均分 */
.task-cards {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: var(--space-3);
}

.task-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-2);
  min-height: 6.5rem;
  padding: var(--space-3) var(--space-3) var(--space-4);
  text-align: left;
  font: inherit;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast);
}

.task-card:hover:not(:disabled) {
  border-color: var(--color-border-strong);
  background: var(--color-surface-strong);
}

.task-card:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.task-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  width: 2.1rem;
  height: 2.1rem;
  border-radius: var(--radius-md);
}

.task-card__icon--primary {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.task-card__icon--accent {
  color: var(--color-accent-strong);
  background: var(--color-accent-soft);
}

.task-card__icon--warning {
  color: #b45309;
  background: #fdf3e0;
}

.task-card__icon--violet {
  color: #6d28d9;
  background: #f1ecfd;
}

.task-card__body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.task-card__title {
  color: var(--color-foreground);
  font-size: 0.875rem;
  font-weight: 620;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.task-card__desc {
  color: var(--color-subtle-foreground);
  font-size: 0.75rem;
  line-height: 1.55;
  /* 允许两行，避免窄卡片里被截成半句话 */
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

@media (max-width: 1180px) {
  .task-cards {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .minutes-page {
    height: auto;
  }

  .minutes-page__chat {
    min-height: 34rem;
  }
}

@media (max-width: 860px) {
  .task-cards {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .overview {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .task-cards {
    grid-template-columns: minmax(0, 1fr);
  }

  .overview {
    grid-template-columns: minmax(0, 1fr);
  }

  .minutes-page__chat {
    min-height: 28rem;
  }
}
</style>
