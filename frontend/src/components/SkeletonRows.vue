<template>
  <div class="skeleton-rows" role="status" :aria-label="label">
    <div v-for="index in rows" :key="index" class="skeleton-rows__row">
      <span class="skeleton-rows__bar skeleton-rows__bar--title" />
      <span class="skeleton-rows__bar skeleton-rows__bar--meta" />
      <span class="skeleton-rows__bar skeleton-rows__bar--meta skeleton-rows__bar--short" />
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 列表加载骨架：替代居中 spinner，占位高度与真实列表一致，
 * 数据到位时不会因为高度变化让内容跳一下。
 */
withDefaults(
  defineProps<{
    rows?: number
    label?: string
  }>(),
  { rows: 5, label: '正在加载列表' },
)
</script>

<style scoped>
.skeleton-rows {
  display: flex;
  flex-direction: column;
}

.skeleton-rows__row {
  display: grid;
  grid-template-columns: minmax(0, 2.2fr) minmax(0, 1fr) 5rem;
  gap: var(--space-3);
  align-items: center;
  padding: 0.72rem 0.75rem;
  border-bottom: 1px solid var(--color-border);
}

.skeleton-rows__row:last-child {
  border-bottom: 0;
}

.skeleton-rows__bar {
  height: 0.6rem;
  background: linear-gradient(
    90deg,
    var(--color-surface-muted) 0%,
    var(--color-surface-strong) 50%,
    var(--color-surface-muted) 100%
  );
  background-size: 200% 100%;
  border-radius: var(--radius-pill);
  animation: skeleton-shimmer 1.4s ease-in-out infinite;
}

.skeleton-rows__bar--title {
  width: 62%;
  height: 0.7rem;
}

.skeleton-rows__bar--meta {
  width: 70%;
  justify-self: start;
}

.skeleton-rows__bar--short {
  width: 42%;
  justify-self: end;
}

@keyframes skeleton-shimmer {
  from {
    background-position: 160% 0;
  }

  to {
    background-position: -60% 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .skeleton-rows__bar {
    animation: none;
  }
}
</style>
