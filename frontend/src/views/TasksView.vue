<template>
  <section class="tasks-view">
    <!-- 顶部工具行：标题 + 状态筛选 + 页面动作（状态筛选从侧边栏移到页面内） -->
    <div class="tasks-toolbar">
      <h1 class="tasks-toolbar__title">我的任务</h1>

      <div class="tasks-toolbar__chips" role="group" aria-label="任务状态筛选">
        <button
          v-for="option in statusChips"
          :key="option.value"
          type="button"
          class="status-chip"
          :class="{ 'status-chip--active': store.filters.status === option.value }"
          :aria-pressed="store.filters.status === option.value"
          @click="setStatus(option.value)"
        >
          {{ option.label }}
        </button>
      </div>

      <div class="tasks-toolbar__actions">
        <button type="button" class="tasks-command" @click="startCreate">
          <NavIcon name="plus" :size="14" aria-hidden="true" />
          新建任务
        </button>
        <RouterLink class="tasks-command" :to="{ name: ROUTE_NAMES.taskArchive }">
          <NavIcon name="archive" :size="14" aria-hidden="true" />
          已归档任务
        </RouterLink>
      </div>
    </div>

    <div class="tasks-view__panel">
      <TaskSection ref="section" :show-filter="false" :focus-task-id="focusTaskId" />
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import NavIcon from '@/components/NavIcon.vue'
import TaskSection from '@/components/TaskSection.vue'
import { ROUTE_NAMES } from '@/constants/routeNames'
import { useTasksStore, type TaskStatusFilter } from '@/stores/tasks'

const route = useRoute()
const router = useRouter()
const store = useTasksStore()
const section = ref<InstanceType<typeof TaskSection> | null>(null)

/** 深链 /tasks?focus=<taskId>：命令面板点任务时直接展开这条任务的详情 */
const focusTaskId = computed(() => String(route.query.focus ?? ''))

/** 筛选只留「未完成」的三个视角；已完成任务统一走「已归档任务」页，避免两个入口看到同一份数据 */
const statusChips: { value: TaskStatusFilter; label: string }[] = [
  { value: '', label: '全部' },
  { value: 'todo', label: '待处理' },
  { value: 'in_progress', label: '进行中' },
]

const ALLOWED_STATUS: TaskStatusFilter[] = ['', 'todo', 'in_progress']

// 深链（如 /tasks?status=todo）时预置对应筛选；旧链接的「已完成」转到已归档任务页
function applyQueryStatus(): void {
  const next = String(route.query.status ?? '')
  if (next === 'completed') {
    void router.replace({ name: ROUTE_NAMES.taskArchive })
    return
  }
  if (ALLOWED_STATUS.includes(next as TaskStatusFilter) && next !== store.filters.status) {
    void store.setStatusFilter(next as TaskStatusFilter)
  }
}

function setStatus(value: TaskStatusFilter): void {
  if (store.filters.status === value) {
    return
  }
  void store.setStatusFilter(value)
}

/** 新建任务：复用 TaskSection 内的创建表单，避免页面里出现第二套表单 */
function startCreate(): void {
  section.value?.startCreate()
}

onMounted(applyQueryStatus)
watch(() => route.query.status, applyQueryStatus)
</script>

<style scoped>
.tasks-view {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

/* 顶部工具行：与会议管理页保持同一套「命令栏」观感 */
.tasks-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  padding-bottom: 0.7rem;
  border-bottom: 1px solid var(--color-border);
}

.tasks-toolbar__title {
  margin: 0;
  font-size: 1.0625rem;
  font-weight: 620;
  letter-spacing: -0.015em;
}

.tasks-toolbar__chips {
  display: flex;
  gap: 2px;
  padding: 3px;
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

.status-chip:hover {
  color: var(--color-foreground);
}

.status-chip--active {
  color: var(--color-primary-strong);
  background: var(--color-surface);
  box-shadow: 0 1px 2px rgba(15, 35, 70, 0.06);
}

.tasks-toolbar__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1);
  margin-left: auto;
}

.tasks-command {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 1.9rem;
  padding: 0 0.6rem;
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

.tasks-command:hover {
  color: var(--color-primary-strong);
  background: var(--color-primary-soft);
}

/* 新建任务用主色文字，作为这一页的主操作 */
.tasks-command:first-child {
  color: var(--color-primary-strong);
}

.tasks-view__panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: 0.85rem 1.25rem 1.15rem;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: 0 1px 2px rgba(15, 35, 70, 0.03);
}

@media (max-width: 640px) {
  .tasks-toolbar__actions {
    margin-left: 0;
  }

  .tasks-view__panel {
    padding: var(--space-3);
  }
}
</style>
