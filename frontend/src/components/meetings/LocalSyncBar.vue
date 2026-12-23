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
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import AppButton from '@/components/AppButton.vue'
import WorkspaceSetupDialog from '@/components/settings/WorkspaceSetupDialog.vue'
import { useLocalWorkspace } from '@/composables/useLocalWorkspace'
import { useToast } from '@/composables/useToast'
import { isLocalWorkspaceSupported } from '@/utils/localFileSystem'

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
    toast.error('同步失败，请检查文件夹授权后重试')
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
</style>
