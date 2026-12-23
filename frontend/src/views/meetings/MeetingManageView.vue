<template>
  <section class="meeting-manage">
    <!-- 左右双栏：左＝会议目录（代替全局侧边栏），右＝文件夹 / 会议文件 -->
    <div class="meeting-split">
      <aside class="meeting-split__side">
        <div class="meeting-split__side-head">
          <span class="meeting-split__side-title">会议目录</span>
        </div>
        <CategoryTree
          :categories="treeCategories"
          :uncategorized="uncategorized"
          :total-count="items.length"
          :selected-key="selectedKey"
          :active-meeting-id="activeMeeting?.meeting_id ?? null"
          :expanded-ids="expandedIds"
          :search-active="searchActive"
          @select-all="goRoot"
          @select-category="enterCategory"
          @select-meeting="enterMeeting"
          @toggle="toggleCategory"
          @rename="renameTreeCategory"
          @remove="askDeleteCategory"
          @create="createTreeCategory"
        />
      </aside>

      <div class="meeting-split__main">
        <!-- 地址栏：上一级 + 路径 + 搜索（模仿资源管理器） -->
        <div class="explorer__address">
          <div class="address-bar">
            <button
              type="button"
              class="address-bar__nav"
              title="上一级"
              aria-label="上一级"
              :disabled="view === 'root'"
              @click="goUp"
            >
              <NavIcon name="chevron" :size="14" class="address-bar__up" />
            </button>
            <span class="address-bar__icon" aria-hidden="true">
              <NavIcon :name="view === 'meeting' ? 'file' : 'folder'" :size="15" />
            </span>
            <nav class="address-bar__path" aria-label="当前位置">
              <button type="button" class="meeting-toolbar__crumb" @click="goRoot">全部会议</button>
              <template v-if="view === 'category'">
                <span class="address-bar__sep" aria-hidden="true">/</span>
                <span class="meeting-toolbar__current">{{ activeCategoryLabel }}</span>
              </template>
              <template v-else-if="view === 'meeting'">
                <span class="address-bar__sep" aria-hidden="true">/</span>
                <button type="button" class="meeting-toolbar__crumb" @click="goCategory">
                  {{ activeCategoryLabel }}
                </button>
                <span class="address-bar__sep" aria-hidden="true">/</span>
                <span class="meeting-toolbar__current">{{ activeMeeting?.title }}</span>
                <StatusBadge
                  v-if="activeMeeting"
                  class="address-bar__badge"
                  :label="meetingBadgeMeta(activeMeeting.status).label"
                  :tone="meetingBadgeMeta(activeMeeting.status).tone"
                />
              </template>
            </nav>
          </div>

          <div class="search-box">
            <span class="search-box__icon" aria-hidden="true">
              <NavIcon name="search" :size="15" />
            </span>
            <input
              v-model="searchQuery"
              class="search-box__input"
              type="search"
              placeholder="搜索会议"
              aria-label="搜索会议"
            />
          </div>
        </div>

        <!-- 命令栏：左＝当前视图的动作，右＝筛选与页面级入口 -->
        <div class="explorer__commands">
          <div v-if="view === 'meeting'" class="meeting-files-view__actions">
            <button type="button" class="command-new" @click="goWorkbench">会议工作台</button>
            <button
              type="button"
              class="command-link"
              :disabled="activeMeeting?.status === 'archived' || busy"
              @click="openEdit"
            >
              编辑
            </button>
            <button
              type="button"
              class="command-link"
              :disabled="activeMeeting?.status === 'archived' || busy"
              @click="askArchive"
            >
              归档
            </button>
            <button
              type="button"
              class="command-link command-link--danger"
              :disabled="busy"
              @click="askDelete"
            >
              删除
            </button>
          </div>
          <button v-else type="button" class="command-new" @click="openCreate">
            <NavIcon name="plus" :size="14" aria-hidden="true" />
            新建会议
          </button>

          <div class="explorer__commands-right">
            <div
              v-if="view !== 'meeting'"
              class="status-chip-row"
              role="group"
              aria-label="会议状态筛选"
            >
              <button
                v-for="option in statusOptions"
                :key="option.value"
                type="button"
                class="status-chip"
                :class="{ 'status-chip--active': status === option.value }"
                :title="statusChipHint(option.value)"
                :aria-pressed="status === option.value"
                @click="setStatus(option.value)"
              >
                {{ option.label }}
              </button>
            </div>
            <button type="button" class="command-link" @click="onWorkspaceButton">
              <NavIcon name="folder" :size="14" aria-hidden="true" />
              {{ workspaceButtonLabel }}
            </button>
            <RouterLink class="command-link" :to="{ name: ROUTE_NAMES.templateManage }">
              <NavIcon name="grid" :size="14" aria-hidden="true" />
              模板中心
            </RouterLink>
          </div>
        </div>

        <!-- 内容区：文件夹 / 会议文件 -->
        <template v-if="view === 'meeting'">
          <SkeletonRows v-if="loading && items.length === 0" :rows="6" />
          <ErrorMessage v-else-if="error" :error="error" retryable @retry="load()" />
          <div v-else class="meeting-files-view">
            <LocalSyncBar
              v-if="activeMeeting"
              :meeting-id="activeMeeting.meeting_id"
              :meeting-title="activeMeeting.title"
              :readonly="activeMeeting.status === 'archived'"
            />
            <MeetingFilesPanel v-if="activeMeeting" :meeting-id="activeMeeting.meeting_id" />
          </div>
        </template>

        <template v-else>
          <SkeletonRows v-if="loading && items.length === 0" :rows="6" />
          <ErrorMessage v-else-if="error" :error="error" retryable @retry="load()" />
          <EmptyState v-else-if="showEmpty" :title="emptyTitle" :description="emptyDescription">
            <AppButton @click="openCreate">新建会议</AppButton>
          </EmptyState>

          <!-- 会议以列表行呈现：根目录额外给出分类归属 -->
          <MeetingTable
            v-else
            :meetings="activeFolderMeetings"
            :category-of="view === 'root' ? categoryNameOf : undefined"
            @open="enterMeeting"
            @generate="goGenerateMinutes"
          />
        </template>

        <!-- 状态栏 -->
        <p class="explorer__status">
          共 {{ pagination.total }} 场会议<template v-if="pagination.total > items.length">
            ，已显示 {{ items.length }} 场</template
          >
          <button
            v-if="pagination.total > items.length"
            type="button"
            class="explorer__status-more"
            :disabled="loading"
            @click="loadMoreMeetings"
          >
            加载更多
          </button>
        </p>
      </div>
    </div>

    <!-- 删除会议确认 -->
    <ConfirmDialog
      :open="showDeleteMeeting"
      title="删除会议"
      :message="`删除后会议「${deleteMeetingTarget?.title ?? ''}」及其资料、录音、纪要将不可恢复，确定删除吗？`"
      confirm-text="删除"
      danger
      :loading="deletingMeeting"
      @confirm="confirmDeleteMeeting"
      @cancel="showDeleteMeeting = false"
    />

    <!-- 删除分类确认 -->
    <ConfirmDialog
      :open="showDeleteCategory"
      title="删除分类"
      :message="`删除分类「${deleteCategoryTarget?.name ?? ''}」后，其中的会议将归入未分类，确定删除吗？`"
      confirm-text="删除分类"
      danger
      @confirm="confirmDeleteCategory"
      @cancel="showDeleteCategory = false"
    />

    <!-- 编辑会议（自会议文件列表进入） -->
    <MeetingFormDialog
      :open="showEdit"
      :meeting="editTarget"
      :loading="savingEdit"
      :error="editError"
      :categories="categories"
      @submit="submitEdit"
      @cancel="showEdit = false"
    />

    <!-- 归档会议确认 -->
    <ConfirmDialog
      :open="showArchive"
      title="归档会议"
      :message="`归档后「${activeMeeting?.title ?? ''}」将变为只读，确定归档吗？`"
      confirm-text="归档"
      :loading="archiving"
      @confirm="confirmArchive"
      @cancel="showArchive = false"
    />

    <!-- 新建会议窗口 -->
    <CreateMeetingDialog ref="createDialog" />
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import * as meetingsApi from '@/api/meetings'
import AppButton from '@/components/AppButton.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import CreateMeetingDialog from '@/components/CreateMeetingDialog.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import MeetingFilesPanel from '@/components/MeetingFilesPanel.vue'
import LocalSyncBar from '@/components/meetings/LocalSyncBar.vue'
import MeetingFormDialog, { type MeetingFormPayload } from '@/components/MeetingFormDialog.vue'
import CategoryTree, { type TreeCategory } from '@/components/meetings/CategoryTree.vue'
import MeetingTable from '@/components/meetings/MeetingTable.vue'
import NavIcon from '@/components/NavIcon.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useLocalWorkspace } from '@/composables/useLocalWorkspace'
import { useAsyncList } from '@/composables/useAsyncList'
import { useToast } from '@/composables/useToast'
import { resolveErrorMessage } from '@/utils/errors'
import { ROUTE_NAMES } from '@/constants/routeNames'
import type { Meeting, MeetingStatus } from '@/types/meeting'
import { meetingStatusMeta, type StatusMeta } from '@/utils/statusLabels'
import {
  assignCategory,
  categoryOf,
  createCategory,
  deleteCategory,
  loadCategories,
  renameCategory,
  type MeetingCategory,
} from '@/utils/meetingCategories'

type StatusFilter = MeetingStatus | ''
type ExplorerView = 'root' | 'category' | 'meeting'

const toast = useToast()
const router = useRouter()
const route = useRoute()
const ws = useLocalWorkspace()

const status = ref<StatusFilter>('')

const {
  items,
  pagination,
  loading,
  error,
  load: loadMeetings,
  loadMore,
} = useAsyncList<Meeting>({
  fetcher: ({ page, page_size }) =>
    meetingsApi.listMeetings({
      page,
      page_size,
      status: status.value || undefined,
    }),
  pageSize: 100,
})

/** 会议数超过一页时手动续页，而不是只显示前 100 场 */
function loadMoreMeetings(): void {
  void loadMore()
}

const categories = ref<MeetingCategory[]>([])
/** 分类数据版本：增删改后自增，驱动依赖 categoryOf（localStorage，非响应式）的计算属性重算 */
const categoryVersion = ref(0)

const view = ref<ExplorerView>('root')
const activeCategory = ref<MeetingCategory | null>(null)
const activeMeeting = ref<Meeting | null>(null)
const expandedIds = ref<string[]>([])

const searchQuery = ref('')

const showDeleteMeeting = ref(false)
const deleteMeetingTarget = ref<Meeting | null>(null)
const deletingMeeting = ref(false)

const showDeleteCategory = ref(false)
const deleteCategoryTarget = ref<MeetingCategory | null>(null)

/* 编辑 / 归档：会议文件列表页内的会议操作（原会议详情页能力） */
const showEdit = ref(false)
const editTarget = ref<Meeting | null>(null)
const savingEdit = ref(false)
const editError = ref<unknown>(null)
const showArchive = ref(false)
const archiving = ref(false)

const busy = computed(() => savingEdit.value || archiving.value || deletingMeeting.value)

function meetingBadgeMeta(status: MeetingStatus | undefined): StatusMeta {
  return meetingStatusMeta[status ?? 'scheduled']
}

/** 状态筛选说明：已安排 = 可编辑；已归档 = 只读 */
function statusChipHint(value: StatusFilter): string {
  if (value === 'archived') {
    return '已归档的会议为只读：不能导入资料、不能编辑，仅可查看与导出'
  }
  if (value === 'scheduled') {
    return '已安排的会议可正常编辑与导入资料'
  }
  return '查看全部会议'
}

const statusOptions: { value: StatusFilter; label: string }[] = [
  { value: '', label: '全部' },
  ...(Object.entries(meetingStatusMeta) as [MeetingStatus, StatusMeta][]).map(([value, meta]) => ({
    value,
    label: meta.label,
  })),
]

const searchActive = computed(() => searchQuery.value.trim().length > 0)

function matchesSearch(meeting: Meeting): boolean {
  const keyword = searchQuery.value.trim().toLowerCase()
  if (!keyword) {
    return true
  }
  return (
    meeting.title.toLowerCase().includes(keyword) ||
    (meeting.topic ?? '').toLowerCase().includes(keyword)
  )
}

const visibleMeetings = computed(() => items.value.filter(matchesSearch))

const uncategorized = computed(() => {
  void categoryVersion.value
  return visibleMeetings.value.filter((meeting) => !categoryOf(meeting.meeting_id))
})

const treeCategories = computed<TreeCategory[]>(() =>
  categories.value.map((category) => ({
    ...category,
    meetings: visibleMeetings.value.filter(
      (meeting) => categoryOf(meeting.meeting_id) === category.id,
    ),
  })),
)

/** 当前所在分类的会议（未分类 = activeCategory 为 null） */
const activeFolderMeetings = computed(() => {
  if (view.value === 'root') {
    // 根目录列出全部会议；分类筛选交给左侧目录树，中间不再重复放文件夹
    return visibleMeetings.value
  }
  if (!activeCategory.value) {
    return uncategorized.value
  }
  return visibleMeetings.value.filter(
    (meeting) => categoryOf(meeting.meeting_id) === activeCategory.value?.id,
  )
})

const activeCategoryLabel = computed(() => activeCategory.value?.name ?? '未分类')

/** 根目录列表里的分类归属：未归类的会议显示「未分类」 */
function categoryNameOf(meeting: Meeting): string {
  void categoryVersion.value
  const categoryId = categoryOf(meeting.meeting_id)
  return categories.value.find((category) => category.id === categoryId)?.name ?? '未分类'
}

const selectedKey = computed(() => {
  if (view.value === 'root') {
    return 'all'
  }
  return activeCategory.value ? `cat:${activeCategory.value.id}` : 'cat:uncategorized'
})

const showEmpty = computed(() => activeFolderMeetings.value.length === 0)

const emptyTitle = computed(() => {
  if (searchActive.value) {
    return '没有匹配的会议'
  }
  return view.value === 'root' ? '还没有会议' : '该分类下还没有会议'
})

const emptyDescription = computed(() => {
  if (searchActive.value) {
    return '换个关键词再试，或清除搜索查看全部会议。'
  }
  if (view.value === 'root') {
    return '从新建第一场会议开始：导入资料、生成纪要、跟进待办。'
  }
  return '在会议列表中选择会议，通过「编辑」把它归入此分类。'
})

/* ===== 树导航 ===== */
function ensureExpanded(id: string): void {
  if (!expandedIds.value.includes(id)) {
    expandedIds.value = [...expandedIds.value, id]
  }
}

function toggleCategory(id: string): void {
  expandedIds.value = expandedIds.value.includes(id)
    ? expandedIds.value.filter((item) => item !== id)
    : [...expandedIds.value, id]
}

/** 选中分类：右栏切换为该分类的会议卡片 */
function enterCategory(categoryId: string | null): void {
  activeMeeting.value = null
  activeCategory.value = categoryId
    ? (categories.value.find((item) => item.id === categoryId) ?? null)
    : null
  view.value = 'category'
  ensureExpanded(categoryId ?? 'uncategorized')
  syncQuery()
}

/** 点击会议（卡片或树子节点）：右栏切换为该会议的文件列表 */
function enterMeeting(meeting: Meeting): void {
  activeMeeting.value = meeting
  const categoryId = categoryOf(meeting.meeting_id)
  activeCategory.value = categoryId
    ? (categories.value.find((item) => item.id === categoryId) ?? null)
    : null
  view.value = 'meeting'
  ensureExpanded(categoryId ?? 'uncategorized')
  syncQuery()
}

function goRoot(): void {
  view.value = 'root'
  activeCategory.value = null
  activeMeeting.value = null
  syncQuery()
}

function goCategory(): void {
  activeMeeting.value = null
  view.value = 'category'
  syncQuery()
}

/** 地址栏「上一级」：会议 → 所在分类 → 根目录 */
function goUp(): void {
  if (view.value === 'meeting') {
    goCategory()
    return
  }
  if (view.value === 'category') {
    goRoot()
  }
}

/** 会议文件列表 → 会议工作台（资料预处理 / 录音转写 / 会后处理 3 卡片页） */
function goWorkbench(): void {
  if (!activeMeeting.value) {
    return
  }
  // 会议文件列表 → 会议工作台：直达资料预处理（跳过已移除的 3 卡片页）
  void router.push({
    name: ROUTE_NAMES.preprocess,
    query: { meetingId: activeMeeting.value.meeting_id },
  })
}

/** 表格行内「生成纪要」：直达该会议的纪要生成阶段页 */
function goGenerateMinutes(meeting: Meeting): void {
  void router.push({
    name: ROUTE_NAMES.minutesGenerate,
    query: { meetingId: meeting.meeting_id },
  })
}

/* ===== 会议操作（原会议详情页的编辑/归档/删除） ===== */
function openEdit(): void {
  if (!activeMeeting.value) {
    return
  }
  editTarget.value = activeMeeting.value
  editError.value = null
  showEdit.value = true
}

async function submitEdit(payload: MeetingFormPayload): Promise<void> {
  const target = editTarget.value
  if (!target) {
    return
  }
  savingEdit.value = true
  editError.value = null
  try {
    const updated = await meetingsApi.updateMeeting(target.meeting_id, {
      title: payload.title,
      topic: payload.topic,
      meeting_time: payload.meeting_time,
    })
    if (payload.categoryId !== undefined) {
      assignCategory(updated.meeting_id, payload.categoryId || null)
    }
    showEdit.value = false
    editTarget.value = null
    activeMeeting.value = updated
    // 本地同步：改名/换分类时，本地会议文件夹随之迁移（未连接本地文件夹时静默跳过）
    void ws.syncMeetingLocal(
      updated.meeting_id,
      updated.title,
      payload.categoryId ?? categoryOf(updated.meeting_id),
    )
    toast.success('会议信息已更新')
    await load()
    refreshCategories()
  } catch (caught) {
    editError.value = caught
  } finally {
    savingEdit.value = false
  }
}

function askArchive(): void {
  if (activeMeeting.value) {
    showArchive.value = true
  }
}

async function confirmArchive(): Promise<void> {
  if (!activeMeeting.value) {
    return
  }
  archiving.value = true
  try {
    activeMeeting.value = await meetingsApi.archiveMeeting(activeMeeting.value.meeting_id)
    showArchive.value = false
    toast.success('会议已归档')
    await load()
  } catch (caught) {
    toast.error(resolveErrorMessage(caught, '归档失败，请稍后重试'))
  } finally {
    archiving.value = false
  }
}

function askDelete(): void {
  if (activeMeeting.value) {
    askDeleteMeeting(activeMeeting.value)
  }
}

/**
 * 深链：/meetings?meeting=<id> 直接打开该会议的文件列表（主页「我的会议」、任务跳转用）。
 * 进入后补全所属分类，保证面包屑为 会议管理 > 分类 > 会议。
 */
async function openFromQuery(): Promise<void> {
  const meetingId = String(route.query.meeting ?? '')
  if (!meetingId) {
    return
  }
  try {
    const meeting = await meetingsApi.getMeeting(meetingId)
    enterMeeting(meeting)
  } catch {
    toast.error('会议不存在或无权访问')
    goRoot()
  }
}

/* ===== 视图地址栏化：文件夹 / 会议都写进 URL，刷新后停在原位置 ===== */

/** 把当前视图写回 URL：?folder=<分类 id 或 uncategorized>&meeting=<会议 id> */
function syncQuery(): void {
  const query: Record<string, string> = { ...(route.query as Record<string, string>) }
  if (view.value === 'meeting' && activeMeeting.value) {
    query.meeting = activeMeeting.value.meeting_id
  } else {
    delete query.meeting
  }
  if (view.value === 'root') {
    delete query.folder
  } else {
    query.folder = activeCategory.value?.id ?? 'uncategorized'
  }
  const sameAsRoute =
    String(route.query.meeting ?? '') === (query.meeting ?? '') &&
    String(route.query.folder ?? '') === (query.folder ?? '')
  if (sameAsRoute) {
    return
  }
  void router.replace({ query })
}

/** 按 URL 还原视图（刷新、前进后退、外部深链共用） */
async function restoreFromQuery(): Promise<void> {
  const meetingId = String(route.query.meeting ?? '')
  const folder = String(route.query.folder ?? '')
  if (meetingId) {
    const cached = items.value.find((item) => item.meeting_id === meetingId)
    if (cached) {
      enterMeeting(cached)
      return
    }
    await openFromQuery()
    return
  }
  if (folder) {
    enterCategory(folder === 'uncategorized' ? null : folder)
    return
  }
  goRoot()
}

async function load(): Promise<void> {
  await loadMeetings(1)
}

function refreshCategories(): void {
  categories.value = loadCategories()
  categoryVersion.value += 1
}

function setStatus(next: StatusFilter): void {
  if (status.value === next) {
    return
  }
  status.value = next
  void load()
}

const createDialog = ref<InstanceType<typeof CreateMeetingDialog> | null>(null)

function openCreate(): void {
  // 新建统一走创建会议窗口（弹窗），创建完成后进入会议流程页
  createDialog.value?.open()
}

function askDeleteMeeting(meeting: Meeting): void {
  deleteMeetingTarget.value = meeting
  showDeleteMeeting.value = true
}

async function confirmDeleteMeeting(): Promise<void> {
  const target = deleteMeetingTarget.value
  if (!target) {
    return
  }
  deletingMeeting.value = true
  try {
    await meetingsApi.deleteMeeting(target.meeting_id)
    // 本地同步：删除会议文件夹（未连接本地文件夹时静默跳过）
    void ws.deleteMeetingLocal(target.meeting_id, target.title)
    assignCategory(target.meeting_id, null)
    showDeleteMeeting.value = false
    deleteMeetingTarget.value = null
    toast.success('会议已删除')
    // 若删除的是当前正在查看的会议，退回所在分类视图
    if (activeMeeting.value?.meeting_id === target.meeting_id) {
      goCategory()
    }
    await load()
  } catch (caught) {
    toast.error(resolveErrorMessage(caught, '删除失败，请稍后重试'))
  } finally {
    deletingMeeting.value = false
  }
}

function askDeleteCategory(folder: { id: string; name: string }): void {
  deleteCategoryTarget.value = { id: folder.id, name: folder.name, createdAt: '' }
  showDeleteCategory.value = true
}

function confirmDeleteCategory(): void {
  const target = deleteCategoryTarget.value
  if (!target) {
    return
  }
  // 先收集该分类下的会议（删除后归属信息就没了），用于本地文件夹上移同步
  const meetingsInCategory = visibleMeetings.value
    .filter((meeting) => categoryOf(meeting.meeting_id) === target.id)
    .map((meeting) => ({ meetingId: meeting.meeting_id, title: meeting.title }))
  deleteCategory(target.id)
  // 本地同步：分类下会议文件夹上移一层 <分类>/<会议> → <会议>（与「归入未分类」一致）
  void ws.demoteCategoryLocal(target.name, meetingsInCategory)
  expandedIds.value = expandedIds.value.filter((id) => id !== target.id)
  // 若删除的是当前所在分类，退回根视图
  if (activeCategory.value?.id === target.id) {
    goRoot()
  }
  showDeleteCategory.value = false
  deleteCategoryTarget.value = null
  refreshCategories()
  toast.success('分类已删除，其中会议已归入未分类')
}

/** 树内重命名分类（更多菜单 → 重命名） */
function renameTreeCategory(categoryId: string, name: string): void {
  const renamed = renameCategory(categoryId, name)
  if (!renamed) {
    return
  }
  refreshCategories()
  // 本地同步：创建新命名的分类文件夹（FSA 无 rename，旧文件夹保留，下次同步按新名建）
  void ws.syncCategoryFolder(renamed.name)
  toast.success(`分类已重命名为「${renamed.name}」`)
}

/** 树底「＋ 新建分类」 */
function createTreeCategory(name: string): void {
  const created = createCategory(name)
  refreshCategories()
  ensureExpanded(created.id)
  // 本地同步：新建分类 → 本地授权目录创建同名文件夹（未连接时静默跳过）
  void ws.syncCategoryFolder(created.name)
  toast.success(`分类「${created.name}」已创建`)
}

function onWorkspaceButton(): void {
  if (ws.status.value === 'needs-permission') {
    void onRestore()
    return
  }
  void onConnect()
}

// 未配置（或浏览器不支持）时展示「本地文件夹配置」，已配置后展示「修改文件夹配置」
const workspaceButtonLabel = computed(() =>
  ws.status.value === 'connected' || ws.status.value === 'needs-permission'
    ? '修改文件夹配置'
    : '本地文件夹配置',
)

async function onConnect(): Promise<void> {
  const connected = await ws.connect()
  // 连接成功不弹提示，页面顶部的工作区状态条已展示连接状态
  if (!connected && ws.status.value === 'unconfigured') {
    toast.error('未选择文件夹')
  }
}

async function onRestore(): Promise<void> {
  const restored = await ws.restore()
  if (restored) {
    toast.success('本地文件夹访问已恢复')
  } else {
    toast.error('未能恢复访问权限')
  }
}

onMounted(() => {
  refreshCategories()
  void load().then(() => restoreFromQuery())
})

// 地址栏变化（刷新、前进后退、外部深链）时还原到对应视图
watch(
  () => [route.query.meeting, route.query.folder],
  () => {
    void restoreFromQuery()
  },
)
</script>

<style scoped>
.meeting-manage {
  display: flex;
  gap: 0;
  min-height: calc(100vh - 56px);
}

/* ===== 左侧：会议目录（取代全局侧边栏） ===== */
.meeting-split {
  display: flex;
  align-items: stretch;
  flex: 1;
  min-width: 0;
}

.meeting-split__side {
  position: sticky;
  top: 56px;
  display: flex;
  flex: 0 0 15.5rem;
  flex-direction: column;
  gap: var(--space-2);
  align-self: flex-start;
  width: 15.5rem;
  height: calc(100vh - 56px);
  padding: var(--space-3) var(--space-3) var(--space-4);
  overflow-y: auto;
  background: rgba(255, 255, 255, 0.5);
  backdrop-filter: blur(26px) saturate(140%);
  border-right: 1px solid rgba(255, 255, 255, 0.6);
}

.meeting-split__side-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--space-2) var(--space-2);
}

.meeting-split__side-title {
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 600;
  letter-spacing: 0.04em;
}

.meeting-split__main {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--space-2);
  min-width: 0;
  padding: var(--space-3) var(--space-4) var(--space-2);
  background-color: rgba(255, 255, 255, 0.88);
  /* 会议页是一整张纸：顶部一层柔光，右下角一枚极淡的日历线稿作点缀 */
  background-image:
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200' fill='none'%3E%3Cg stroke='%232f6bf2' stroke-width='1.1' stroke-linecap='round'%3E%3Crect x='30' y='44' width='140' height='126' rx='12' stroke-opacity='0.15'/%3E%3Cpath d='M30 76h140' stroke-opacity='0.15'/%3E%3Cpath d='M70 32v26M130 32v26' stroke-opacity='0.15'/%3E%3Ccircle cx='62' cy='104' r='3.4' stroke-opacity='0.09'/%3E%3Ccircle cx='100' cy='104' r='3.4' stroke-opacity='0.09'/%3E%3Ccircle cx='138' cy='104' r='3.4' stroke-opacity='0.07'/%3E%3Ccircle cx='62' cy='136' r='3.4' stroke-opacity='0.07'/%3E%3Ccircle cx='100' cy='136' r='3.4' stroke-opacity='0.07'/%3E%3C/g%3E%3Ccircle cx='100' cy='104' r='3.4' fill='%232f6bf2' fill-opacity='0.3'/%3E%3C/svg%3E"),
    linear-gradient(180deg, rgba(255, 255, 255, 0.5), rgba(255, 255, 255, 0) 8rem);
  background-repeat: no-repeat, no-repeat;
  background-position: right 4.5rem bottom 3.5rem, top left;
  background-size: 13rem auto, 100% 8rem;
}

/* ===== 地址栏：上一级 + 路径 + 搜索 ===== */
.explorer__address {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.address-bar {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 2px;
  min-width: 0;
  min-height: 2.1rem;
  padding: 0 0.4rem 0 0.15rem;
  background: var(--color-surface-muted);
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.address-bar:focus-within {
  background: var(--color-surface);
  border-color: var(--color-primary);
  box-shadow: var(--focus-ring);
}

.address-bar__nav {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.7rem;
  height: 1.7rem;
  color: var(--color-muted-foreground);
  background: transparent;
  border: 0;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.address-bar__nav:hover:not(:disabled) {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.address-bar__nav:disabled {
  opacity: 0.35;
  cursor: default;
}

.address-bar__up {
  transform: rotate(-90deg);
}

.address-bar__icon {
  display: inline-flex;
  margin: 0 2px;
  color: var(--color-primary);
}

.address-bar__path {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 2px;
  min-width: 0;
  font-size: 0.8125rem;
}

.address-bar__sep {
  color: var(--color-subtle-foreground);
}

.address-bar__badge {
  margin-left: var(--space-2);
}

.meeting-toolbar__crumb {
  padding: 0.1rem 0.25rem;
  color: var(--color-muted-foreground);
  font: inherit;
  font-size: 0.8125rem;
  background: transparent;
  border: 0;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.meeting-toolbar__crumb:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.meeting-toolbar__current {
  overflow: hidden;
  color: var(--color-foreground);
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ===== 命令栏 ===== */
.explorer__commands {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  padding-bottom: var(--space-2);
  border-bottom: 1px solid var(--color-border);
}

/* 命令栏的「新建会议」：像资源管理器的平铺命令，不用实心主按钮 */
.command-new {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 4px;
  min-height: 1.9rem;
  padding: 0 0.65rem;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 650;
  white-space: nowrap;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.command-new:hover {
  background: var(--color-primary-soft);
}

.explorer__commands-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin-left: auto;
}

.command-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 1.9rem;
  padding: 0 0.55rem;
  color: var(--color-muted-foreground);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  text-decoration: none;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    color var(--transition-fast),
    background var(--transition-fast);
}

.command-link:hover:not(:disabled) {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.command-link:disabled {
  opacity: 0.45;
  cursor: default;
}

.command-link--danger {
  color: var(--color-danger, #c5292a);
}

.command-link--danger:hover:not(:disabled) {
  color: var(--color-danger, #c5292a);
  background: var(--color-danger-soft, #fdeceb);
}

.meeting-panel__state {
  display: flex;
  justify-content: center;
  padding: var(--space-6);
}

/* 状态筛选胶囊 */
.status-chip-row {
  display: flex;
  gap: 2px;
  padding: 2px;
  background: var(--color-surface-muted);
  border-radius: var(--radius-pill);
}

.status-chip {
  padding: 0.25rem 0.7rem;
  color: var(--color-muted-foreground);
  font: inherit;
  font-size: var(--text-xs);
  font-weight: 600;
  background: transparent;
  border: 0;
  border-radius: var(--radius-pill);
  cursor: pointer;
  transition:
    color var(--transition-fast),
    background var(--transition-fast);
}

.status-chip--active {
  color: var(--color-primary-strong);
  background: var(--color-surface);
  box-shadow: 0 1px 2px rgba(15, 35, 70, 0.06);
}

/* 搜索框 */
.search-box {
  position: relative;
  display: inline-flex;
  flex: 0 0 14rem;
  align-items: center;
}

.search-box__icon {
  position: absolute;
  left: 0.65rem;
  display: inline-flex;
  color: var(--color-muted-foreground);
  pointer-events: none;
}

.search-box__input {
  width: 100%;
  min-height: 2.1rem;
  padding: 0 var(--space-3) 0 2.2rem;
  color: var(--color-foreground);
  font: inherit;
  font-size: 0.8125rem;
  background: var(--color-surface-muted);
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.search-box__input:focus {
  outline: none;
  background: var(--color-surface);
  border-color: var(--color-primary);
  box-shadow: var(--focus-ring);
}

/* 会议文件视图 */
.meeting-files-view {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.meeting-files-view__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1);
}

/* ===== 状态栏 ===== */
.explorer__status {
  margin: auto 0 0;
  padding-top: var(--space-2);
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-variant-numeric: tabular-nums;
  border-top: 1px solid var(--color-border);
}

/* 续页：状态栏里的一枚安静文字按钮 */
.explorer__status-more {
  margin-left: var(--space-2);
  padding: 0 0.4rem;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: var(--text-xs);
  font-weight: 600;
  background: transparent;
  border: 0;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.explorer__status-more:hover:not(:disabled) {
  background: var(--color-primary-soft);
}

.explorer__status-more:disabled {
  color: var(--color-subtle-foreground);
  cursor: default;
}

/* ===== 响应式 ===== */
@media (max-width: 900px) {
  .meeting-manage {
    min-height: 0;
  }

  .meeting-split {
    flex-direction: column;
  }

  .meeting-split__side {
    position: static;
    flex: 0 0 auto;
    width: 100%;
    max-height: 14rem;
    height: auto;
    padding: var(--space-2) var(--space-3);
    border-right: 0;
    border-bottom: 1px solid var(--color-border);
  }

  .meeting-split__main {
    padding: var(--space-3) var(--space-3) var(--space-2);
  }
}

@media (max-width: 640px) {
  /* 窄屏：搜索独占一行 */
  .explorer__address {
    flex-wrap: wrap;
  }

  .search-box {
    flex: 1 1 100%;
    order: 2;
  }
}
</style>

