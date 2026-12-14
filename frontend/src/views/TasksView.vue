<template>
  <section class="tasks-view">
    <PageHeader title="我的任务" back>
      <template #actions>
        <AppButton variant="ghost" @click="goArchive">已归档任务</AppButton>
      </template>
    </PageHeader>

    <div class="tasks-view__panel">
      <TaskSection />
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AppButton from '@/components/AppButton.vue'
import PageHeader from '@/components/PageHeader.vue'
import TaskSection from '@/components/TaskSection.vue'
import { ROUTE_NAMES } from '@/constants/routeNames'
import { useTasksStore, type TaskStatusFilter } from '@/stores/tasks'

const router = useRouter()
const route = useRoute()
const store = useTasksStore()

const ALLOWED_STATUS: TaskStatusFilter[] = ['', 'todo', 'in_progress', 'completed']

// 侧边栏按状态直达（如 /tasks?status=todo）时，预置对应筛选
function applyQueryStatus(): void {
  const next = String(route.query.status ?? '')
  if (ALLOWED_STATUS.includes(next as TaskStatusFilter) && next !== store.filters.status) {
    void store.setStatusFilter(next as TaskStatusFilter)
  }
}

onMounted(applyQueryStatus)
watch(() => route.query.status, applyQueryStatus)

function goArchive(): void {
  void router.push({ name: ROUTE_NAMES.taskArchive })
}
</script>

<style scoped>
.tasks-view {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.tasks-view__panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
}
</style>
