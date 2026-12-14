<template>
  <header class="page-header">
    <button
      v-if="back"
      type="button"
      class="page-header__back"
      :aria-label="backLabel"
      @click="handleBack"
    >
      <svg viewBox="0 0 24 24" width="15" height="15" fill="none" aria-hidden="true">
        <path
          d="M15 5.5 8.5 12 15 18.5"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
      {{ backLabel }}
    </button>

    <div class="page-header__row">
      <div class="page-header__text">
        <h1 class="page-header__title">{{ title }}</h1>
        <p v-if="description" class="page-header__description">{{ description }}</p>
        <slot />
      </div>

      <div v-if="$slots.actions" class="page-header__actions">
        <slot name="actions" />
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { ROUTE_NAMES } from '@/constants/routeNames'

const props = withDefaults(
  defineProps<{
    title: string
    description?: string
    /** 显示返回按钮：true=默认"返回"，string=自定义按钮文字 */
    back?: boolean | string
  }>(),
  {
    description: '',
    back: false,
  },
)

const router = useRouter()

const backLabel = computed(() =>
  typeof props.back === 'string' ? props.back : '返回',
)

function handleBack(): void {
  if (window.history.length > 1) {
    router.back()
  } else {
    void router.push({ name: ROUTE_NAMES.dashboard })
  }
}
</script>

<style scoped>
.page-header {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  margin-bottom: var(--space-4);
}

.page-header__back {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  align-self: flex-start;
  padding: 0.3rem 0.55rem;
  color: var(--color-muted-foreground);
  font: inherit;
  font-size: 0.8125rem;
  font-weight: 550;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    color var(--transition-fast),
    background var(--transition-fast);
}

.page-header__back:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

.page-header__row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
}

.page-header__description {
  max-width: 68ch;
  margin: var(--space-1) 0 0;
  color: var(--color-muted-foreground);
  font-size: var(--text-sm);
}

.page-header__title {
  margin: 0;
  font-size: 1.3125rem;
  font-weight: 700;
  letter-spacing: -0.015em;
}

.page-header__actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex-shrink: 0;
}

@media (max-width: 640px) {
  .page-header__row {
    flex-wrap: wrap;
  }

  .page-header__actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
