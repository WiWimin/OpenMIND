<template>
  <AppModal :open="open" title="记忆中心" overflow-visible @close="onClose">
    <template #top>
      <img
        :src="memoryParrotUrl"
        class="memory-dialog__mascot"
        alt=""
        aria-hidden="true"
        draggable="false"
      />
    </template>
    <div class="memory-dialog">
      <LoadingSpinner v-if="loading" class="memory-dialog__state" />
      <ErrorMessage v-else-if="loadError" :error="loadError" retryable @retry="load" />

      <form v-else class="memory-form" @submit.prevent="save">
        <FormField id="memory-role" v-model="role" label="职业 / 角色" placeholder="例如：产品经理" />
        <FormTextarea
          id="memory-scenarios"
          v-model="workScenarios"
          label="工作场景"
          :rows="3"
          placeholder="例如：B2B SaaS 产品规划、跨团队项目推进"
        />
        <FormTextarea
          id="memory-style"
          v-model="communicationStyle"
          label="表达偏好"
          :rows="3"
          placeholder="例如：结论先行、简洁、少用术语"
        />

        <ErrorMessage v-if="formError" :error="formError" />

        <div class="memory-form__actions">
          <AppButton
            v-if="!stepper"
            variant="ghost"
            :disabled="saving"
            @click="confirmClearOpen = true"
          >
            清除记忆
          </AppButton>
          <AppButton type="submit" :loading="saving">保存记忆</AppButton>
          <AppButton v-if="stepper" type="button" :disabled="saving" @click="advance">
            下一步
          </AppButton>
        </div>

        <p v-if="updatedAt" class="memory-form__updated">上次更新：{{ updatedAt }}</p>
      </form>
    </div>

    <ConfirmDialog
      :open="confirmClearOpen"
      title="清除记忆"
      message="将删除角色、工作场景、表达偏好和默认模板，确定继续吗？"
      confirm-text="清除"
      danger
      :loading="clearing"
      @confirm="clear"
      @cancel="confirmClearOpen = false"
    />
  </AppModal>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import * as memoryApi from '@/api/memory'
import AppButton from '@/components/AppButton.vue'
import AppModal from '@/components/AppModal.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import FormField from '@/components/FormField.vue'
import FormTextarea from '@/components/FormTextarea.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import memoryParrotUrl from '@/assets/ip/memory-parrot.png'
import { useToast } from '@/composables/useToast'
import type { UserMemory } from '@/types/memory'
import { formatDateTime } from '@/utils/datetime'

const props = withDefaults(
  defineProps<{ open: boolean; /** 首次引导模式：隐藏清除记忆，追加「下一步」进入下一环节 */ stepper?: boolean }>(),
  { stepper: false },
)
const emit = defineEmits<{ close: []; next: [] }>()

const toast = useToast()
const loading = ref(false)
const saving = ref(false)
const clearing = ref(false)
const loadError = ref<unknown>(null)
const formError = ref<unknown>(null)
const confirmClearOpen = ref(false)
const role = ref('')
const workScenarios = ref('')
const communicationStyle = ref('')
const updatedAt = ref('')

/** 是否填了尚未保存的内容：引导流程离开前先落库，避免静默丢弃 */
const hasDraft = computed(() =>
  [role.value, workScenarios.value, communicationStyle.value].some((v) => v.trim()),
)

function applyMemory(memory: UserMemory): void {
  role.value = memory.role
  workScenarios.value = memory.work_scenarios
  communicationStyle.value = memory.communication_style
  updatedAt.value = memory.updated_at ? formatDateTime(memory.updated_at) : ''
}

async function load(): Promise<void> {
  loading.value = true
  loadError.value = null
  try {
    applyMemory(await memoryApi.getMemory())
  } catch (caught) {
    loadError.value = caught
  } finally {
    loading.value = false
  }
}

async function save(): Promise<void> {
  saving.value = true
  formError.value = null
  try {
    const memory = await memoryApi.saveMemory({
      role: role.value.trim(),
      work_scenarios: workScenarios.value.trim(),
      communication_style: communicationStyle.value.trim(),
      preferred_minutes_template: null,
    })
    applyMemory(memory)
    toast.success('记忆已保存')
  } catch (caught) {
    formError.value = caught
  } finally {
    saving.value = false
  }
}

/** 引导下一步：有填写内容先保存，再进入下一环节 */
async function advance(): Promise<void> {
  if (hasDraft.value) {
    await save()
  }
  emit('next')
}

/** 引导关闭：同样先保留草稿，再关闭进入下一环节 */
async function onClose(): Promise<void> {
  if (hasDraft.value) {
    await save()
  }
  emit('close')
}

async function clear(): Promise<void> {
  clearing.value = true
  formError.value = null
  try {
    await memoryApi.clearMemory()
    applyMemory({
      role: '',
      work_scenarios: '',
      communication_style: '',
      preferred_minutes_template: null,
      updated_at: null,
    })
    confirmClearOpen.value = false
    toast.success('记忆已清除')
  } catch (caught) {
    formError.value = caught
  } finally {
    clearing.value = false
  }
}

watch(
  () => props.open,
  (open) => {
    if (open) {
      void load()
    }
  },
  { immediate: true },
)
</script>

<style scoped>
/* 鹦鹉 IP：趴在记忆中心窗口上边框中央 */
.memory-dialog__mascot {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  height: 6rem;
  width: auto;
  pointer-events: none;
  user-select: none;
}

.memory-dialog {
  max-height: 60vh;
  overflow-y: auto;
  padding-right: var(--space-1);
}

.memory-dialog__state {
  display: flex;
  justify-content: center;
  padding: var(--space-5);
}

.memory-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.memory-form__actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-2);
}

.memory-form__updated {
  margin: 0;
  color: var(--color-muted-foreground);
  font-size: var(--text-xs);
  text-align: right;
}
</style>
