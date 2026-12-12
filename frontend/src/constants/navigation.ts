import { ROUTE_NAMES } from '@/constants/routeNames'

export interface NavItem {
  label: string
  routeName: string
  match: string[]
  icon: string
  hint?: string
}

export interface NavModule {
  key: string
  label: string
  routeName: string
  match: string[]
  icon: string
  items: NavItem[]
}

export const NAV_MODULES: NavModule[] = [
  {
    key: 'home',
    label: '主页',
    routeName: ROUTE_NAMES.dashboard,
    match: [ROUTE_NAMES.dashboard, ROUTE_NAMES.root],
    icon: 'home',
    items: [
      {
        label: '仪表盘',
        routeName: ROUTE_NAMES.dashboard,
        match: [ROUTE_NAMES.dashboard, ROUTE_NAMES.root],
        icon: 'grid',
        hint: '会议概览与待办',
      },
    ],
  },
  {
    key: 'new-meeting',
    label: '新建会议',
    // 该入口不走路由：顶部导航渲染为按钮，点击弹出创建会议窗口
    routeName: ROUTE_NAMES.newMeeting,
    match: [
      ROUTE_NAMES.newMeeting,
      ROUTE_NAMES.preprocess,
      ROUTE_NAMES.asr,
      ROUTE_NAMES.minutesGenerate,
    ],
    icon: 'plus',
    items: [
      {
        label: '资料预处理',
        routeName: ROUTE_NAMES.preprocess,
        match: [ROUTE_NAMES.preprocess],
        icon: 'file',
        hint: '解析资料、提炼议题',
      },
      {
        label: '录音转写',
        routeName: ROUTE_NAMES.asr,
        match: [ROUTE_NAMES.asr],
        icon: 'mic',
        hint: '记录与标记',
      },
      {
        label: '纪要生成',
        routeName: ROUTE_NAMES.minutesGenerate,
        match: [ROUTE_NAMES.minutesGenerate],
        icon: 'clipboard',
        hint: '生成纪要与待办',
      },
    ],
  },
  {
    key: 'meetings',
    label: '会议管理',
    routeName: ROUTE_NAMES.meetings,
    match: [ROUTE_NAMES.meetings, ROUTE_NAMES.templateManage],
    icon: 'video',
    items: [
      {
        label: '会议列表',
        routeName: ROUTE_NAMES.meetings,
        match: [ROUTE_NAMES.meetings],
        icon: 'list',
        hint: '全部会议与材料',
      },
    ],
  },
  {
    key: 'tasks',
    label: '任务管理',
    routeName: ROUTE_NAMES.tasks,
    match: [ROUTE_NAMES.tasks, ROUTE_NAMES.taskArchive],
    icon: 'tasks',
    items: [
      {
        label: '任务总览',
        routeName: ROUTE_NAMES.tasks,
        match: [ROUTE_NAMES.tasks],
        icon: 'tasks',
        hint: '待办与进行中',
      },
      {
        label: '已归档任务',
        routeName: ROUTE_NAMES.taskArchive,
        match: [ROUTE_NAMES.taskArchive],
        icon: 'archive',
        hint: '已完成任务',
      },
    ],
  },
]

export function findModuleByRouteName(name: string | undefined): NavModule | undefined {
  if (!name) {
    return undefined
  }
  return NAV_MODULES.find((module) => module.match.includes(name))
}

/* ------------------------------------------------------------------ 侧边栏二级导航 */

/**
 * 侧边栏改为「页内导航」：只控制当前页面内的区块/筛选跳转，不跨路由。
 * - anchor: 页内锚点 ID（主页用，滚动到对应区块）
 * - filter: 页内筛选值（任务页用，切换状态筛选）
 * 无 anchor/filter 的项为纯展示标签（会议管理用分类下拉选择器替代）
 */
export interface SideLink {
  label: string
  icon: string
  /** 页内锚点 ID（如 my-meetings），点击后 router.replace({ hash }) */
  anchor?: string
  /** 任务状态筛选值（如 todo / in_progress），点击后 router.replace({ query: { status } }) */
  filter?: string
  /** 跨路由导航目标（workflow 阶段、会议列表、模板中心、任务归档等） */
  routeName?: string
  /** 命中高亮的路由名（用于判断侧边栏归属与高亮） */
  match: string[]
}

export type SideGroupKey = 'home' | 'meetings' | 'tasks' | 'workflow'

/**
 * 侧边栏按当前页面动态切换：
 * - home：页内锚点（我的会议 / 待办任务），不跨路由
 * - meetings：会议管理页内（分类切换由页面组件的下拉选择器处理，侧边栏不再列分类）
 * - workflow：会议工作台阶段切换（资料预处理 / 录音转写 / 会后处理）
 * - tasks：页内状态筛选（全部 / 待处理 / 进行中 / 已完成）
 */
export const SIDE_GROUPS: Record<SideGroupKey, SideLink[]> = {
  home: [
    {
      label: '我的会议',
      icon: 'video',
      anchor: 'my-meetings',
      match: [ROUTE_NAMES.dashboard, ROUTE_NAMES.root],
    },
    {
      label: '待办任务',
      icon: 'tasks',
      anchor: 'todo-tasks',
      match: [ROUTE_NAMES.dashboard, ROUTE_NAMES.root],
    },
  ],
  meetings: [
    {
      label: '会议列表',
      icon: 'list',
      routeName: ROUTE_NAMES.meetings,
      match: [ROUTE_NAMES.meetings],
    },
    {
      label: '模板中心',
      icon: 'folder',
      routeName: ROUTE_NAMES.templateManage,
      match: [ROUTE_NAMES.templateManage],
    },
  ],
  workflow: [
    {
      label: '资料预处理',
      icon: 'file',
      routeName: ROUTE_NAMES.preprocess,
      match: [ROUTE_NAMES.preprocess],
    },
    {
      label: '录音转写',
      icon: 'mic',
      routeName: ROUTE_NAMES.asr,
      match: [ROUTE_NAMES.asr],
    },
    {
      label: '会后处理',
      icon: 'clipboard',
      routeName: ROUTE_NAMES.minutesGenerate,
      match: [ROUTE_NAMES.minutesGenerate],
    },
  ],
  tasks: [
    {
      label: '全部任务',
      icon: 'tasks',
      filter: '',
      match: [ROUTE_NAMES.tasks],
    },
    {
      label: '待处理',
      icon: 'clock',
      filter: 'todo',
      match: [ROUTE_NAMES.tasks],
    },
    {
      label: '进行中',
      icon: 'check',
      filter: 'in_progress',
      match: [ROUTE_NAMES.tasks],
    },
    {
      label: '已完成',
      icon: 'check',
      filter: 'completed',
      match: [ROUTE_NAMES.tasks],
    },
    {
      label: '已归档任务',
      icon: 'archive',
      routeName: ROUTE_NAMES.taskArchive,
      match: [ROUTE_NAMES.taskArchive],
    },
  ],
}

/** 根据当前路由归属到对应的侧边栏分组 */
export function sideGroupForRoute(name: string | undefined): SideGroupKey {
  switch (name) {
    case ROUTE_NAMES.tasks:
    case ROUTE_NAMES.taskArchive:
      return 'tasks'
    case ROUTE_NAMES.meetings:
    case ROUTE_NAMES.templateManage:
      return 'meetings'
    case ROUTE_NAMES.preprocess:
    case ROUTE_NAMES.asr:
    case ROUTE_NAMES.minutesGenerate:
      return 'workflow'
    case ROUTE_NAMES.dashboard:
    case ROUTE_NAMES.root:
    default:
      return 'home'
  }
}
