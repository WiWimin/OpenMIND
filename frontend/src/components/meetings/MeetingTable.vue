<template>
  <div class="meeting-list" :class="{ 'meeting-list--with-category': Boolean(categoryOf) }">
    <div class="meeting-list__head" aria-hidden="true">
      <span class="meeting-list__col meeting-list__col--name">
        <button
          type="button"
          class="meeting-list__sort"
          :class="{ 'meeting-list__sort--active': sortKey === 'name' }"
          :aria-label="`按名称排序，当前${sortDirLabel('name')}`"
          tabindex="-1"
          @click="toggleSort('name')"
        >
          名称
          <span v-if="sortKey === 'name'" class="meeting-list__sort-arrow" aria-hidden="true">
            {{ sortDir === 'asc' ? '↑' : '↓' }}
          </span>
        </button>
      </span>
      <span v-if="categoryOf" class="meeting-list__col meeting-list__col--category">
        <button
          type="button"
          class="meeting-list__sort"
          :class="{ 'meeting-list__sort--active': sortKey === 'category' }"
          :aria-label="`按分类排序，当前${sortDirLabel('category')}`"
          tabindex="-1"
          @click="toggleSort('category')"
        >
          分类
          <span v-if="sortKey === 'category'" class="meeting-list__sort-arrow" aria-hidden="true">
            {{ sortDir === 'asc' ? '↑' : '↓' }}
          </span>
        </button>
      </span>
      <span class="meeting-list__col meeting-list__col--time">
        <button
          type="button"
          class="meeting-list__sort"
          :class="{ 'meeting-list__sort--active': sortKey === 'time' }"
          :aria-label="`按会议时间排序，当前${sortDirLabel('time')}`"
          tabindex="-1"
          @click="toggleSort('time')"
        >
          会议时间
          <span v-if="sortKey === 'time'" class="meeting-list__sort-arrow" aria-hidden="true">
            {{ sortDir === 'asc' ? '↑' : '↓' }}
          </span>
        </button>
      </span>
      <span class="meeting-list__col meeting-list__col--status">状态</span>
      <span class="meeting-list__col meeting-list__col--action" />
    </div>

    <article
      v-for="meeting in sortedMeetings"
      :key="meeting.meeting_id"
      class="meeting-row"
      :class="`meeting-row--${meeting.status}`"
      :aria-label="`打开会议「${meeting.title}」`"
      :title="`${meeting.title} · ${meta(meeting).label}`"
      tabindex="0"
      @click="$emit('open', meeting)"
      @keydown.enter.prevent="$emit('open', meeting)"
      @keydown.space.prevent="$emit('open', meeting)"
    >
      <span class="meeting-row__name">
        <span class="meeting-row__icon" aria-hidden="true">
          <NavIcon name="folder" :size="18" />
        </span>
        <span class="meeting-row__title">{{ meeting.title }}</span>
      </span>

      <span v-if="categoryOf" class="meeting-row__category">{{ categoryOf(meeting) }}</span>

      <span class="meeting-row__time">{{ timeLabel(meeting) }}</span>

      <span class="meeting-row__status">
        <StatusBadge :label="meta(meeting).label" :tone="meta(meeting).tone" />
      </span>

      <span class="meeting-row__action">
        <button
          v-if="canGenerateMinutes(meeting)"
          type="button"
          class="meeting-row__generate"
          :aria-label="`为「${meeting.title}」生成纪要`"
          @click.stop="$emit('generate', meeting)"
        >
          <NavIcon name="sparkle" :size="13" aria-hidden="true" />
          生成纪要
        </button>
      </span>
    </article>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'

import NavIcon from '@/components/NavIcon.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import type { Meeting } from '@/types/meeting'
import { formatRelativeDateTime } from '@/utils/datetime'
import { meetingStatusMeta, type StatusMeta } from '@/utils/statusLabels'

const props = defineProps<{
  meetings: Meeting[]
  /** 根目录下按分类列展示归属；不传则不显示该列（分类视图里天然重复） */
  categoryOf?: (meeting: Meeting) => string
}>()

defineEmits<{
  open: [meeting: Meeting]
  /** 未生成纪要的会议行内「生成纪要」 */
  generate: [meeting: Meeting]
}>()

function meta(meeting: Meeting): StatusMeta {
  return meetingStatusMeta[meeting.status]
}

/* ===== 表头排序：点一次升序，再点降序，第三次回到默认（最近的在前） ===== */

type SortKey = 'name' | 'category' | 'time'
const sortKey = ref<SortKey | ''>('')
const sortDir = ref<'asc' | 'desc'>('asc')

function toggleSort(key: SortKey): void {
  if (sortKey.value !== key) {
    sortKey.value = key
    sortDir.value = 'asc'
    return
  }
  if (sortDir.value === 'asc') {
    sortDir.value = 'desc'
    return
  }
  sortKey.value = ''
  sortDir.value = 'asc'
}

function sortDirLabel(key: SortKey): string {
  if (sortKey.value !== key) return '未排序'
  return sortDir.value === 'asc' ? '升序' : '降序'
}

const collator = new Intl.Collator('zh-Hans-CN')

function categoryName(meeting: Meeting): string {
  return props.categoryOf ? props.categoryOf(meeting) : ''
}

/** 排序用的原始值；null 表示这一格是空的（未设时间 / 未分类） */
function sortValueOf(meeting: Meeting): string | null {
  if (sortKey.value === 'time') return meeting.meeting_time ?? null
  if (sortKey.value === 'category') return categoryName(meeting).trim() || null
  return meeting.title.trim() || null
}

const sortedMeetings = computed<Meeting[]>(() => {
  if (!sortKey.value) {
    return props.meetings
  }
  const factor = sortDir.value === 'asc' ? 1 : -1
  return [...props.meetings].sort((a, b) => {
    const left = sortValueOf(a)
    const right = sortValueOf(b)
    // 空值始终沉底，不受升降序影响
    if (left === null || right === null) {
      if (left === null && right === null) return 0
      return left === null ? 1 : -1
    }
    const diff =
      sortKey.value === 'time'
        ? new Date(left).getTime() - new Date(right).getTime()
        : collator.compare(left, right)
    return diff * factor
  })
})

function timeLabel(meeting: Meeting): string {
  return meeting.meeting_time ? formatRelativeDateTime(meeting.meeting_time) : '时间未设置'
}

/** 已安排且还没有纪要的会议：行内给出「生成纪要」下一步 */
function canGenerateMinutes(meeting: Meeting): boolean {
  return meeting.status === 'scheduled' && !meeting.has_minutes
}
</script>

<style scoped>
/* 资源管理器「详细信息」式列表：只有行与分隔线，没有卡片方框 */
.meeting-list {
  display: flex;
  flex-direction: column;
}

.meeting-list__head,
.meeting-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 10.5rem 5.5rem 6.5rem;
  gap: var(--space-3);
  align-items: center;
}

/* 带分类列（根目录）：名称 · 分类 · 时间 · 状态 · 操作 */
.meeting-list--with-category .meeting-list__head,
.meeting-list--with-category .meeting-row {
  grid-template-columns: minmax(0, 1fr) 7.5rem 9.5rem 5.5rem 6rem;
}

.meeting-row__category {
  overflow: hidden;
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meeting-list__head {
  padding: 0.45rem 0.75rem;
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 600;
  letter-spacing: 0.02em;
  background: var(--color-surface-strong);
  border-bottom: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
}

/* 表头可点击排序：默认与普通文字无异，悬停才提示可点 */
.meeting-list__sort {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  letter-spacing: inherit;
  cursor: pointer;
  transition: color var(--transition-fast);
}

.meeting-list__sort:hover,
.meeting-list__sort--active {
  color: var(--color-primary);
}

.meeting-list__sort-arrow {
  font-size: 0.7rem;
  line-height: 1;
}

.meeting-row {
  min-width: 0;
  padding: 0.6rem 0.75rem;
  border-bottom: 1px solid var(--color-border);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.meeting-row:last-child {
  border-bottom: 0;
}

.meeting-row:hover {
  background: var(--color-surface-muted);
}

.meeting-row:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: -2px;
}

.meeting-row__icon {
  display: inline-flex;
  flex: 0 0 auto;
  color: var(--color-primary);
  opacity: 0.86;
  transition: opacity var(--transition-fast);
}

.meeting-row:hover .meeting-row__icon {
  opacity: 1;
}

.meeting-row__name {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-width: 0;
}

.meeting-row__title {
  overflow: hidden;
  color: var(--color-foreground);
  font-size: 0.875rem;
  font-weight: 550;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meeting-row:hover .meeting-row__title {
  color: var(--color-primary-strong);
  font-weight: 600;
}

.meeting-row__time {
  overflow: hidden;
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-variant-numeric: tabular-nums;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meeting-row__status {
  display: inline-flex;
}

.meeting-row__action {
  display: inline-flex;
  justify-content: flex-end;
}

.meeting-row__generate {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 0.15rem 0.5rem;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  background: transparent;
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-pill);
  opacity: 0;
  cursor: pointer;
  transition: opacity var(--transition-fast);
}

.meeting-row:hover .meeting-row__generate,
.meeting-row:focus-visible .meeting-row__generate,
.meeting-row__generate:focus-visible {
  opacity: 1;
}

@media (max-width: 900px) {
  .meeting-list__head,
  .meeting-row {
    grid-template-columns: minmax(0, 1fr) 8.5rem 5rem 4.5rem;
    gap: var(--space-2);
  }

  .meeting-list--with-category .meeting-list__head,
  .meeting-list--with-category .meeting-row {
    grid-template-columns: minmax(0, 1fr) 6rem 7.5rem 5rem 4.5rem;
  }
}

@media (max-width: 640px) {
  /* 窄屏：分类与时间并到名称右侧，只留名称与状态 */
  .meeting-list__head,
  .meeting-row,
  .meeting-list--with-category .meeting-list__head,
  .meeting-list--with-category .meeting-row {
    grid-template-columns: minmax(0, 1fr) 5rem 4.5rem;
  }

  .meeting-list__col--time,
  .meeting-row__time,
  .meeting-list__col--category,
  .meeting-row__category {
    display: none;
  }

  .meeting-row__generate {
    opacity: 1;
  }
}
</style>
