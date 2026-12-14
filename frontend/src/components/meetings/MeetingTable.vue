<template>
  <div class="meeting-tiles">
    <article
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
      <div class="meeting-card__top">
        <span class="meeting-card__icon" aria-hidden="true">
          <NavIcon name="folder" :size="26" />
        </span>
        <StatusBadge :label="meta(meeting).label" :tone="meta(meeting).tone" />
      </div>

      <span class="meeting-card__title">{{ meeting.title }}</span>
      <span class="meeting-card__topic">{{ meeting.topic || '未填写会议主题' }}</span>

      <span class="meeting-card__meta">
        <span class="meeting-card__time">{{ timeLabel(meeting) }}</span>
        <span class="meeting-card__stats">{{ statsLabel(meeting) }}</span>
      </span>

      <div class="meeting-card__foot">
        <span v-if="meeting.has_minutes" class="meeting-card__minutes">
          <NavIcon name="check" :size="12" aria-hidden="true" />
          有纪要
        </span>
        <span v-else class="meeting-card__muted">暂无纪要</span>

        <button
          v-if="canGenerateMinutes(meeting)"
          type="button"
          class="meeting-card__next"
          :title="`为「${meeting.title}」生成纪要`"
          @click.stop="$emit('generate', meeting)"
        >
          <NavIcon name="sparkle" :size="13" aria-hidden="true" />
          生成纪要
        </button>
      </div>
    </article>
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
  /** 未生成纪要的会议地磁贴内「生成纪要」 */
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
  const {
    material_count: materials = 0,
    record_count: records = 0,
    audio_count: audio = 0,
  } = meeting
  if (materials > 0) parts.push(`${materials} 份资料`)
  if (records > 0) parts.push(`${records} 条记录`)
  if (audio > 0) parts.push(`${audio} 段录音`)
  return parts.length > 0 ? parts.join(' · ') : '暂无资料'
}

/** 已安排且还没有纪要的会议：磁贴内给出「生成纪要」下一步 */
function canGenerateMinutes(meeting: Meeting): boolean {
  return meeting.status === 'scheduled' && !meeting.has_minutes
}
</script>

<style scoped>
/* 资源管理器式图标视图：文件夹 / 会议都是方正的磁贴 */
.meeting-tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(15.5rem, 1fr));
  gap: var(--space-3);
}

.meeting-card {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  padding: 0.85rem 0.9rem 0.75rem;
  color: inherit;
  font: inherit;
  text-align: left;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast),
    box-shadow var(--transition-fast);
}

.meeting-card:hover {
  background: var(--color-surface-muted);
  border-color: var(--color-border-strong, var(--color-border));
}

.meeting-card:hover .meeting-card__title {
  color: var(--color-primary-strong);
}

.meeting-card:focus-visible {
  outline: 2px solid var(--color-focus, var(--color-primary));
  outline-offset: -2px;
  background: var(--color-primary-soft);
}

.meeting-card__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
  margin-bottom: 0.35rem;
}

.meeting-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.5rem;
  height: 2.5rem;
  color: var(--color-primary);
  background: var(--color-primary-soft);
  border-radius: var(--radius-md);
}

.meeting-card__title {
  display: block;
  overflow: hidden;
  color: var(--color-foreground);
  font-size: 0.875rem;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color var(--transition-fast);
}

.meeting-card__topic {
  display: block;
  overflow: hidden;
  color: var(--color-muted-foreground);
  font-size: 0.75rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meeting-card__meta {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin-top: 0.35rem;
  color: var(--color-subtle-foreground);
  font-size: var(--text-xs);
  line-height: 1.5;
}

.meeting-card__time,
.meeting-card__stats {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meeting-card__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  margin-top: 0.5rem;
  padding-top: 0.5rem;
  border-top: 1px solid var(--color-border);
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

.meeting-card__muted {
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
}

.meeting-card__next {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 0.22rem 0.5rem;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  background: var(--color-primary-soft);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.meeting-card__next:hover {
  background: color-mix(in srgb, var(--color-primary) 14%, transparent);
}

/* 窄屏：两列 → 单列 */
@media (max-width: 640px) {
  .meeting-tiles {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
