<template>
  <div class="meeting-table-wrap">
    <table class="meeting-table">
      <thead>
        <tr>
          <th scope="col" class="meeting-table__th meeting-table__th--meeting">会议</th>
          <th scope="col" class="meeting-table__th meeting-table__col-time">时间</th>
          <th scope="col" class="meeting-table__th meeting-table__col-stats">资料</th>
          <th scope="col" class="meeting-table__th meeting-table__col-minutes">纪要</th>
          <th scope="col" class="meeting-table__th">状态</th>
          <th scope="col" class="meeting-table__th meeting-table__th--actions">操作</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="meeting in meetings"
          :key="meeting.meeting_id"
          class="meeting-card"
          :class="`meeting-card--${meeting.status}`"
          :aria-label="`打开会议「${meeting.title}」`"
          tabindex="0"
          @click="$emit('open', meeting)"
          @keydown.enter.prevent="$emit('open', meeting)"
          @keydown.space.prevent="$emit('open', meeting)"
        >
          <td class="meeting-table__td meeting-table__td--meeting">
            <span class="meeting-table__title">{{ meeting.title }}</span>
            <span class="meeting-table__topic">{{ meeting.topic || '未填写会议主题' }}</span>
          </td>
          <td class="meeting-table__td meeting-table__col-time">
            <span class="meeting-table__muted">{{ timeLabel(meeting) }}</span>
          </td>
          <td class="meeting-table__td meeting-table__col-stats">
            <span class="meeting-table__muted">{{ statsLabel(meeting) }}</span>
          </td>
          <td class="meeting-table__td meeting-table__col-minutes">
            <span v-if="meeting.has_minutes" class="meeting-card__minutes">
              <NavIcon name="check" :size="12" aria-hidden="true" />
              有纪要
            </span>
            <span v-else class="meeting-table__muted">—</span>
          </td>
          <td class="meeting-table__td">
            <StatusBadge :label="meta(meeting).label" :tone="meta(meeting).tone" />
          </td>
          <td class="meeting-table__td meeting-table__td--actions">
            <button
              v-if="canGenerateMinutes(meeting)"
              type="button"
              class="meeting-table__next"
              :title="`为「${meeting.title}」生成纪要`"
              @click.stop="$emit('generate', meeting)"
            >
              <NavIcon name="sparkle" :size="13" aria-hidden="true" />
              生成纪要
            </button>
            <button
              type="button"
              class="meeting-table__open"
              @click.stop="$emit('open', meeting)"
            >
              打开
              <NavIcon name="chevron" :size="13" aria-hidden="true" />
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup lang="ts">
import NavIcon from '@/components/NavIcon.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import type { Meeting } from '@/types/meeting'
import { formatDateTime } from '@/utils/datetime'
import { meetingStatusMeta, type StatusMeta } from '@/utils/statusLabels'

defineProps<{
  meetings: Meeting[]
}>()

defineEmits<{
  open: [meeting: Meeting]
  /** 未生成纪要的会议行内「生成纪要」 */
  generate: [meeting: Meeting]
}>()

function meta(meeting: Meeting): StatusMeta {
  return meetingStatusMeta[meeting.status]
}

function timeLabel(meeting: Meeting): string {
  return meeting.meeting_time ? formatDateTime(meeting.meeting_time) : '时间未设置'
}

/** 资料统计：资料/记录/录音数量合并展示 */
function statsLabel(meeting: Meeting): string {
  const parts: string[] = []
  const { material_count: materials = 0, record_count: records = 0, audio_count: audio = 0 } =
    meeting
  if (materials > 0) parts.push(`${materials} 份资料`)
  if (records > 0) parts.push(`${records} 条记录`)
  if (audio > 0) parts.push(`${audio} 段录音`)
  return parts.length > 0 ? parts.join(' · ') : '暂无资料'
}

/** 已安排且还没有纪要的会议：行内给出「生成纪要」下一步 */
function canGenerateMinutes(meeting: Meeting): boolean {
  return meeting.status === 'scheduled' && !meeting.has_minutes
}
</script>

<style scoped>
.meeting-table-wrap {
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  overflow: hidden;
}

.meeting-table {
  width: 100%;
  border-collapse: collapse;
}

.meeting-table__th {
  padding: 0.55rem 0.75rem;
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  font-weight: 650;
  letter-spacing: 0.03em;
  text-align: left;
  background: var(--color-surface-strong);
  border-bottom: 1px solid var(--color-border);
  white-space: nowrap;
}

.meeting-table__th--meeting {
  padding-left: 0.9rem;
}

.meeting-table__th--actions {
  text-align: right;
}

/* 行：沿用资源管理器行的扁平风格，悬停浅底 */
.meeting-card {
  color: inherit;
  font: inherit;
  background: transparent;
  border-bottom: 1px solid var(--color-border);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.meeting-card:last-child {
  border-bottom: 0;
}

.meeting-card:hover {
  background: var(--color-surface-muted);
}

.meeting-card:hover .meeting-table__title {
  color: var(--color-primary-strong);
}

.meeting-card:focus-visible {
  outline: 2px solid var(--color-focus);
  outline-offset: -2px;
  background: var(--color-primary-soft);
}

.meeting-table__td {
  padding: 0.6rem 0.75rem;
  font-size: 0.8125rem;
  vertical-align: middle;
}

.meeting-table__td--meeting {
  padding-left: 0.9rem;
  min-width: 0;
}

.meeting-table__td--actions {
  text-align: right;
  white-space: nowrap;
}

.meeting-table__title {
  display: block;
  overflow: hidden;
  color: var(--color-foreground);
  font-size: 0.875rem;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meeting-table__topic {
  display: block;
  overflow: hidden;
  margin-top: 1px;
  color: var(--color-muted-foreground);
  font-size: 0.75rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meeting-table__muted {
  color: var(--color-muted-foreground);
  white-space: nowrap;
}

.meeting-card__minutes {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 1px 8px;
  color: var(--color-ok);
  font-size: var(--text-xs);
  font-weight: 600;
  background: var(--color-ok-soft);
  border: 1px solid var(--color-ok-border);
  border-radius: var(--radius-pill);
  white-space: nowrap;
}

.meeting-table__open,
.meeting-table__next {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 0.28rem 0.6rem;
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition:
    background var(--transition-fast),
    color var(--transition-fast),
    border-color var(--transition-fast);
}

.meeting-table__open {
  color: var(--color-muted-foreground);
  background: transparent;
  border: 1px solid transparent;
}

.meeting-table__open:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

/* 下一步动作：无纪要时引导生成 */
.meeting-table__next {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
  border: 1px solid var(--color-primary-border);
  margin-right: var(--space-2);
}

.meeting-table__next:hover {
  background: color-mix(in srgb, var(--color-primary) 14%, transparent);
}

/* 窄屏：收起低优先级列，保留会议 / 状态 / 操作 */
@media (max-width: 900px) {
  .meeting-table__col-time,
  .meeting-table__col-stats,
  .meeting-table__col-minutes {
    display: none;
  }

  .meeting-table__next {
    display: none;
  }
}
</style>
