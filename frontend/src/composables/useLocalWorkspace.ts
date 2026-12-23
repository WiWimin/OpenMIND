import { computed, ref, shallowRef } from 'vue'

import * as meetingsApi from '@/api/meetings'
import * as materialsApi from '@/api/materials'
import * as minutesApi from '@/api/minutes'
import * as recordsApi from '@/api/records'
import * as actionItemsApi from '@/api/actionItems'
import * as issuesApi from '@/api/issues'
import { useAuthStore } from '@/stores/auth'
import { executeConfirmedPush, runSync, type RunSyncContext } from '@/services/localSync/runSync'
import { hashLocalContent } from '@/services/localSync/hashLocal'
import { isTextPath, normalizeText } from '@/services/localSync/normalize'
import { workspaceWatcher } from '@/composables/useWorkspaceWatcher'
import {
  clearMeetingRoot,
  clearRootHandle,
  clearStoredHandle,
  ensureLocalDir,
  isLocalWorkspaceSupported,
  isWriteAllowed,
  listSubdirs,
  loadBaselines,
  loadConflicts,
  loadMeetingRoot,
  loadPrefs,
  loadRootHandle,
  loadStoredHandle,
  moveDirPath,
  pickDirectory,
  queryPermission,
  readFileAtRelPath,
  readTextAtRelPath,
  removeDirPath,
  requestPermission,
  resolveConflict as resolveStoredConflict,
  sanitizeFolderName,
  saveBaselineFor,
  saveConflict,
  savePrefs,
  storeHandle,
  storeMeetingRoot,
  storeRootHandle,
  writeBlobToPath,
  writeTextAtRelPath,
  type LocalDirHandle,
  type StoredConflict,
} from '@/utils/localFileSystem'
import type {
  SyncAction,
  SyncBaseline,
  SyncSummary,
  WorkspaceCategory,
} from '@/types/localWorkspace'
import { minutesToMarkdown } from '@/utils/minutesContent'
import { categoryOf, categoryNameOf } from '@/utils/meetingCategories'

export type WorkspaceStatus = 'unsupported' | 'unconfigured' | 'needs-permission' | 'connected'

/** 全局单例：整个应用共享同一个已授权目录（句柄在 IndexedDB 中按 userId 隔离） */
const handle = shallowRef<LocalDirHandle | null>(null)
const permission = ref<PermissionState>('denied')
const userId = ref<string | null>(null)

/* 双向同步状态 */
const syncing = ref(false)
const lastSummary = ref<SyncSummary | null>(null)
const lastSyncAt = ref<string | null>(null)
/** 本轮对账中等待用户确认的动作（本地新增导入 / 本地修改回写） */
const pendingActions = ref<SyncAction[]>([])
const conflicts = ref<StoredConflict[]>([])
/** 最近一次同步失败的可读原因（供状态条提示，而不是笼统说「请检查授权」） */
const lastError = ref<string | null>(null)
const autoPull = ref(true)

/** 冲突记录的主键：同一会议同一路径只保留一条 */
function conflictIdOf(meetingId: string, relPath: string): string {
  return `cf_${meetingId}_${relPath}`
}

function currentUserId(): string | null {
  if (userId.value) {
    return userId.value
  }
  try {
    userId.value = useAuthStore().user?.user_id ?? null
  } catch {
    /* 单测/非 Pinia 环境下退化为未登录 */
  }
  return userId.value
}

const status = computed<WorkspaceStatus>(() => {
  if (!isLocalWorkspaceSupported()) {
    return 'unsupported'
  }
  if (!handle.value) {
    return 'unconfigured'
  }
  return isWriteAllowed(permission.value) ? 'connected' : 'needs-permission'
})

const directoryName = computed(() => handle.value?.name ?? '')

/** 会议标题缓存，避免每次镜像都请求会议详情 */
const titleCache = new Map<string, string>()

async function resolveMeetingTitle(meetingId: string): Promise<string> {
  const cached = titleCache.get(meetingId)
  if (cached) {
    return cached
  }
  try {
    const meeting = await meetingsApi.getMeeting(meetingId)
    titleCache.set(meetingId, meeting.title)
    return meeting.title
  } catch {
    return meetingId
  }
}

async function init(id?: string): Promise<void> {
  const resolved = id ?? currentUserId()
  if (resolved && userId.value && userId.value !== resolved) {
    // 账号切换：先停掉上一个账号的监听并丢弃其句柄，避免串目录
    await disconnect()
  }
  if (resolved) {
    userId.value = resolved
  }
  if (!isLocalWorkspaceSupported() || handle.value) {
    return
  }
  const uid = userId.value
  const stored = uid ? await loadRootHandle(uid) : null
  const effective = stored ?? (await loadStoredHandle())
  if (!effective) {
    return
  }
  handle.value = effective
  permission.value = await queryPermission(effective)
}

/** 打开原生目录选择窗口；成功后持久化句柄 */
async function connect(): Promise<boolean> {
  if (!isLocalWorkspaceSupported()) {
    return false
  }
  const picked = await pickDirectory()
  if (!picked) {
    return false
  }
  handle.value = picked
  permission.value = await queryPermission(picked)
  const uid = currentUserId()
  try {
    if (uid) {
      await storeRootHandle(uid, picked)
    } else {
      await storeHandle(picked)
    }
  } catch {
    /* 持久化失败不影响本次会话使用 */
  }
  if (permission.value !== 'granted') {
    permission.value = await requestPermission(picked)
  }
  return isWriteAllowed(permission.value)
}

/** 权限过期后的一键恢复（浏览器原生弹窗，无需重新选目录） */
async function restore(): Promise<boolean> {
  const current = handle.value
  if (!current) {
    return false
  }
  permission.value = await requestPermission(current)
  return isWriteAllowed(permission.value)
}

async function disconnect(): Promise<void> {
  workspaceWatcher.stop()
  handle.value = null
  permission.value = 'denied'
  lastSummary.value = null
  conflicts.value = []
  const uid = userId.value
  userId.value = null
  try {
    if (uid) {
      await clearRootHandle(uid)
    }
    await clearStoredHandle()
  } catch {
    /* 忽略清理失败 */
  }
}

export interface MirrorMeetingFileOptions {
  meetingId: string
  /** meetingTitle 缺省时自动调用会议详情接口解析 */
  meetingTitle?: string
  fileName: string
  content: Blob | string
  /**
   * 该文件对应的远端条目 id。传入时写盘后立即建立同步基线，
   * 下一轮对账不会再把它当成「本地新增」或「内容不同」。
   * 派生文件（AI 生成文档等没有远端条目）不传。
   */
  remoteId?: string
  /** 远端条目的分类，缺省 material */
  category?: WorkspaceCategory
  /** 远端条目的更新时间（拿不到时用写盘时间，最坏多一次无害拉取） */
  remoteUpdatedAt?: string
  /** 远端条目的版本号（纪要等带乐观锁的条目） */
  remoteVersion?: number | null
}

/** skipped：未连接本地文件夹（正常降级）；written：写入成功；failed：已连接但写入失败 */
export type MirrorResult = 'skipped' | 'written' | 'failed'

/** 最近一次自身写盘的时间戳：同步触发方用它抑制「自己写 → 又触发扫描」的回环 */
let lastSelfWriteAt = 0

/** 刚刚（2s 内）是否由本项目自己写过本地目录 */
function wasJustWritten(windowMs = 2000): boolean {
  return lastSelfWriteAt > 0 && Date.now() - lastSelfWriteAt < windowMs
}

function connected(): boolean {
  return status.value === 'connected' && handle.value !== null
}

function categoryNameFor(categoryId: string | null): string | null {
  return categoryId ? categoryNameOf(categoryId) : null
}

/**
 * 会议的本地存储路径段：「授权目录/<分类名?>/<会议名>/」。
 * 分类可选：有分类放分类文件夹下，无分类直接平铺（分类与会议可同级）。
 * 优先使用创建时持久化的路径（改名后与磁盘保持一致），否则按当前分类/标题推导。
 * categoryId 显式传入时以它为准（创建/编辑流程刚写入归属，立即可用）。
 */
function meetingSegmentsOf(meetingId: string, title: string, categoryId?: string | null): string[] {
  const categoryName =
    categoryId !== undefined ? categoryNameFor(categoryId) : categoryNameOf(categoryOf(meetingId))
  const segments = categoryName ? [sanitizeFolderName(categoryName)] : []
  segments.push(sanitizeFolderName(title))
  return segments
}

async function storedMeetingSegments(meetingId: string, title: string): Promise<string[]> {
  try {
    const stored = await loadMeetingRoot(meetingId)
    if (stored && stored.length > 0) {
      return stored
    }
  } catch {
    /* 读取失败走推导 */
  }
  return meetingSegmentsOf(meetingId, title)
}

/**
 * 把会议相关文件镜像写入本地会议文件夹。
 * 未授权时返回 skipped 静默降级，绝不影响主流程。
 * 传了 remoteId 时写盘成功后立即记账（建立同步基线），实现「镜像即已同步」。
 */
async function mirrorMeetingFile(options: MirrorMeetingFileOptions): Promise<MirrorResult> {
  if (!connected()) {
    return 'skipped'
  }
  try {
    const title = options.meetingTitle ?? (await resolveMeetingTitle(options.meetingId))
    const segments = await storedMeetingSegments(options.meetingId, title)
    const relPath = sanitizeFolderName(options.fileName)
    // 文本落盘前先规范化，保证磁盘字节与同步快照的哈希口径一致
    const normalizedText =
      typeof options.content === 'string' && isTextPath(relPath)
        ? normalizeText(options.content)
        : null
    const blob: Blob =
      typeof options.content === 'string'
        ? new Blob([normalizedText ?? options.content], { type: 'text/plain;charset=utf-8' })
        : options.content
    await writeBlobToPath(handle.value as LocalDirHandle, segments, relPath, blob)
    lastSelfWriteAt = Date.now()

    const uid = userId.value
    if (options.remoteId && uid) {
      const written: Blob | string = normalizedText ?? blob
      const hash = await hashLocalContent(written, relPath)
      await saveBaselineFor(uid, options.meetingId, {
        relPath,
        category: options.category ?? 'material',
        remoteId: options.remoteId,
        localSize: typeof written === 'string' ? new Blob([written]).size : written.size,
        localMtime: lastSelfWriteAt,
        localHash: hash,
        remoteUpdatedAt: options.remoteUpdatedAt ?? new Date(lastSelfWriteAt).toISOString(),
        remoteVersion: options.remoteVersion ?? null,
        syncedAt: new Date(lastSelfWriteAt).toISOString(),
      })
    }
    return 'written'
  } catch (caught) {
    console.warn('[local-workspace] 本地镜像写入失败', caught)
    return 'failed'
  }
}

/**
 * 把用户确认后的纪要写入本地会议文件夹「会议纪要_<会议标题>.md」。
 * 确认版文件名固定：同一版本重复确认覆盖写入，不产生草稿版本残留。
 * 正文与同步快照同口径（minutesToMarkdown + normalizeText），否则同一份纪要
 * 会因为「磁盘是 HTML、快照是 Markdown」被误判成「本地已修改」。
 * 未连接本地文件夹时直接跳过，不发起会议标题解析请求。
 */
async function mirrorConfirmedMinutes(
  meetingId: string,
  content: string,
  meetingTitle?: string,
  remote?: { minutesId?: string; updatedAt?: string; version?: number | null },
): Promise<MirrorResult> {
  if (!connected()) {
    return 'skipped'
  }
  const title = meetingTitle || (await resolveMeetingTitle(meetingId))
  return mirrorMeetingFile({
    meetingId,
    meetingTitle: title,
    fileName: `会议纪要_${title}.md`,
    content: minutesToMarkdown(content),
    remoteId: remote?.minutesId,
    category: 'minutes',
    remoteUpdatedAt: remote?.updatedAt,
    remoteVersion: remote?.version ?? null,
  })
}

/* ===== 目录结构同步（项目 ↔ 本地文件夹） ===== */

/** 新建分类 → 本地授权目录创建 <分类名>/ 文件夹 */
async function syncCategoryFolder(categoryName: string): Promise<void> {
  if (!connected()) {
    return
  }
  try {
    await ensureLocalDir(handle.value as LocalDirHandle, [sanitizeFolderName(categoryName)])
  } catch (caught) {
    console.warn('[local-workspace] 分类文件夹创建失败', caught)
  }
}

/**
 * 新建会议 → 本地创建 <分类名?>/<会议名>/ 并持久化路径映射。
 * 分类可选：未选分类时会议文件夹直接位于授权目录下。
 */
async function createMeetingLocal(
  meetingId: string,
  title: string,
  categoryId: string | null,
): Promise<void> {
  if (!connected()) {
    return
  }
  const segments = meetingSegmentsOf(meetingId, title, categoryId)
  try {
    await ensureLocalDir(handle.value as LocalDirHandle, segments)
    await storeMeetingRoot(meetingId, segments)
  } catch (caught) {
    console.warn('[local-workspace] 会议文件夹创建失败', caught)
  }
}

/**
 * 编辑会议（改名/换分类）→ 本地文件夹同步迁移。
 * FSA 无原生 rename：新目录 + 复制文件 + 删除旧目录；失败保留旧目录降级。
 */
async function syncMeetingLocal(
  meetingId: string,
  title: string,
  categoryId: string | null,
): Promise<void> {
  if (!connected()) {
    return
  }
  const root = handle.value as LocalDirHandle
  const target = meetingSegmentsOf(meetingId, title, categoryId)
  try {
    const stored = await loadMeetingRoot(meetingId)
    if (stored && stored.join('/') !== target.join('/')) {
      // 分类可选：分类变化时会议文件夹在 <分类>/<会议> 与 <会议> 之间迁移
      const source = stored.length > 0 ? stored : meetingSegmentsOf(meetingId, title, categoryId)
      await moveDirPath(root, source, target)
    } else if (!stored) {
      await ensureLocalDir(root, target)
    }
    await storeMeetingRoot(meetingId, target)
  } catch (caught) {
    console.warn('[local-workspace] 会议文件夹迁移失败（保留原文件夹）', caught)
  }
}

/** 删除会议 → 同步删除本地会议文件夹（含其下文件） */
async function deleteMeetingLocal(meetingId: string, title: string): Promise<void> {
  if (!connected()) {
    return
  }
  const root = handle.value as LocalDirHandle
  try {
    const segments = await storedMeetingSegments(meetingId, title)
    await removeDirPath(root, segments)
  } catch (caught) {
    console.warn('[local-workspace] 会议文件夹删除失败', caught)
  }
  try {
    await clearMeetingRoot(meetingId)
  } catch {
    /* 映射清理失败不影响主流程 */
  }
}

/**
 * 删除分类 → 分类下会议的本地文件夹整体上移一层（<分类>/<会议> → <会议>），
 * 与「会议归入未分类」的数据变化保持一致。
 */
async function demoteCategoryLocal(
  categoryName: string,
  meetings: { meetingId: string; title: string }[],
): Promise<void> {
  if (!connected()) {
    return
  }
  const root = handle.value as LocalDirHandle
  const categoryFolder = sanitizeFolderName(categoryName)
  for (const meeting of meetings) {
    try {
      const stored = await loadMeetingRoot(meeting.meetingId)
      const source =
        stored && stored.length > 0 ? stored : meetingSegmentsOf(meeting.meetingId, meeting.title)
      if (source[0] !== categoryFolder || source.length < 2) {
        continue
      }
      const target = source.slice(1)
      await moveDirPath(root, source, target)
      await storeMeetingRoot(meeting.meetingId, target)
    } catch (caught) {
      console.warn('[local-workspace] 分类降级迁移失败（保留原文件夹）', caught)
    }
  }
}

/* ===== 双向同步：对账入口与确认式回写 ===== */

async function buildSyncContext(
  meetingId: string,
  meetingTitle?: string,
): Promise<RunSyncContext | null> {
  const uid = userId.value
  if (!connected() || !uid) {
    return null
  }
  const title = meetingTitle || (await resolveMeetingTitle(meetingId))
  const meetingRoot = await storedMeetingSegments(meetingId, title)
  const root = handle.value as LocalDirHandle
  // 首次同步时本地还没有该会议的文件夹（从未镜像过任何文件）；
  // 这里先建目录，否则只读扫描会抛 NotFoundError，被误报成「授权失效」。
  await ensureLocalDir(root, meetingRoot)
  return {
    userId: uid,
    meetingId,
    meetingTitle: title,
    root,
    meetingRoot,
  }
}

/** 把浏览器抛出的 DOMException 转成用户能照做的提示 */
function describeSyncError(caught: unknown): string {
  const error = caught as { name?: string; message?: string } | null
  const name = error?.name ?? ''
  if (name === 'NotFoundError') {
    return '本地会议文件夹不存在，请再点一次「同步」或更换文件夹'
  }
  if (name === 'NotAllowedError' || name === 'SecurityError') {
    return '文件夹权限已失效，请点「恢复权限」重新授权'
  }
  if (name === 'QuotaExceededError') {
    return '浏览器存储配额不足'
  }
  return error?.message ? String(error.message) : '未知错误'
}

/** 立即对账一次：只自动执行安全动作，回写/删除留给用户确认 */
async function syncNow(meetingId: string, meetingTitle?: string): Promise<SyncSummary | null> {
  if (syncing.value) {
    return null
  }
  syncing.value = true
  lastError.value = null
  try {
    const ctx = await buildSyncContext(meetingId, meetingTitle)
    if (!ctx) {
      lastError.value = '本地文件夹未授权或不可写，请重新绑定后再试'
      return null
    }
    const result = await runSync(ctx, { autoPull: autoPull.value })
    lastSummary.value = result.summary
    lastSyncAt.value = result.summary.finishedAt
    // 待用户确认的动作（本地新增导入、本地修改回写）取本轮对账结果
    pendingActions.value = result.plan.prompts
    // 冲突落库（同一路径用固定 conflictId，重复对账不会堆叠），再以库为准读回
    const uid = userId.value
    if (uid) {
      for (const conflict of result.plan.conflicts) {
        await saveConflict(uid, {
          conflictId: conflictIdOf(ctx.meetingId, conflict.relPath),
          meetingId: ctx.meetingId,
          relPath: conflict.relPath,
          kind: conflict.kind,
          detail: conflict.detail,
          detectedAt: result.summary.finishedAt,
          resolved: false,
          remoteId: conflict.remoteId,
          category: conflict.category,
        })
      }
      conflicts.value = await loadConflicts(uid, ctx.meetingId)
    }
    return result.summary
  } catch (caught) {
    console.warn('[local-workspace] 同步失败', caught)
    lastError.value = describeSyncError(caught)
    return null
  } finally {
    syncing.value = false
  }
}

/* ===== 变更监听生命周期（仅会议页在挂载期间生效，不做常驻后台） ===== */

let watchedMeetingId: string | null = null

/**
 * 开始监听当前会议的本地目录。
 * 自己刚写过盘（<2s）时跳过这一轮，避免「保存 → 触发扫描 → 再对账」的回环。
 */
function startWatch(meetingId: string, meetingTitle?: string): void {
  if (!connected() || !handle.value) {
    return
  }
  watchedMeetingId = meetingId
  workspaceWatcher.start(handle.value, {
    onScanNeeded: () => {
      if (wasJustWritten()) {
        return
      }
      void syncNow(meetingId, meetingTitle)
    },
    onPermissionProbe: () => {
      void probePermission()
    },
    onResume: () => {
      void probePermission()
      if (!wasJustWritten()) {
        void syncNow(meetingId, meetingTitle)
      }
    },
    onOnlineChange: (online) => {
      if (online) {
        void probePermission()
      }
    },
  })
}

function stopWatch(): void {
  watchedMeetingId = null
  workspaceWatcher.stop()
}

function watchingMeetingId(): string | null {
  return watchedMeetingId
}

/** 权限过期后不改句柄，只重新查询状态；恢复授权由用户手势触发 restore() */
async function probePermission(): Promise<void> {
  const current = handle.value
  if (!current) {
    return
  }
  try {
    permission.value = await queryPermission(current)
  } catch {
    /* 查询失败保持原状态 */
  }
}

function actionKey(action: SyncAction): string {
  return `${action.kind}:${action.relPath}`
}

/** 回写成功后按落盘的真实状态补全基线，避免下一轮又被判成「本地已修改」 */
async function finalizeBaseline(
  meetingId: string,
  relPath: string,
  remote: SyncBaseline,
  content: Blob | string,
): Promise<void> {
  const uid = userId.value
  if (!uid) {
    return
  }
  const hash = await hashLocalContent(content, relPath)
  const size = typeof content === 'string' ? new Blob([content]).size : content.size
  await saveBaselineFor(uid, meetingId, {
    ...remote,
    localSize: size,
    localMtime: Date.now(),
    localHash: hash,
  })
}

/** 读取本地条目：文本给正文，二进制给文件对象 */
async function readLocalEntry(
  ctx: RunSyncContext,
  relPath: string,
): Promise<{ text?: string; file?: File }> {
  if (isTextPath(relPath)) {
    return { text: await readTextAtRelPath(ctx.root, ctx.meetingRoot, relPath) }
  }
  return { file: await readFileAtRelPath(ctx.root, ctx.meetingRoot, relPath) }
}

/**
 * 执行一条「待确认」动作（本地新增导入 / 本地修改回写）。
 * 走 `client_op_id` 幂等键与乐观锁；成功后补全基线并移出待确认列表。
 */
async function pushPending(
  meetingId: string,
  action: SyncAction,
  meetingTitle?: string,
): Promise<boolean> {
  const ctx = await buildSyncContext(meetingId, meetingTitle)
  const uid = userId.value
  if (!ctx || !uid) {
    return false
  }
  try {
    const local = await readLocalEntry(ctx, action.relPath)
    const payload: {
      file?: File
      text?: string
      expectedUpdatedAt?: string
      expectedVersion?: number
    } = { ...local }
    if (action.kind === 'push-update') {
      const baselines = await loadBaselines(uid, meetingId)
      const baseline = baselines.find((item) => item.relPath === action.relPath)
      if (baseline) {
        payload.expectedUpdatedAt = baseline.remoteUpdatedAt
        payload.expectedVersion = baseline.remoteVersion ?? undefined
      }
    }
    const next = await executeConfirmedPush({ ctx, action, ...payload })
    if (!next) {
      return false
    }
    await finalizeBaseline(meetingId, action.relPath, next, local.file ?? local.text ?? '')
    pendingActions.value = pendingActions.value.filter(
      (item) => actionKey(item) !== actionKey(action),
    )
    return true
  } catch (caught) {
    console.warn('[local-workspace] 待确认动作执行失败', caught)
    return false
  }
}

function dismissPending(action: SyncAction): void {
  pendingActions.value = pendingActions.value.filter((item) => actionKey(item) !== actionKey(action))
}

/** 取远端最新内容与版本号，用于「用服务端覆盖本地」 */
async function fetchRemoteEntry(
  meetingId: string,
  category: WorkspaceCategory,
  remoteId: string,
): Promise<{ text?: string; blob?: Blob; updatedAt: string; version: number | null } | null> {
  if (category === 'material') {
    const blob = await materialsApi.downloadMaterial(remoteId)
    const list = await materialsApi.listMaterials(meetingId, { page: 1, page_size: 100 })
    const item = list.items.find((entry) => entry.material_id === remoteId)
    return { blob, updatedAt: item?.created_at ?? new Date().toISOString(), version: null }
  }
  if (category === 'minutes') {
    const minutes = await minutesApi.getMinutes(remoteId)
    return {
      text: normalizeText(minutesToMarkdown(minutes.content)),
      updatedAt: minutes.updated_at,
      version: minutes.version,
    }
  }
  if (category === 'record') {
    const list = await recordsApi.listRecords(meetingId, { page: 1, page_size: 100 })
    const item = list.items.find((entry) => entry.record_id === remoteId)
    return item
      ? { text: normalizeText(item.content), updatedAt: item.updated_at, version: null }
      : null
  }
  if (category === 'action_item') {
    const list = await actionItemsApi.listActionItems(meetingId, { page: 1, page_size: 100 })
    const item = list.items.find((entry) => entry.action_id === remoteId)
    return item
      ? { text: normalizeText(item.content), updatedAt: item.updated_at, version: null }
      : null
  }
  if (category === 'issue') {
    const list = await issuesApi.listIssues(meetingId, { page: 1, page_size: 100 })
    const item = list.items.find((entry) => entry.issue_id === remoteId)
    return item
      ? { text: normalizeText(item.description), updatedAt: item.updated_at, version: null }
      : null
  }
  return null
}

/** 冲突处理：用服务端版本覆盖本地 */
async function pullConflict(conflict: StoredConflict): Promise<boolean> {
  const uid = userId.value
  if (!connected() || !uid || !conflict.remoteId) {
    return false
  }
  const ctx = await buildSyncContext(conflict.meetingId)
  if (!ctx) {
    return false
  }
  const category = (conflict.category ?? 'material') as WorkspaceCategory
  try {
    const remote = await fetchRemoteEntry(conflict.meetingId, category, conflict.remoteId)
    if (!remote) {
      return false
    }
    const content: Blob | string = remote.text !== undefined ? remote.text : (remote.blob as Blob)
    if (remote.text !== undefined) {
      await writeTextAtRelPath(ctx.root, ctx.meetingRoot, conflict.relPath, remote.text)
    } else {
      await writeBlobToPath(ctx.root, ctx.meetingRoot, conflict.relPath, content as Blob)
    }
    lastSelfWriteAt = Date.now()
    await finalizeBaseline(conflict.meetingId, conflict.relPath, {
      relPath: conflict.relPath,
      category,
      remoteId: conflict.remoteId,
      localSize: 0,
      localMtime: Date.now(),
      localHash: null,
      remoteUpdatedAt: remote.updatedAt,
      remoteVersion: remote.version,
      syncedAt: new Date().toISOString(),
    }, content)
    await resolveStoredConflict(uid, conflict.conflictId)
    conflicts.value = conflicts.value.filter((item) => item.conflictId !== conflict.conflictId)
    return true
  } catch (caught) {
    console.warn('[local-workspace] 拉取覆盖失败', caught)
    return false
  }
}

/** 冲突处理：用本地版本覆盖服务端（仅文本类；二进制类不支持回写） */
async function pushConflict(conflict: StoredConflict, meetingTitle?: string): Promise<boolean> {
  const uid = userId.value
  const category = (conflict.category ?? '') as WorkspaceCategory
  if (!connected() || !uid || !conflict.remoteId || category === 'material' || category === 'audio') {
    return false
  }
  const ctx = await buildSyncContext(conflict.meetingId, meetingTitle)
  if (!ctx) {
    return false
  }
  try {
    const baselines = await loadBaselines(uid, conflict.meetingId)
    const baseline = baselines.find((item) => item.relPath === conflict.relPath)
    const text = await readTextAtRelPath(ctx.root, ctx.meetingRoot, conflict.relPath)
    const next = await executeConfirmedPush({
      ctx,
      action: {
        kind: 'push-update',
        relPath: conflict.relPath,
        category,
        remoteId: conflict.remoteId,
        reason: '用户选择用本地版本覆盖服务端',
      },
      text,
      expectedUpdatedAt: baseline?.remoteUpdatedAt,
      expectedVersion: baseline?.remoteVersion ?? undefined,
    })
    if (!next) {
      return false
    }
    await finalizeBaseline(conflict.meetingId, conflict.relPath, next, text)
    await resolveStoredConflict(uid, conflict.conflictId)
    conflicts.value = conflicts.value.filter((item) => item.conflictId !== conflict.conflictId)
    return true
  } catch (caught) {
    console.warn('[local-workspace] 本地覆盖失败', caught)
    return false
  }
}

/** 冲突处理：保留两端，先移除待处理标记（下次改动会重新生成） */
async function dismissConflict(conflictId: string): Promise<void> {
  await resolveConflict(conflictId)
}

/** 用户处理完冲突后移除记录 */
async function resolveConflict(conflictId: string): Promise<void> {
  const uid = userId.value
  if (!uid) {
    return
  }
  await resolveStoredConflict(uid, conflictId)
  conflicts.value = conflicts.value.filter((item) => item.conflictId !== conflictId)
}

/** 是否在同步时自动拉取远端更新（只覆盖本地未修改的文件） */
async function setAutoPull(enabled: boolean): Promise<void> {
  autoPull.value = enabled
  const uid = userId.value
  if (!uid) {
    return
  }
  try {
    const prefs = await loadPrefs(uid)
    await savePrefs(uid, { ...prefs, autoPull: enabled })
  } catch {
    /* 偏好写入失败不影响本次会话 */
  }
}

/** 取该会议的同步基线，供面板展示「已同步/待处理」 */
async function loadMeetingBaselines(meetingId: string) {
  const uid = userId.value
  if (!uid) {
    return []
  }
  return loadBaselines(uid, meetingId)
}

export function useLocalWorkspace() {
  return {
    status,
    directoryName,
    rootHandle: handle,
    syncing,
    lastSummary,
    lastSyncAt,
    lastError,
    pendingActions,
    conflicts,
    autoPull,
    init,
    connect,
    restore,
    disconnect,
    syncNow,
    startWatch,
    stopWatch,
    watchingMeetingId,
    pushPending,
    dismissPending,
    pushConflict,
    pullConflict,
    dismissConflict,
    resolveConflict,
    setAutoPull,
    loadMeetingBaselines,
    mirrorMeetingFile,
    mirrorConfirmedMinutes,
    wasJustWritten,
    storedMeetingSegments,
    meetingSegmentsOf,
    syncCategoryFolder,
    createMeetingLocal,
    syncMeetingLocal,
    deleteMeetingLocal,
    demoteCategoryLocal,
    listSubdirs,
  }
}
