import { ref, type Ref } from 'vue'

export type ToastTone = 'success' | 'error'

/** 提示条上的可选操作（如「撤销」）；点击后执行 run 并关闭该条提示 */
export interface ToastAction {
  label: string
  run: () => void
}

export interface Toast {
  id: number
  message: string
  tone: ToastTone
  action?: ToastAction
}

export interface ToastOptions {
  action?: ToastAction
  /** 覆盖默认停留时长；带操作时通常给更长的时间便于用户反应 */
  durationMs?: number
}

export interface ToastApi {
  toasts: Ref<Toast[]>
  success: (message: string, options?: ToastOptions) => void
  error: (message: string, options?: ToastOptions) => void
  dismiss: (id: number) => void
}

const DEFAULT_DURATION_MS = 3200
/** 带可撤销操作的提示给更长的反应窗口 */
const ACTION_DURATION_MS = 6000

const toasts = ref<Toast[]>([])
let nextId = 1

function dismiss(id: number): void {
  toasts.value = toasts.value.filter((toast) => toast.id !== id)
}

function push(message: string, tone: ToastTone, options: ToastOptions = {}): void {
  const text = message.trim()
  if (!text) {
    return
  }
  const id = nextId
  nextId += 1
  const toast: Toast = { id, message: text, tone }
  if (options.action) {
    toast.action = options.action
  }
  toasts.value = [...toasts.value, toast]
  const duration = options.durationMs ?? (options.action ? ACTION_DURATION_MS : DEFAULT_DURATION_MS)
  setTimeout(() => dismiss(id), duration)
}

const api: ToastApi = {
  toasts,
  success: (message: string, options?: ToastOptions) => push(message, 'success', options),
  error: (message: string, options?: ToastOptions) => push(message, 'error', options),
  dismiss,
}

export function useToast(): ToastApi {
  return api
}
