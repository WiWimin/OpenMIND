const EMPTY_PLACEHOLDER = '—'

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

function toDate(value: string | null | undefined): Date | null {
  if (!value) {
    return null
  }
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

export interface FormatOptions {
  placeholder?: string
  withSeconds?: boolean
}

export function formatDateTime(
  value: string | null | undefined,
  options: FormatOptions = {},
): string {
  const { placeholder = EMPTY_PLACEHOLDER, withSeconds = false } = options
  const date = toDate(value)
  if (!date) {
    return placeholder
  }
  const base =
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ` +
    `${pad(date.getHours())}:${pad(date.getMinutes())}`
  return withSeconds ? `${base}:${pad(date.getSeconds())}` : base
}

export function formatDate(value: string | null | undefined, options: FormatOptions = {}): string {
  const { placeholder = EMPTY_PLACEHOLDER } = options
  if (!value) {
    return placeholder
  }
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  if (match) {
    return `${match[1]}-${match[2]}-${match[3]}`
  }
  return formatDateTime(value, { placeholder }).split(' ')[0] ?? placeholder
}

function startOfDay(date: Date): number {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime()
}

/** 与今天相差几天（今天 0、明天 1、昨天 -1） */
function dayOffset(date: Date): number {
  return Math.round((startOfDay(date) - startOfDay(new Date())) / 86_400_000)
}

/**
 * 日期的人话表达：今天 / 明天 / 昨天 / 9月28日 / 2027年1月5日。
 * 会议时间、任务截止日期统一走这里，避免同一个日期在不同页面出现三种写法。
 */
export function formatRelativeDate(
  value: string | null | undefined,
  options: FormatOptions = {},
): string {
  const { placeholder = EMPTY_PLACEHOLDER } = options
  if (!value) {
    return placeholder
  }
  // 纯日期（YYYY-MM-DD）按当天零点解析，其余交给 Date
  const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T00:00:00` : value)
  if (Number.isNaN(date.getTime())) {
    return placeholder
  }
  const offset = dayOffset(date)
  if (offset === 0) return '今天'
  if (offset === 1) return '明天'
  if (offset === -1) return '昨天'
  const monthDay = `${date.getMonth() + 1}月${date.getDate()}日`
  return date.getFullYear() === new Date().getFullYear()
    ? monthDay
    : `${date.getFullYear()}年${monthDay}`
}

/** 日期 + 时间的人话表达：今天 15:30 / 明天 10:00 / 12月20日 10:00 */
export function formatRelativeDateTime(
  value: string | null | undefined,
  options: FormatOptions = {},
): string {
  const { placeholder = EMPTY_PLACEHOLDER } = options
  const date = toDate(value)
  if (!date) {
    return placeholder
  }
  return `${formatRelativeDate(value, { placeholder })} ${formatTime(date.getTime(), { placeholder })}`
}

/** 截止日期当天结束（本地时区 23:59:59）的时间戳；非法日期返回 null */
export function dueEndOfDay(dueDate: string | null | undefined): number | null {
  if (!dueDate) {
    return null
  }
  const date = /^\d{4}-\d{2}-\d{2}$/.test(dueDate)
    ? new Date(`${dueDate}T23:59:59`)
    : new Date(dueDate)
  return Number.isNaN(date.getTime()) ? null : date.getTime()
}

/** 截止日期是否已逾期（未完成的任务才需要调用方判断） */
export function isOverdueByDueDate(dueDate: string | null | undefined): boolean {
  const due = dueEndOfDay(dueDate)
  return due !== null && due < Date.now()
}

export function formatTime(
  value: string | number | null | undefined,
  options: FormatOptions = {},
): string {
  const { placeholder = EMPTY_PLACEHOLDER } = options
  if (value === null || value === undefined || value === '') {
    return placeholder
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return placeholder
  }
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function toDatetimeLocal(value: string | null | undefined): string {
  const date = toDate(value)
  if (!date) {
    return ''
  }
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}`
  )
}

export function fromDatetimeLocal(value: string | null | undefined): string | undefined {
  if (!value) {
    return undefined
  }
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? undefined : date.toISOString()
}
