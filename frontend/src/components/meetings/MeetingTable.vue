<template>
  <div class="meeting-tiles">
    <article
      v-for="meeting in meetings"
      :key="meeting.meeting_id"
      class="meeting-card"
      :class="`meeting-card--${meeting.status}`"
      :aria-label="`打开会议「${meeting.title}」`"
      :title="`${meeting.title} · ${meta(meeting).label}`"
      tabindex="0"
      @click="$emit('open', meeting)"
      @keydown.enter.prevent="$emit('open', meeting)"
      @keydown.space.prevent="$emit('open', meeting)"
    >
      <span class="meeting-card__icon" aria-hidden="true">
        <NavIcon name="folder" :size="44" />
        <span class="meeting-card__dot" />
      </span>

      <span class="meeting-card__title">{{ meeting.title }}</span>
      <span class="meeting-card__time">{{ timeLabel(meeting) }}</span>

      <button
        v-if="canGenerateMinutes(meeting)"
        type="button"
        class="meeting-card__action"
        :aria-label="`为「${meeting.title}」生成纪要`"
        @click.stop="$emit('generate', meeting)"
      >
        <NavIcon name="sparkle" :size="13" aria-hidden="true" />
        生成纪要
      </button>
    </article>
  </div>
</template>

<script setup lang="ts">
import NavIcon from '@/components/NavIcon.vue'
import type { Meeting } from '@/types/meeting'
import { formatDateTime } from '@/utils/datetime'
import { meetingStatusMeta, type StatusMeta } from '@/utils/statusLabels'

defineProps<{
  meetings: Meeting[]
}>()

defineEmits<{
  open: [meeting: Meeting]
  /** 未生成纪要的会议磁贴内「生成纪要」 */
  generate: [meeting: Meeting]
}>()

function meta(meeting: Meeting): StatusMeta {
  return meetingStatusMeta[meeting.status]
}

function timeLabel(meeting: Meeting): string {
  return meeting.meeting_time ? formatDateTime(meeting.meeting_time) : '时间未设置'
}

/** 已安排且还没有纪要的会议：磁贴内给出「生成纪要」下一步 */
function canGenerateMinutes(meeting: Meeting): boolean {
  return meeting.status === 'scheduled' && !meeting.has_minutes
}
</script>

<style scoped>
/* 资源管理器图标视图：透明底磁贴，图标在上、名称居中，悬停才出现浅灰底 */
.meeting-tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(8.75rem, 1fr));
  gap: 2px;
}

.meeting-card {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  min-width: 0;
  padding: 0.65rem 0.4rem 0.6rem;
  color: inherit;
  font: inherit;
  text-align: center;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast);
}

.meeting-card:hover {
  background: var(--color-surface-muted);
  border-color: var(--color-border);
}

.meeting-card:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: -2px;
  background: var(--color-primary-soft);
}

.meeting-card__icon {
  position: relative;
  display: inline-flex;
  color: var(--color-primary);
}

/* 状态色点：已安排=蓝、已归档=灰，替代磁贴里的状态徽标文字 */
.meeting-card__dot {
  position: absolute;
  right: -1px;
  bottom: 3px;
  width: 8px;
  height: 8px;
  background: var(--color-primary);
  border: 1.5px solid var(--color-surface);
  border-radius: 50%;
}

.meeting-card--archived .meeting-card__icon {
  color: var(--color-subtle-foreground);
}

.meeting-card--archived .meeting-card__dot {
  background: var(--color-subtle-foreground);
}

.meeting-card__title {
  display: -webkit-box;
  overflow: hidden;
  max-width: 100%;
  color: var(--color-foreground);
  font-size: 0.8125rem;
  font-weight: 600;
  line-height: 1.35;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow-wrap: anywhere;
}

.meeting-card:hover .meeting-card__title {
  color: var(--color-primary-strong);
}

.meeting-card__time {
  overflow: hidden;
  max-width: 100%;
  color: var(--color-muted-foreground);
  font-size: 0.6875rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 悬停才露出的下一步操作，避免磁贴常驻按钮 */
.meeting-card__action {
  position: absolute;
  top: 4px;
  right: 4px;
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 1px 6px;
  color: var(--color-primary-strong);
  font: inherit;
  font-size: 0.6875rem;
  font-weight: 600;
  background: var(--color-surface);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-pill);
  opacity: 0;
  cursor: pointer;
  transition: opacity var(--transition-fast);
}

.meeting-card:hover .meeting-card__action,
.meeting-card:focus-visible .meeting-card__action,
.meeting-card__action:focus-visible {
  opacity: 1;
}

@media (max-width: 640px) {
  .meeting-tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  /* 触屏没有悬停：直接显示操作 */
  .meeting-card__action {
    opacity: 1;
  }
}
</style>
