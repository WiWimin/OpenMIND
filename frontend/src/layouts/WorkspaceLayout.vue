<template>
  <div class="workspace">
    <AppBackdrop :variant="backdropVariant" />

    <header class="workspace__topbar">
      <RouterLink class="workspace__brand" :to="{ name: ROUTE_NAMES.dashboard }">
        <img class="workspace__mark" :src="logoUrl" alt="" aria-hidden="true" draggable="false" />
        <span class="workspace__wordmark">OpenMIND</span>
      </RouterLink>

      <nav class="workspace__topnav" aria-label="一级导航">
        <RouterLink
          v-for="module in navModules"
          :key="module.key"
          class="workspace__topnav-link"
          :to="{ name: module.routeName }"
        >
          <NavIcon class="workspace__topnav-icon" :name="module.icon" :size="16" />
          {{ module.label }}
        </RouterLink>
      </nav>

      <!-- 新建会议：独立按钮，弹出创建窗口 -->
      <button type="button" class="workspace__new-btn" @click="openCreate">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M12 5v14M5 12h14"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          />
        </svg>
        新建会议
      </button>

      <div class="workspace__topbar-divider" />

      <!-- 快速搜索（Ctrl+K） -->
      <button
        type="button"
        class="workspace__search-trigger"
        aria-label="快速搜索"
        @click="openSearch"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.6" />
          <path
            d="m16 16 4.5 4.5"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
          />
        </svg>
        <span class="workspace__search-text">搜索或跳转…</span>
        <kbd class="workspace__search-hint">Ctrl K</kbd>
      </button>

      <div class="workspace__topbar-actions">
        <!-- 消息提醒：真实下拉面板（待办任务 + 即将开始的会议） -->
        <div ref="noticeEl" class="workspace__notice">
          <button
            type="button"
            class="workspace__notice-btn"
            aria-label="消息提醒"
            aria-haspopup="true"
            :aria-expanded="noticeOpen"
            :title="noticeTitle"
            @click="toggleNotice"
          >
            <NavIcon name="bell" :size="19" />
            <span v-if="noticeCount > 0" class="workspace__notice-badge">
              {{ noticeCount > 99 ? '99+' : noticeCount }}
            </span>
          </button>

          <div
            v-if="noticeOpen"
            class="workspace__notice-panel"
            role="menu"
            aria-label="消息提醒面板"
          >
            <p class="workspace__notice-head">提醒</p>

            <div v-if="noticeError" class="workspace__notice-error" role="alert">
              <p class="workspace__notice-error-text">提醒加载失败，请检查网络后重试。</p>
              <button type="button" class="workspace__notice-retry" @click="refreshNotices">
                重试
              </button>
            </div>
            <template v-else>
            <div class="workspace__notice-group">
              <p class="workspace__notice-group-title">
                待办任务
                <span v-if="noticeTodo > 0" class="workspace__notice-count">{{ noticeTodo }}</span>
              </p>
              <template v-if="noticeTodoItems.length > 0">
                <button
                  v-for="task in noticeTodoItems"
                  :key="task.task_id"
                  type="button"
                  class="workspace__notice-item"
                  role="menuitem"
                  @click="goNoticeTasks"
                >
                  <span class="workspace__notice-item-icon" aria-hidden="true">
                    <NavIcon name="tasks" :size="14" />
                  </span>
                  <span class="workspace__notice-item-main">
                    <span class="workspace__notice-item-label">{{ task.title }}</span>
                    <span
                      class="workspace__notice-item-hint"
                      :class="{ 'workspace__notice-item-hint--danger': isTaskOverdue(task) }"
                    >
                      {{ taskDueLabel(task) }}
                    </span>
                  </span>
                </button>
              </template>
              <p v-else class="workspace__notice-empty">暂无待办任务</p>
            </div>

            <div class="workspace__notice-group">
              <p class="workspace__notice-group-title">
                已安排会议
                <span v-if="noticeScheduled > 0" class="workspace__notice-count">
                  {{ noticeScheduled }}
                </span>
              </p>
              <template v-if="noticeScheduledItems.length > 0">
                <button
                  v-for="meeting in noticeScheduledItems"
                  :key="meeting.meeting_id"
                  type="button"
                  class="workspace__notice-item"
                  role="menuitem"
                  @click="goNoticeMeeting(meeting)"
                >
                  <span
                    class="workspace__notice-item-icon workspace__notice-item-icon--soft"
                    aria-hidden="true"
                  >
                    <NavIcon name="calendar" :size="14" />
                  </span>
                  <span class="workspace__notice-item-main">
                    <span class="workspace__notice-item-label">{{ meeting.title }}</span>
                    <span class="workspace__notice-item-hint">
                      {{
                        meeting.meeting_time ? formatNoticeTime(meeting.meeting_time) : '时间未设置'
                      }}
                    </span>
                  </span>
                </button>
              </template>
              <p v-else class="workspace__notice-empty">暂无已安排会议</p>
            </div>

            <button
              type="button"
              class="workspace__notice-more"
              role="menuitem"
              @click="goNoticeTasks"
            >
              查看全部任务
              <NavIcon name="chevron" :size="13" />
            </button>
            </template>
          </div>
        </div>

        <details ref="menuEl" class="workspace__account">
          <summary class="workspace__account-summary" aria-label="账户菜单">
            <span class="workspace__avatar" aria-hidden="true">{{ initial }}</span>
            <span class="workspace__user">{{ auth.user?.name ?? '当前用户' }}</span>
            <svg
              class="workspace__chevron"
              viewBox="0 0 16 16"
              width="12"
              height="12"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="m4 6 4 4 4-4"
                stroke="currentColor"
                stroke-width="1.6"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </summary>
          <div class="workspace__menu" role="menu" aria-label="账户菜单">
            <p class="workspace__menu-head workspace__menu-head--user">
              <span class="workspace__avatar workspace__avatar--lg" aria-hidden="true">
                {{ initial }}
              </span>
              <span class="workspace__menu-head-copy">
                <strong>{{ auth.user?.name ?? '当前用户' }}</strong>
                <span>个人工作区</span>
              </span>
            </p>
            <!-- 设置入口：侧栏隐藏的页面（会议管理/任务管理）也能从这里进入 -->
            <button
              type="button"
              class="workspace__menu-item"
              role="menuitem"
              @click="openSettingsPanel('model')"
            >
              <NavIcon class="workspace__menu-icon" name="cpu" :size="15" />
              模型配置
            </button>
            <button
              type="button"
              class="workspace__menu-item"
              role="menuitem"
              @click="openSettingsPanel('memory')"
            >
              <NavIcon class="workspace__menu-icon" name="user" :size="15" />
              记忆中心
            </button>
            <button
              type="button"
              class="workspace__menu-item"
              role="menuitem"
              @click="openSettingsPanel('knowledge')"
            >
              <NavIcon class="workspace__menu-icon" name="book" :size="15" />
              知识库
            </button>
            <div class="workspace__menu-divider" role="separator" />
            <button
              type="button"
              class="workspace__menu-item workspace__menu-item--danger"
              role="menuitem"
              :disabled="isLoggingOut"
              @click="handleLogout"
            >
              {{ isLoggingOut ? '退出中…' : '退出登录' }}
            </button>
          </div>
        </details>
      </div>
    </header>

    <div class="workspace__body">
      <aside
        v-if="showAside"
        class="workspace__aside"
        :class="{ 'workspace__aside--collapsed': asideCollapsed }"
      >
        <button
          type="button"
          class="workspace__aside-toggle"
          :title="asideCollapsed ? '展开导航栏' : '收起导航栏'"
          :aria-expanded="!asideCollapsed"
          @click="toggleAside"
        >
          <svg viewBox="0 0 24 24" width="15" height="15" fill="none" aria-hidden="true">
            <path
              d="M9 5.5 15.5 12 9 18.5"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          <span v-if="!asideCollapsed">收起导航</span>
        </button>

        <nav class="workspace__quicknav" aria-label="侧边导航">
          <template v-for="link in sideLinks" :key="link.label">
            <!-- 跨路由链接：RouterLink -->
            <RouterLink
              v-if="link.routeName"
              class="workspace__quick-link"
              :class="{ 'workspace__quick-link--active': isSideActive(link) }"
              :title="asideCollapsed ? link.label : undefined"
              :to="sideLinkTarget(link)"
            >
              <NavIcon class="workspace__quick-icon" :name="link.icon" :size="17" />
              <span class="workspace__quick-label">{{ link.label }}</span>
            </RouterLink>
            <!-- 页内锚点 / 筛选：button 触发 router.replace -->
            <button
              v-else
              type="button"
              class="workspace__quick-link"
              :class="{ 'workspace__quick-link--active': isSideActive(link) }"
              :title="asideCollapsed ? link.label : undefined"
              @click="onSideClick(link)"
            >
              <NavIcon class="workspace__quick-icon" :name="link.icon" :size="17" />
              <span class="workspace__quick-label">{{ link.label }}</span>
            </button>
          </template>
        </nav>

        <div class="workspace__aside-foot">
          <details ref="settingsEl" class="workspace__settings">
            <summary class="workspace__settings-summary" aria-label="设置菜单" title="设置">
              <NavIcon name="settings" :size="17" />
              <span>设置</span>
            </summary>
            <div class="workspace__menu workspace__menu--up" role="menu" aria-label="设置菜单">
              <button
                type="button"
                class="workspace__menu-item"
                role="menuitem"
                @click="openSettingsPanel('model')"
              >
                <NavIcon class="workspace__menu-icon" name="cpu" :size="15" />
                模型配置
              </button>
              <button
                type="button"
                class="workspace__menu-item"
                role="menuitem"
                @click="openSettingsPanel('memory')"
              >
                <NavIcon class="workspace__menu-icon" name="user" :size="15" />
                记忆中心
              </button>
              <button
                type="button"
                class="workspace__menu-item"
                role="menuitem"
                @click="openSettingsPanel('knowledge')"
              >
                <NavIcon class="workspace__menu-icon" name="book" :size="15" />
                知识库
              </button>
            </div>
          </details>
          <span class="workspace__version">v{{ appVersion }}</span>
        </div>
      </aside>

      <main
        class="workspace__main"
        :class="{
          'workspace__main--fill': route.meta.module === 'new-meeting',
          'workspace__main--flush': route.name === ROUTE_NAMES.meetings,
        }"
      >
        <div class="workspace__content">
          <!-- 不用 Transition/out-in：离场过渡若未结束（卸载钩子抛错、transitionend 丢失）
               会永久卡住内容区，表现为“路由与侧栏已切换、中间仍是旧页面”。
               页面切换改为即时渲染 + 入场纯 CSS 动画，任何情况下都不阻塞路由。 -->
          <RouterView v-slot="{ Component }">
            <component :is="Component" :key="route.path" />
          </RouterView>
        </div>
      </main>
    </div>

    <ModelConfigDialog :open="activePanel === 'model'" @close="closePanel()" />
    <MemoryDialog :open="activePanel === 'memory'" @close="closePanel()" />
    <KnowledgeDialog :open="activePanel === 'knowledge'" @close="closePanel()" />

    <!-- 首次登录引导：先设置记忆中心，再绑定本地文件夹；走完一次后不再弹出 -->
    <MemoryDialog
      v-if="onboardingStep === 'memory'"
      :open="true"
      stepper
      @next="advanceFromMemory"
      @close="advanceFromMemory"
    />
    <WorkspaceSetupDialog
      v-if="onboardingStep === 'workspace'"
      :open="true"
      @close="finishOnboarding"
    />

    <CreateMeetingDialog ref="createDialog" />

    <!-- Ctrl+K 命令面板：页面跳转 / 动作 / 会议直达 -->
    <CommandPalette
      :open="paletteOpen"
      @close="paletteOpen = false"
      @create-meeting="openCreate"
      @open-panel="openPanel"
    />

    <ToastHost />
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { version as appVersion } from '../../package.json'
import { listMeetings } from '@/api/meetings'
import { listTasks } from '@/api/tasks'
import CommandPalette from '@/components/CommandPalette.vue'
import KnowledgeDialog from '@/components/settings/KnowledgeDialog.vue'
import MemoryDialog from '@/components/settings/MemoryDialog.vue'
import ModelConfigDialog from '@/components/settings/ModelConfigDialog.vue'
import WorkspaceSetupDialog from '@/components/settings/WorkspaceSetupDialog.vue'
import CreateMeetingDialog from '@/components/CreateMeetingDialog.vue'
import NavIcon from '@/components/NavIcon.vue'
import AppBackdrop from '@/components/AppBackdrop.vue'
import ToastHost from '@/components/ToastHost.vue'
import logoUrl from '@/assets/logo-bird.png'
import { NAV_MODULES, SIDE_GROUPS, sideGroupForRoute, type SideLink } from '@/constants/navigation'
import { ROUTE_NAMES } from '@/constants/routeNames'
import { useAuthStore } from '@/stores/auth'
import { useSettingsPanels } from '@/composables/useSettingsPanels'
import { isOnboardingDone, markOnboardingDone } from '@/utils/onboarding'
import type { Meeting } from '@/types/meeting'
import type { PersonalTask } from '@/types/task'
import { formatDateTime, isOverdueByDueDate } from '@/utils/datetime'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const { activePanel, openPanel, closePanel } = useSettingsPanels()

// 页面底色统一，母题与落款字随模块切换
const backdropVariant = computed<'home' | 'meetings' | 'tasks' | 'workflow'>(() => {
  const name = String(route.name ?? '')
  if (name === ROUTE_NAMES.dashboard || name === ROUTE_NAMES.root) return 'home'
  if (name === ROUTE_NAMES.tasks || name === ROUTE_NAMES.taskArchive) return 'tasks'
  if (name === ROUTE_NAMES.preprocess || name === ROUTE_NAMES.asr || name === ROUTE_NAMES.minutesGenerate) {
    return 'workflow'
  }
  return 'meetings'
})

// 首次登录引导：记忆中心 → 本地文件夹配置，仅对未走完引导的账号弹出一次
type OnboardingStep = 'idle' | 'memory' | 'workspace'
const onboardingStep = ref<OnboardingStep>('idle')

function beginOnboardingIfNeeded(userId: string | null | undefined): void {
  if (userId && !isOnboardingDone(userId)) {
    onboardingStep.value = 'memory'
  } else {
    onboardingStep.value = 'idle'
  }
}

function advanceFromMemory(): void {
  onboardingStep.value = 'workspace'
}

function finishOnboarding(): void {
  markOnboardingDone(auth.user?.user_id)
  onboardingStep.value = 'idle'
}

function openSettingsPanel(panel: 'model' | 'memory' | 'knowledge'): void {
  closeMenus()
  openPanel(panel)
}

// 顶部「新建会议」：弹出创建会议窗口（与主页/会议管理/阶段页共用同一弹窗）
const createDialog = ref<InstanceType<typeof CreateMeetingDialog> | null>(null)

function openCreate(): void {
  closeMenus()
  createDialog.value?.open()
}
const menuEl = ref<HTMLDetailsElement | null>(null)
const settingsEl = ref<HTMLDetailsElement | null>(null)
const isLoggingOut = ref(false)

// 左侧导航栏折叠：默认展开，点击收起按钮隐藏；选择记忆在本地（无记录时默认展开）
const ASIDE_COLLAPSED_KEY = 'openmind.asideCollapsed'
const asideCollapsed = ref(readAsideCollapsed())

function readAsideCollapsed(): boolean {
  try {
    const stored = window.localStorage.getItem(ASIDE_COLLAPSED_KEY)
    // 无本地记录（首次访问）时默认展开；有记录时按上次选择恢复
    return stored === null ? false : stored === '1'
  } catch {
    return false
  }
}

function toggleAside(): void {
  asideCollapsed.value = !asideCollapsed.value
  try {
    window.localStorage.setItem(ASIDE_COLLAPSED_KEY, asideCollapsed.value ? '1' : '0')
  } catch {
    // 本地存储不可用时仅本次会话内生效
  }
}

const initial = computed(() => (auth.user?.name ?? '?').slice(0, 1).toUpperCase())

// 侧边栏只展示当前一级归属下的二级菜单
const sideLinks = computed<SideLink[]>(
  () => SIDE_GROUPS[sideGroupForRoute(route.name ? String(route.name) : undefined)],
)

// 会议管理页与任务管理页都不与全局侧边栏并排：前者自带会议目录，后者把筛选移进页内
const ASIDE_HIDDEN_ROUTES: string[] = [ROUTE_NAMES.meetings, ROUTE_NAMES.tasks]
const showAside = computed(() => !ASIDE_HIDDEN_ROUTES.includes(String(route.name)))

// 侧边栏高亮：按路由 + 筛选/锚点匹配
function isSideActive(link: SideLink): boolean {
  if (!route.name || !link.match.includes(String(route.name))) {
    return false
  }
  // 筛选类：按 query.status 匹配
  if (link.filter !== undefined) {
    return String(route.query.status ?? '') === link.filter
  }
  // 锚点类：按 hash 匹配
  if (link.anchor) {
    return route.hash === `#${link.anchor}`
  }
  return true
}

// 新建会议流程的三个步骤：在步骤之间切换时必须带上当前会议，否则会被换成另一场会议
const WORKFLOW_ROUTES: string[] = [
  ROUTE_NAMES.preprocess,
  ROUTE_NAMES.asr,
  ROUTE_NAMES.minutesGenerate,
]

/** 侧边栏链接目标：流程内互跳时保留 ?meetingId=，其他入口保持原样 */
function sideLinkTarget(link: SideLink): RouteLocationRaw {
  const current = String(route.name ?? '')
  const meetingId = String(route.query.meetingId ?? '')
  if (
    meetingId &&
    WORKFLOW_ROUTES.includes(current) &&
    WORKFLOW_ROUTES.includes(String(link.routeName))
  ) {
    return { name: link.routeName, query: { meetingId } }
  }
  return { name: link.routeName as string }
}

// 页内导航点击：锚点滚动 or 状态筛选（不跨路由）
function onSideClick(link: SideLink): void {
  if (link.anchor) {
    void router.replace({ hash: `#${link.anchor}` })
  } else if (link.filter !== undefined) {
    void router.replace({ query: { status: link.filter }, hash: '' })
  }
}

// 消息提醒：真实下拉面板（待办任务 + 已安排会议），点击条目跳转对应页面
const noticeEl = ref<HTMLElement | null>(null)
const noticeOpen = ref(false)
const noticeTodoItems = ref<PersonalTask[]>([])
const noticeScheduledItems = ref<Meeting[]>([])

const noticeTitle = computed(() => {
  const todo = noticeTodo.value
  const scheduled = noticeScheduled.value
  if (todo + scheduled === 0) {
    return '消息提醒'
  }
  return `消息提醒：${todo} 项待办 · ${scheduled} 场已安排会议`
})

function toggleNotice(): void {
  noticeOpen.value = !noticeOpen.value
}

function closeNotice(): void {
  noticeOpen.value = false
}

function isTaskOverdue(task: PersonalTask): boolean {
  return isOverdueByDueDate(task.due_date)
}

function taskDueLabel(task: PersonalTask): string {
  if (isTaskOverdue(task)) {
    return '已逾期'
  }
  return task.due_date ? `截止 ${task.due_date}` : '未设置截止时间'
}

function formatNoticeTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return formatDateTime(value)
}

function goNoticeTasks(): void {
  closeNotice()
  void router.push({ name: ROUTE_NAMES.tasks })
}

function goNoticeMeeting(meeting: Meeting): void {
  closeNotice()
  void router.push({
    name: ROUTE_NAMES.preprocess,
    query: { meetingId: meeting.meeting_id },
  })
}

function onDocumentClick(event: MouseEvent): void {
  if (noticeOpen.value && noticeEl.value && !noticeEl.value.contains(event.target as Node)) {
    closeNotice()
  }
}

// 快速搜索：Ctrl+K 或点击顶栏触发器打开命令面板
const paletteOpen = ref(false)

function openSearch(): void {
  paletteOpen.value = true
}

function onDocumentKeydown(event: KeyboardEvent): void {
  // Ctrl/Cmd+K：全局命令面板（输入框聚焦时同样可用）
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    paletteOpen.value = true
    return
  }
  if (event.key === 'Escape' && noticeOpen.value) {
    closeNotice()
  }
}

// 顶部导航：排除系统设置和新建会议（新建会议独立渲染为按钮）
const navModules = NAV_MODULES.filter(
  (module) => module.key !== 'system' && module.key !== 'new-meeting',
)

const noticeTodo = ref(0)
const noticeScheduled = ref(0)
const noticeCount = computed(() => noticeTodo.value + noticeScheduled.value)
const noticeError = ref(false)

async function refreshNotices(): Promise<void> {
  try {
    const [todo, scheduled] = await Promise.all([
      listTasks({ status: 'todo', page: 1, page_size: 5 }),
      listMeetings({ status: 'scheduled', page: 1, page_size: 5 }),
    ])
    noticeError.value = false
    noticeTodo.value = todo.pagination.total
    noticeTodoItems.value = todo.items
    noticeScheduled.value = scheduled.pagination.total
    noticeScheduledItems.value = scheduled.items
  } catch {
    // 拉取失败时保留旧数据，并在面板内给出可见错误与重试入口
    noticeError.value = true
  }
}

function closeMenus(): void {
  for (const element of [menuEl.value, settingsEl.value]) {
    if (element) {
      element.open = false
    }
  }
  closeNotice()
}

watch(
  () => route.fullPath,
  () => {
    closeMenus()
    void refreshNotices()
  },
)

// 登录账号就绪后，判断是否需要走首次引导；登出/切号时复位
watch(
  () => auth.user?.user_id,
  (userId) => {
    beginOnboardingIfNeeded(userId)
  },
  { immediate: true },
)

onMounted(() => {
  void refreshNotices()
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onDocumentKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onDocumentKeydown)
})

async function handleLogout(): Promise<void> {
  isLoggingOut.value = true
  try {
    await auth.logout()
    await router.push({ name: ROUTE_NAMES.login })
  } finally {
    isLoggingOut.value = false
  }
}
</script>

<style scoped>
.workspace {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

/* 内容层压在统一背景之上，背景只做氛围、不参与交互 */
.workspace__body {
  position: relative;
  z-index: 1;
}

.workspace__topbar {
  position: sticky;
  top: 0;
  z-index: 60;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 56px;
  padding: 0 var(--space-5);
  background: rgba(255, 255, 255, 0.55);
  backdrop-filter: saturate(160%) blur(22px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.6);
}

.workspace__brand {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  flex: 0 0 auto;
  text-decoration: none;
}

.workspace__mark {
  display: block;
  width: 1.9rem;
  height: 1.9rem;
  object-fit: cover;
  border-radius: 9px;
  box-shadow: none;
}

.workspace__wordmark {
  font-family: var(--font-display);
  font-size: 1.0625rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--color-foreground);
}

.workspace__topnav {
  display: flex;
  align-items: center;
  flex: 0 1 auto;
  gap: var(--space-1);
  min-width: 0;
  height: 100%;
  overflow-x: auto;
  scrollbar-width: none;
}

.workspace__topnav::-webkit-scrollbar {
  display: none;
}

.workspace__topnav-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0.42rem var(--space-4);
  color: var(--color-foreground);
  font-size: 0.875rem;
  font-weight: 550;
  white-space: nowrap;
  text-decoration: none;
  border-radius: var(--radius-md);
  transition:
    color var(--transition-fast),
    background var(--transition-fast),
    box-shadow var(--transition-fast);
}

.workspace__topnav-icon {
  opacity: 0.82;
}

.workspace__topnav-link:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

/* 当前一级模块：与侧栏一致的「浅底 + 主色文字」，让位置始终可辨 */
.workspace__topnav-link.router-link-active {
  color: var(--color-primary-strong);
  font-weight: 650;
  background: var(--color-primary-soft);
}

.workspace__topnav-link.router-link-active .workspace__topnav-icon {
  color: var(--color-primary);
  opacity: 1;
}

.workspace__topnav-link:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 新建会议独立按钮 */
.workspace__new-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  flex: 0 0 auto;
  min-height: 2.25rem;
  padding: 0.3rem 0.85rem;
  color: var(--color-primary-contrast);
  font: inherit;
  font-size: 0.8125rem;
  font-weight: 600;
  white-space: nowrap;
  background: var(--color-primary);
  border: 0;
  border-radius: var(--radius-pill);
  cursor: pointer;
  transition:
    background var(--transition-fast),
    box-shadow var(--transition-fast);
}

.workspace__new-btn:hover {
  background: var(--color-primary-strong);
}

/* 顶栏分隔线 */
.workspace__topbar-divider {
  flex: 0 0 auto;
  width: 1px;
  height: 20px;
  background: var(--color-border);
}

/* 快速搜索触发器 */
.workspace__search-trigger {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex: 1 1 auto;
  max-width: 22rem;
  min-width: 8rem;
  min-height: 2.25rem;
  padding: 0.3rem 0.7rem;
  color: var(--color-muted-foreground);
  font: inherit;
  font-size: 0.8125rem;
  text-align: left;
  background: var(--color-surface-muted);
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast);
}

.workspace__search-trigger:hover {
  border-color: var(--color-border);
  background: var(--color-surface-strong);
}

.workspace__search-text {
  flex: 1 1 auto;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.workspace__search-hint {
  flex: 0 0 auto;
  padding: 1px 5px;
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 600;
  font-family: var(--font-mono, monospace);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
}

.workspace__topbar-actions {
  display: flex;
  align-items: center;
  flex: 0 0 auto;
  gap: var(--space-1);
  margin-left: auto;
}

/* 消息提醒：简化为图标按钮 + 徽章 */
.workspace__notice-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.35rem;
  height: 2.35rem;
  flex: 0 0 auto;
  color: var(--color-muted-foreground);
  background: transparent;
  border: 0;
  border-radius: 50%;
  cursor: pointer;
  transition:
    background var(--transition-fast),
    color var(--transition-fast);
}

.workspace__notice-btn:hover {
  color: var(--color-foreground);
  background: var(--color-surface-muted);
}

.workspace__notice-badge {
  position: absolute;
  top: 1px;
  right: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.05rem;
  height: 1.05rem;
  padding: 0 4px;
  color: var(--color-primary-contrast);
  font-size: 0.6875rem;
  font-weight: 700;
  line-height: 1;
  background: var(--color-down);
  border-radius: var(--radius-pill);
  box-shadow: 0 0 0 2px var(--color-surface);
}

/* 消息提醒下拉面板 */
.workspace__notice {
  position: relative;
}

.workspace__notice-btn[aria-expanded='true'] {
  color: var(--color-foreground);
  background: var(--color-surface-muted);
}

.workspace__notice-panel {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  z-index: 70;
  display: flex;
  flex-direction: column;
  width: min(20rem, calc(100vw - 2rem));
  max-height: min(26rem, calc(100vh - 5rem));
  overflow-y: auto;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-md);
  animation: menu-in var(--transition-fast);
}

.workspace__notice-head {
  margin: 0;
  padding: var(--space-3) var(--space-3) var(--space-2);
  color: var(--color-foreground);
  font-size: 0.8125rem;
  font-weight: 650;
  border-bottom: 1px solid var(--color-border);
}

.workspace__notice-group {
  padding: var(--space-2) var(--space-2) var(--space-1);
}

.workspace__notice-group + .workspace__notice-group {
  border-top: 1px solid var(--color-border);
}

.workspace__notice-group-title {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 0 0 var(--space-1);
  padding: 0 var(--space-1);
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 650;
  letter-spacing: 0.03em;
}

.workspace__notice-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.1rem;
  height: 1.1rem;
  padding: 0 4px;
  color: var(--color-primary-strong);
  font-size: 0.6875rem;
  background: var(--color-primary-soft);
  border-radius: var(--radius-pill);
}

.workspace__notice-item {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  padding: 0.45rem var(--space-2);
  color: var(--color-foreground);
  font: inherit;
  font-size: 0.8125rem;
  text-align: left;
  background: transparent;
  border: 0;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.workspace__notice-item:hover {
  background: var(--color-surface-muted);
}

.workspace__notice-item-icon {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  width: 1.6rem;
  height: 1.6rem;
  color: var(--color-accent-strong);
  background: var(--color-accent-soft);
  border-radius: var(--radius-sm);
}

.workspace__notice-item-icon--soft {
  color: var(--color-primary);
  background: var(--color-primary-soft);
}

.workspace__notice-item-main {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.workspace__notice-item-label {
  overflow: hidden;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.workspace__notice-item-hint {
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
}

.workspace__notice-item-hint--danger {
  color: var(--color-down);
  font-weight: 600;
}

.workspace__notice-error {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin: 0 var(--space-2) var(--space-2);
  padding: var(--space-3);
  background: rgba(225, 29, 72, 0.05);
  border: 1px solid rgba(225, 29, 72, 0.22);
  border-radius: var(--radius-md);
}

.workspace__notice-error-text {
  margin: 0;
  color: var(--color-down);
  font-size: 0.8125rem;
}

.workspace__notice-retry {
  align-self: flex-start;
  padding: 0.25rem 0.75rem;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  background: var(--color-primary-soft);
  border: 1px solid rgba(21, 94, 239, 0.3);
  border-radius: var(--radius-pill);
  cursor: pointer;
}

.workspace__notice-empty {
  margin: 0;
  padding: 0.4rem var(--space-2);
  color: var(--color-subtle-foreground);
  font-size: 0.75rem;
}

.workspace__notice-more {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 3px;
  margin: var(--space-1) var(--space-2) var(--space-2);
  padding: 0.45rem;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  background: var(--color-primary-soft);
  border: 0;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.workspace__notice-more:hover {
  background: rgba(21, 94, 239, 0.16);
}

.workspace__account {
  position: relative;
}

.workspace__account-summary {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 2.5rem;
  padding: 3px 6px 3px 3px;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  list-style: none;
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.workspace__account-summary::-webkit-details-marker {
  display: none;
}

.workspace__account-summary:hover {
  background: var(--color-surface-strong);
  border-color: var(--color-border);
}

.workspace__account[open] .workspace__account-summary {
  background: var(--color-surface-strong);
  border-color: var(--color-border);
}

.workspace__avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2rem;
  height: 2rem;
  color: var(--color-primary-contrast);
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.01em;
  background: var(--color-primary);
  border: 2px solid var(--color-surface);
  border-radius: 50%;
}

.workspace__avatar--lg {
  width: 2.5rem;
  height: 2.5rem;
  font-size: 1rem;
}

.workspace__user {
  max-width: 9rem;
  overflow: hidden;
  color: var(--color-foreground);
  font-size: 0.8125rem;
  font-weight: 550;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.workspace__chevron {
  color: var(--color-muted-foreground);
  transition: transform var(--transition-fast);
}

.workspace__account[open] .workspace__chevron {
  transform: rotate(180deg);
}

/* 顶部弹出的下拉菜单（消息提醒 / 账户）与底部上拉菜单（设置）共用 */
.workspace__menu {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  z-index: 70;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 13rem;
  padding: var(--space-2);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-md);
  animation: menu-in var(--transition-fast);
}

.workspace__menu--up {
  top: auto;
  bottom: calc(100% + 10px);
  right: auto;
  left: 0;
  min-width: 11rem;
}

@keyframes menu-in {
  from {
    opacity: 0;
    transform: translateY(-4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.workspace__menu-head {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin: 0 0 var(--space-1);
  padding: var(--space-2) var(--space-2) var(--space-2);
  border-bottom: 1px solid var(--color-border);
}

.workspace__menu-head strong {
  font-size: 0.8125rem;
  font-weight: 650;
}

.workspace__menu-head span {
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
}

/* 账户菜单头部：大号渐变头像 + 姓名/副标题 */
.workspace__menu-head--user {
  flex-direction: row;
  align-items: center;
  gap: var(--space-3);
}

.workspace__menu-head--user .workspace__avatar {
  flex: 0 0 auto;
  color: #ffffff;
  font-size: 1rem;
}

.workspace__menu-head-copy {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.workspace__menu-item {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  padding: 0.45rem var(--space-2);
  color: var(--color-foreground);
  font: inherit;
  font-size: 0.8125rem;
  text-align: left;
  text-decoration: none;
  background: transparent;
  border: 0;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.workspace__menu-item:hover {
  background: var(--color-surface-muted);
}

.workspace__menu-icon {
  color: var(--color-subtle-foreground);
}

.workspace__menu-divider {
  height: 1px;
  margin: var(--space-1) 0;
  background: var(--color-border);
}

.workspace__menu-item--stacked {
  flex-direction: column;
  align-items: flex-start;
  gap: 1px;
  padding: 0.5rem var(--space-2);
}

.workspace__menu-item--stacked strong {
  font-size: 0.8125rem;
  font-weight: 650;
}

.workspace__menu-item--stacked span {
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
}

.workspace__menu-item--danger {
  color: var(--color-down);
}

.workspace__menu-item--danger:hover {
  background: rgba(220, 38, 38, 0.07);
}

.workspace__menu-item:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

/* 左侧快捷导航 */
.workspace__body {
  display: flex;
  flex: 1;
  align-items: stretch;
  min-height: 0;
}

.workspace__aside {
  position: sticky;
  top: 56px;
  display: flex;
  flex-direction: column;
  flex: 0 0 232px;
  width: 232px;
  height: calc(100vh - 56px);
  padding: var(--space-3) var(--space-3) var(--space-4);
  background: rgba(255, 255, 255, 0.46);
  backdrop-filter: saturate(160%) blur(24px);
  border-right: 1px solid rgba(255, 255, 255, 0.6);
  transition:
    flex-basis var(--transition) ease,
    width var(--transition) ease,
    padding var(--transition) ease;
}

.workspace__aside-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: flex-start;
  gap: 8px;
  margin-bottom: var(--space-2);
  padding: 0.4rem 0.55rem;
  color: var(--color-muted-foreground);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  white-space: nowrap;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    color var(--transition-fast),
    background var(--transition-fast);
}

.workspace__aside-toggle svg {
  flex: 0 0 auto;
  transform: rotate(180deg);
  transition: transform var(--transition-fast);
}

.workspace__aside-toggle:hover {
  color: var(--color-primary-strong);
  background: var(--color-surface-muted);
}

.workspace__aside--collapsed {
  flex: 0 0 64px;
  width: 64px;
  padding: var(--space-3) var(--space-2) var(--space-4);
}

.workspace__aside--collapsed .workspace__aside-toggle {
  justify-content: center;
  padding: 0.4rem 0;
}

.workspace__aside--collapsed .workspace__aside-toggle svg {
  transform: rotate(0deg);
}

.workspace__aside--collapsed .workspace__quick-link {
  justify-content: center;
  gap: 0;
  padding: 0.62rem 0;
}

.workspace__aside--collapsed .workspace__quick-label,
.workspace__aside--collapsed .workspace__settings-summary span,
.workspace__aside--collapsed .workspace__version {
  display: none;
}

.workspace__aside--collapsed .workspace__settings-summary {
  justify-content: center;
  padding: 0.45rem 0;
}

.workspace__aside--collapsed .workspace__aside-foot {
  justify-content: center;
}

.workspace__quicknav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.workspace__quick-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0.58rem 0.85rem;
  color: var(--color-foreground);
  font-size: 0.875rem;
  font-weight: 550;
  text-decoration: none;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  transition:
    color var(--transition-fast),
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.workspace__quick-link:hover {
  color: var(--color-foreground);
  background: var(--color-surface-muted);
  border-color: transparent;
}

.workspace__quick-icon {
  color: var(--color-subtle-foreground);
  transition: color var(--transition-fast);
}

.workspace__quick-label {
  font-size: 0.875rem;
}

.workspace__quick-link--active,
.workspace__quick-link--active:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
  border-color: transparent;
  box-shadow: inset 0 0 0 1px rgba(21, 94, 239, 0.1);
}

/* 当前项：浅底 + 主色文字 + 一圈极细的主色描边，不再另画左侧竖条 */
.workspace__quick-link--active::before {
  content: none;
}

.workspace__quick-link--active .workspace__quick-icon {
  color: var(--color-primary);
}

.workspace__quick-link--active .workspace__quick-label {
  font-weight: 650;
}

.workspace__aside-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  margin-top: auto;
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-border);
}

.workspace__settings {
  position: relative;
}

.workspace__settings-summary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 0.45rem 0.75rem;
  color: var(--color-foreground);
  font-size: 0.875rem;
  font-weight: 550;
  border-radius: var(--radius-md);
  cursor: pointer;
  list-style: none;
  transition:
    background var(--transition-fast),
    color var(--transition-fast);
}

.workspace__settings-summary::-webkit-details-marker {
  display: none;
}

.workspace__settings-summary:hover,
.workspace__settings[open] .workspace__settings-summary {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.workspace__version {
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  white-space: nowrap;
}

/* 主内容 */
.workspace__main {
  flex: 1;
  min-width: 0;
  padding: var(--space-5) var(--space-6) var(--space-7);
}

/* 主内容：吃满侧栏右侧的可用宽度，只留两侧留白；仅在超宽屏用 120rem 兜底防止行过长 */
.workspace__content {
  width: 100%;
  max-width: 120rem;
  margin: 0 auto;
}

/* 会议管理：内容区贴边（页面自带会议目录侧栏和内部留白） */
.workspace__main--flush {
  padding: 0;
}

.workspace__main--flush .workspace__content {
  max-width: none;
  margin: 0;
  height: 100%;
}

/* 新建会议三步流页面：中间区域撑满视口高度，底边对齐页面下边框 */
@media (min-width: 1180px) {
  .workspace__main--fill {
    display: flex;
    flex-direction: column;
    height: calc(100vh - 56px);
    padding-bottom: var(--space-4);
    overflow: hidden;
  }

  .workspace__main--fill .workspace__content {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }
}

/* 页面入场动效：纯 CSS 动画，元素挂载即播放，不参与路由切换的等待链 */
.workspace__content > * {
  animation: page-in var(--transition) ease;
}

@keyframes page-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@media (max-width: 1080px) {
  .workspace__aside {
    flex-basis: 208px;
    width: 208px;
  }

  .workspace__main {
    padding: var(--space-4) var(--space-5) var(--space-6);
  }
}

@media (max-width: 960px) {
  .workspace__topbar {
    gap: var(--space-3);
    padding: 0 var(--space-3);
  }

  .workspace__topnav {
    -webkit-mask-image: linear-gradient(90deg, #000 0, #000 calc(100% - 18px), transparent 100%);
    mask-image: linear-gradient(90deg, #000 0, #000 calc(100% - 18px), transparent 100%);
  }

  /* 小屏搜索只保留图标 */
  .workspace__search-text,
  .workspace__search-hint {
    display: none;
  }

  .workspace__search-trigger {
    flex: 0 0 auto;
    max-width: none;
    width: 2.35rem;
    height: 2.35rem;
    padding: 0;
    justify-content: center;
  }

  .workspace__body {
    flex-direction: column;
  }

  .workspace__aside {
    position: sticky;
    top: 56px;
    z-index: 40;
    flex: 0 0 auto;
    flex-direction: row;
    align-items: center;
    width: 100%;
    height: auto;
    padding: var(--space-2) var(--space-3);
    background: var(--color-surface);
    border-right: 0;
    border-bottom: 1px solid var(--color-border);
  }

  /* 小屏下侧栏为横向条，折叠态不再生效 */
  .workspace__aside--collapsed {
    flex: 0 0 auto;
    width: 100%;
    padding: var(--space-2) var(--space-3);
  }

  .workspace__aside-toggle {
    display: none;
  }

  .workspace__aside--collapsed .workspace__quick-label,
  .workspace__aside--collapsed .workspace__settings-summary span {
    display: inline;
  }

  .workspace__quicknav {
    flex-direction: row;
    flex: 1;
    gap: var(--space-1);
    overflow-x: auto;
    scrollbar-width: none;
  }

  .workspace__quicknav::-webkit-scrollbar {
    display: none;
  }

  .workspace__quick-link {
    flex: 0 0 auto;
    padding: 0.4rem 0.75rem;
    white-space: nowrap;
  }

  .workspace__quick-link--active::before {
    display: none;
  }

  .workspace__aside-foot {
    margin-top: 0;
    padding-top: 0;
    border-top: 0;
  }

  .workspace__version {
    display: none;
  }

  .workspace__main {
    padding: var(--space-3) var(--space-4) var(--space-6);
  }
}

@media (max-width: 640px) {
  .workspace__wordmark {
    display: none;
  }

  .workspace__user {
    display: none;
  }

  /* 极小屏隐藏搜索和分隔线，腾出导航空间 */
  .workspace__search-trigger,
  .workspace__topbar-divider {
    display: none;
  }

  .workspace__menu-item {
    padding: 0.7rem var(--space-2);
  }

  .workspace__account-summary {
    padding-right: 3px;
  }

  .workspace__topnav-link {
    padding: 0 var(--space-2);
    font-size: 0.8125rem;
  }

  .workspace__new-btn {
    padding: 0.35rem 0.6rem;
    font-size: 0.75rem;
  }

  .workspace__main {
    padding: var(--space-3) var(--space-3) var(--space-5);
  }
}
</style>
