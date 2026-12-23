<template>
  <section class="sync-bar" :class="{ 'sync-bar--muted': !connected }">
    <span class="sync-bar__dot" :class="`sync-bar__dot--${statusTone}`" aria-hidden="true" />

    <div class="sync-bar__text">
      <p class="sync-bar__title">
        <template v-if="!supported">本地文件夹不可用</template>
        <template v-else-if="connected">本地文件夹：{{ ws.directoryName.value || '已授权' }}</template>
        <template v-else-if="ws.status.value === 'needs-permission'">本地文件夹权限已过期</template>
        <template v-else>尚未绑定本地文件夹</template>
      </p>
      <p class="sync-bar__meta">
        <template v-if="!supported">
          需使用 Chrome / Edge 并部署在 localhost 或 HTTPS 下
        </template>
        <template v-else-if="!connected">
          绑定后可扫描本地目录，与会议资料、纪要、记录做增量同步
        </template>
        <template v-else>
          <span v-if="lastSyncLabel">上次同步 {{ lastSyncLabel }}</span>
          <span v-else>还没有同步记录</span>
          <span v-if="ws.pendingActions.value.length" class="sync-bar__tag">
            待确认 {{ ws.pendingActions.value.length }}
          </span>
          <span v-if="ws.conflicts.value.length" class="sync-bar__tag sync-bar__tag--warn">
            冲突 {{ ws.conflicts.value.length }}
          </span>
          <span v-if="readonly" class="sync-bar__tag">会议已归档，仅可拉取</span>
          <span v-if="ws.lastError.value" class="sync-bar__tag sync-bar__tag--warn">
            {{ ws.lastError.value }}
          </span>
        </template>
      </p>
    </div>

    <div class="sync-bar__actions">
      <AppButton
        v-if="!connected"
        size="sm"
        variant="ghost"
        :disabled="!supported || picking"
        @click="openSetup"
      >
        {{ ws.status.value === 'needs-permission' ? '恢复权限' : '绑定本地文件夹' }}
      </AppButton>
      <template v-else>
        <AppButton size="sm" variant="ghost" :loading="picking" @click="openSetup">
          更换文件夹
        </AppButton>
        <AppButton size="sm" :loading="ws.syncing.value" @click="sync">
          {{ ws.syncing.value ? '同步中' : '同步' }}
        </AppButton>
      </template>
    </div>

    <WorkspaceSetupDialog :open="setupOpen" @close="onSetupClosed" />
  </section>

  <section v-if="connected && hasQueue" class="sync-queue">
    <button type="button" class="sync-queue__toggle" @click="showDetails = !showDetails">
      <span class="sync-queue__toggle-text">
        待处理 {{ queueCount }} 项
        <template v-if="pending.length">· 待确认 {{ pending.length }}</template>
        <template v-if="conflictItems.length">· 冲突 {{ conflictItems.length }}</template>
      </span>
      <span class="sync-queue__chevron" :class="{ 'sync-queue__chevron--open': showDetails }" />
    </button>

    <ul v-if="showDetails" class="sync-queue__list">
      <li v-for="action in pending" :key="`p:${action.kind}:${action.relPath}`" class="sync-queue__item">
        <div class="sync-queue__head">
          <span class="sync-queue__badge">{{ categoryLabel(action.category) }}</span>
          <span class="sync-queue__path" :title="action.relPath">{{ action.relPath }}</span>
          <span class="sync-queue__hint">{{ action.kind === 'push-create' ? '本地新增' : '本地已修改' }}</span>
        </div>
        <p class="sync-queue__detail">{{ action.reason }}</p>
        <div class="sync-queue__ops">
          <AppButton size="sm" variant="ghost" :disabled="busy" @click="skipPending(action)">
            暂不处理
          </AppButton>
          <AppButton
            size="sm"
            :loading="busyKey === `p:${action.kind}:${action.relPath}`"
            :disabled="readonly || busy"
            :title="readonly ? '会议已归档，仅可拉取' : ''"
            @click="runPending(action)"
          >
            {{ action.kind === 'push-create' ? '导入到会议' : '回写到会议' }}
          </AppButton>
        </div>
      </li>

      <li v-for="conflict in conflictItems" :key="`c:${conflict.conflictId}`" class="sync-queue__item">
        <div class="sync-queue__head">
          <span class="sync-queue__badge sync-queue__badge--warn">冲突</span>
          <span class="sync-queue__path" :title="conflict.relPath">{{ conflict.relPath }}</span>
          <span class="sync-queue__hint">{{ categoryLabel(conflict.category) }}</span>
        </div>
        <p class="sync-queue__detail">{{ conflict.detail }}</p>
        <div class="sync-queue__ops">
          <AppButton size="sm" variant="ghost" :disabled="busy" @click="dismiss(conflict)">
            保留两端
          </AppButton>
          <AppButton
            size="sm"
            variant="ghost"
            :loading="busyKey === `pull:${conflict.conflictId}`"
            :disabled="busy || !conflict.remoteId"
            @click="pullRemote(conflict)"
          >
            用服务端覆盖
          </AppButton>
          <AppButton
            size="sm"
            :loading="busyKey === `push:${conflict.conflictId}`"
            :disabled="busy || readonly || !canPushConflict(conflict)"
            :title="canPushConflict(conflict) ? '' : '二进制文件不支持回写，请用服务端覆盖或保留两端'"
            @click="pushLocal(conflict)"
          >
            用本地覆盖
          </AppButton>
        </div>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import AppButton from '@/components/AppButton.vue'
import WorkspaceSetupDialog from '@/components/settings/WorkspaceSetupDialog.vue'
import { useLocalWorkspace } from '@/composables/useLocalWorkspace'
import { useToast } from '@/composables/useToast'
import { isLocalWorkspaceSupported, type StoredConflict } from '@/utils/localFileSystem'
import type { SyncAction, WorkspaceCategory } from '@/types/localWorkspace'

const props = withDefaults(
  defineProps<{
    meetingId: string
    meetingTitle?: string
    /** 已归档会议：可以拉取，但不允许把本地新增导回服务端 */
    readonly?: boolean
  }>(),
  { meetingTitle: '', readonly: false },
)

const ws = useLocalWorkspace()
const toast = useToast()

const supported = computed(() => isLocalWorkspaceSupported())
const connected = computed(() => ws.status.value === 'connected')
const picking = ref(false)
const setupOpen = ref(false)
const showDetails = ref(false)
const busyKey = ref('')

const pending = computed(() => ws.pendingActions.value)
const conflictItems = computed(() => ws.conflicts.value)
const hasQueue = computed(() => pending.value.length + conflictItems.value.length > 0)
const queueCount = computed(() => pending.value.length + conflictItems.value.length)
const busy = computed(() => busyKey.value !== '')

const CATEGORY_LABELS: Record<string, string> = {
  material: '资料',
  minutes: '纪要',
  record: '记录',
  action_item: '行动项',
  issue: '问题',
  audio: '音频',
  derived: '派生文件',
}

function categoryLabel(category?: string): string {
  return category ? (CATEGORY_LABELS[category] ?? category) : '未分类'
}

/** 仅文本类条目支持把本地版本回写服务端 */
function canPushConflict(conflict: StoredConflict): boolean {
  const category = conflict.category as WorkspaceCategory | undefined
  return Boolean(conflict.remoteId) && category !== 'material' && category !== 'audio'
}

async function runPending(action: SyncAction): Promise<void> {
  if (busy.value) {
    return
  }
  busyKey.value = `p:${action.kind}:${action.relPath}`
  try {
    const ok = await ws.pushPending(props.meetingId, action, props.meetingTitle)
    if (ok) {
      toast.success(action.kind === 'push-create' ? '已导入到会议' : '已回写到会议')
    } else {
      toast.error('处理失败，请重试或检查文件是否仍存在')
    }
  } finally {
    busyKey.value = ''
  }
}

function skipPending(action: SyncAction): void {
  ws.dismissPending(action)
}

async function pullRemote(conflict: StoredConflict): Promise<void> {
  if (busy.value) {
    return
  }
  busyKey.value = `pull:${conflict.conflictId}`
  try {
    const ok = await ws.pullConflict(conflict)
    if (ok) {
      toast.success('已用服务端版本覆盖本地文件')
    } else {
      toast.error('覆盖失败，请稍后重试')
    }
  } finally {
    busyKey.value = ''
  }
}

async function pushLocal(conflict: StoredConflict): Promise<void> {
  if (busy.value || !canPushConflict(conflict)) {
    return
  }
  busyKey.value = `push:${conflict.conflictId}`
  try {
    const ok = await ws.pushConflict(conflict, props.meetingTitle)
    if (ok) {
      toast.success('已用本地版本覆盖服务端')
    } else {
      toast.error('回写失败，可能服务端已再次更新，请重新同步')
    }
  } finally {
    busyKey.value = ''
  }
}

async function dismiss(conflict: StoredConflict): Promise<void> {
  await ws.dismissConflict(conflict.conflictId)
  toast.success('已保留两端，本地文件不再自动处理')
}

/** 状态色：已连接=主色，权限过期=警告，未绑定=中性 */
const statusTone = computed(() => {
  if (!supported.value) {
    return 'idle'
  }
  if (connected.value) {
    return 'ok'
  }
  return ws.status.value === 'needs-permission' ? 'warn' : 'idle'
})

const lastSyncLabel = computed(() => {
  const value = ws.lastSyncAt.value
  if (!value) {
    return ''
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  const pad = (input: number) => String(input).padStart(2, '0')
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`
})

function startWatching(): void {
  if (!connected.value) {
    return
  }
  ws.startWatch(props.meetingId, props.meetingTitle)
}

function stopWatching(): void {
  ws.stopWatch()
}

async function sync(): Promise<void> {
  const summary = await ws.syncNow(props.meetingId, props.meetingTitle)
  if (!summary) {
    toast.error(ws.lastError.value ?? '同步失败，请检查文件夹授权后重试')
    return
  }
  if (summary.failed > 0) {
    toast.error(`同步完成，${summary.failed} 项失败`)
    return
  }
  toast.success(
    summary.pulled + summary.pushed + summary.conflicts > 0
      ? `同步完成：拉取 ${summary.pulled}，待确认 ${ws.pendingActions.value.length}，冲突 ${summary.conflicts}`
      : '已是最新，无需同步',
  )
}

function openSetup(): void {
  picking.value = true
  setupOpen.value = true
}

function onSetupClosed(): void {
  setupOpen.value = false
  picking.value = false
  // 绑定/更换/恢复权限后重新开始监听并立即对账
  startWatching()
  if (connected.value) {
    void sync()
  }
}

watch(
  () => props.meetingId,
  () => {
    stopWatching()
    startWatching()
  },
)

onMounted(async () => {
  await ws.init()
  startWatching()
  if (connected.value) {
    void ws.syncNow(props.meetingId, props.meetingTitle)
  }
})

onBeforeUnmount(() => {
  stopWatching()
})
</script>

<style scoped>
.sync-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  margin-bottom: 10px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
}

.sync-bar--muted {
  background: var(--color-surface-muted, #f7f8fa);
}

.sync-bar__dot {
  flex: 0 0 auto;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--color-border-strong);
}

.sync-bar__dot--ok {
  background: var(--color-primary);
}

.sync-bar__dot--warn {
  background: var(--color-checking);
}

.sync-bar__text {
  flex: 1 1 auto;
  min-width: 0;
}

.sync-bar__title {
  margin: 0;
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--color-foreground);
}

.sync-bar__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin: 2px 0 0;
  font-size: 0.75rem;
  color: var(--color-muted-foreground);
}

.sync-bar__tag {
  padding: 0 6px;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  font-size: 0.6875rem;
  line-height: 16px;
  color: var(--color-muted-foreground);
}

.sync-bar__tag--warn {
  border-color: var(--color-checking);
  color: var(--color-checking);
}

.sync-bar__actions {
  display: flex;
  flex: 0 0 auto;
  gap: 8px;
}

.sync-queue {
  margin: -4px 0 10px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
}

.sync-queue__toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 8px 14px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 0.75rem;
  color: var(--color-muted-foreground);
  text-align: left;
}

.sync-queue__toggle:hover {
  color: var(--color-foreground);
}

.sync-queue__chevron {
  width: 6px;
  height: 6px;
  border-right: 1px solid currentcolor;
  border-bottom: 1px solid currentcolor;
  transform: rotate(45deg);
  transition: transform 0.15s ease;
}

.sync-queue__chevron--open {
  transform: rotate(-135deg);
}

.sync-queue__list {
  margin: 0;
  padding: 0;
  list-style: none;
  border-top: 1px solid var(--color-border);
}

.sync-queue__item {
  padding: 10px 14px;
  border-bottom: 1px solid var(--color-border);
}

.sync-queue__item:last-child {
  border-bottom: none;
}

.sync-queue__head {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.sync-queue__badge {
  flex: 0 0 auto;
  padding: 0 6px;
  border: 1px solid var(--color-border-strong);
  border-radius: 10px;
  font-size: 0.6875rem;
  line-height: 16px;
  color: var(--color-muted-foreground);
}

.sync-queue__badge--warn {
  border-color: var(--color-checking);
  color: var(--color-checking);
}

.sync-queue__path {
  overflow: hidden;
  font-size: 0.75rem;
  color: var(--color-foreground);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sync-queue__hint {
  flex: 0 0 auto;
  font-size: 0.6875rem;
  color: var(--color-muted-foreground);
}

.sync-queue__detail {
  margin: 4px 0 8px;
  font-size: 0.6875rem;
  color: var(--color-muted-foreground);
}

.sync-queue__ops {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: flex-end;
}
</style>
