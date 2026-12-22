import { describe, expect, it } from 'vitest'

import { formatDate, formatDateTime, fromDatetimeLocal, toDatetimeLocal } from '@/utils/datetime'
import { formatRelativeDate, formatRelativeDateTime } from '@/utils/datetime'

/** 造一个本地日期字符串（YYYY-MM-DD），days 相对今天 */
function localDate(days: number): string {
  const date = new Date()
  date.setDate(date.getDate() + days)
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

describe('formatDateTime', () => {
  it('formats a valid ISO timestamp to minute precision', () => {
    expect(formatDateTime('2026-10-01T09:00:00+08:00')).toMatch(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/)
  })

  it('includes seconds when requested', () => {
    expect(formatDateTime('2026-10-01T09:00:30+08:00', { withSeconds: true })).toMatch(
      /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/,
    )
  })

  it('returns the placeholder for empty values', () => {
    expect(formatDateTime(null)).toBe('—')
    expect(formatDateTime(undefined)).toBe('—')
    expect(formatDateTime('')).toBe('—')
  })

  it('returns the placeholder for invalid values', () => {
    expect(formatDateTime('not-a-date')).toBe('—')
  })

  it('uses a custom placeholder', () => {
    expect(formatDateTime(null, { placeholder: '暂无' })).toBe('暂无')
  })
})

describe('formatDate', () => {
  it('keeps the calendar day of a date-only value', () => {
    expect(formatDate('2026-10-05')).toBe('2026-10-05')
  })

  it('extracts the date part of a timestamp string', () => {
    expect(formatDate('2026-10-05T14:30:00+08:00')).toBe('2026-10-05')
  })

  it('returns the placeholder for empty and invalid values', () => {
    expect(formatDate(null)).toBe('—')
    expect(formatDate('bad')).toBe('—')
  })
})

describe('formatRelativeDate', () => {
  it('says 今天 / 明天 / 昨天 for nearby days', () => {
    expect(formatRelativeDate(localDate(0))).toBe('今天')
    expect(formatRelativeDate(localDate(1))).toBe('明天')
    expect(formatRelativeDate(localDate(-1))).toBe('昨天')
  })

  it('falls back to month-day for this year and adds the year otherwise', () => {
    // 用 +2 天而不是 +10 天：跨年时（如 12 月下旬）日期会落到下一年，断言会变成假失败
    expect(formatRelativeDate(localDate(2))).toMatch(/^\d{1,2}月\d{1,2}日$/)
    expect(formatRelativeDate('2019-03-08')).toBe('2019年3月8日')
  })

  it('returns the placeholder for empty and invalid values', () => {
    expect(formatRelativeDate(null)).toBe('—')
    expect(formatRelativeDate('', { placeholder: '未安排' })).toBe('未安排')
    expect(formatRelativeDate('bad')).toBe('—')
  })
})

describe('formatRelativeDateTime', () => {
  it('joins the relative day with the clock time', () => {
    expect(formatRelativeDateTime(`${localDate(0)}T09:30:00`)).toMatch(/^今天 \d{2}:\d{2}$/)
  })

  it('returns the placeholder for empty and invalid values', () => {
    expect(formatRelativeDateTime(null)).toBe('—')
    expect(formatRelativeDateTime('bad')).toBe('—')
  })
})

describe('datetime-local helpers', () => {
  it('round-trips an ISO timestamp through a local input value', () => {
    const iso = '2026-10-02T14:00:00+08:00'
    const local = toDatetimeLocal(iso)
    expect(local).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/)
    expect(fromDatetimeLocal(local)).toBe(new Date(iso).toISOString())
  })

  it('returns empty and undefined for missing values', () => {
    expect(toDatetimeLocal(null)).toBe('')
    expect(fromDatetimeLocal('')).toBeUndefined()
  })
})
