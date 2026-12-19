<template>
  <div class="form-field">
    <label class="form-field__label" :for="id">
      {{ label }}
      <span v-if="required" class="form-field__required" aria-hidden="true">*</span>
    </label>
    <div class="form-field__control">
      <input
        :id="id"
        v-model="model"
        class="form-field__input"
        :type="inputType"
        :name="id"
        :autocomplete="autocomplete"
        :placeholder="placeholder"
        :required="required"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="error ? errorId : undefined"
        @blur="emit('blur')"
      />
      <button
        v-if="revealable && type === 'password'"
        type="button"
        class="form-field__toggle"
        :aria-label="showPassword ? '隐藏密码' : '显示密码'"
        :title="showPassword ? '隐藏密码' : '显示密码'"
        @click="showPassword = !showPassword"
      >
        <svg v-if="!showPassword" viewBox="0 0 24 24" width="16" height="16" fill="none" aria-hidden="true">
          <path
            d="M2.5 12S5.5 6.5 12 6.5 21.5 12 21.5 12 18.5 17.5 12 17.5 2.5 12 2.5 12Z"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
          <circle cx="12" cy="12" r="2.6" stroke="currentColor" stroke-width="1.6" />
        </svg>
        <svg v-else viewBox="0 0 24 24" width="16" height="16" fill="none" aria-hidden="true">
          <path
            d="M3 3l18 18M10.5 10.6a2.6 2.6 0 0 0 3.6 3.6M7.4 7.6C4.9 9.2 2.5 12 2.5 12s3 5.5 9.5 5.5c2 0 4.2-.9 5.7-2.3M12 6.5c6.5 0 9.5 5.5 9.5 5.5a17.3 17.3 0 0 1-2.3 2.7"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </button>
    </div>
    <p v-if="error" :id="errorId" class="form-field__error" role="alert">{{ error }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'

const props = withDefaults(
  defineProps<{
    id: string
    label: string
    type?: string
    autocomplete?: string
    placeholder?: string
    required?: boolean
    error?: string
    /** 密码框：显示/隐藏密码切换按钮 */
    revealable?: boolean
  }>(),
  {
    type: 'text',
    autocomplete: 'off',
    placeholder: '',
    required: false,
    error: '',
    revealable: false,
  },
)

const emit = defineEmits<{ blur: [] }>()

const model = defineModel<string>({ required: true })
const errorId = computed(() => `${props.id}-error`)

const showPassword = ref(false)
const inputType = computed(() =>
  props.type === 'password' && props.revealable ? (showPassword.value ? 'text' : 'password') : props.type,
)
</script>

<style scoped>
.form-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-field__label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--color-foreground);
}

.form-field__required {
  color: var(--color-down);
}

.form-field__control {
  position: relative;
}

.form-field__input {
  width: 100%;
  min-height: 2.6rem;
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface);
  color: var(--color-foreground);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font: inherit;
  transition:
    border-color var(--transition-fast),
    box-shadow var(--transition-fast);
}

.form-field__input::placeholder {
  color: var(--color-muted-foreground);
}

.form-field__input:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: var(--focus-ring);
}

.form-field__input[aria-invalid='true'] {
  border-color: var(--color-down);
  box-shadow: 0 0 0 3px rgba(225, 29, 72, 0.13);
}

.form-field__toggle {
  position: absolute;
  top: 50%;
  right: var(--space-2);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.9rem;
  height: 1.9rem;
  color: var(--color-subtle-foreground);
  background: transparent;
  border: 0;
  border-radius: var(--radius-sm);
  transform: translateY(-50%);
  cursor: pointer;
  transition: color var(--transition-fast);
}

.form-field__toggle:hover {
  color: var(--color-foreground);
}

.form-field__error {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--color-down);
}

@media (max-width: 600px) {
  .form-field__input {
    min-height: 2.75rem;
  }
}
</style>
