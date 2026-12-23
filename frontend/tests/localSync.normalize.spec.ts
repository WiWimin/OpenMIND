import { describe, expect, it } from 'vitest'

import { isTextPath, normalizeText } from '@/services/localSync/normalize'

describe('normalizeText：文本判重口径', () => {
  it('CRLF 与 LF 归一', () => {
    expect(normalizeText('甲\r\n乙\r\n')).toBe('甲\n乙\n')
    expect(normalizeText('甲\n乙')).toBe('甲\n乙\n')
  })

  it('去 BOM 与行尾空白', () => {
    expect(normalizeText('\uFEFF甲  \n乙\t\n')).toBe('甲\n乙\n')
  })

  it('去掉多余结尾空行，空内容保持空串', () => {
    expect(normalizeText('甲\n\n\n')).toBe('甲\n')
    expect(normalizeText('  \n\n')).toBe('')
    expect(normalizeText('')).toBe('')
  })

  it('规范化是幂等的', () => {
    const once = normalizeText('甲\r\n乙  \n\n')
    expect(normalizeText(once)).toBe(once)
  })
})

describe('isTextPath', () => {
  it('按扩展名判定文本类型', () => {
    expect(isTextPath('纪要/会议纪要_周会.md')).toBe(true)
    expect(isTextPath('记录/会议记录_x.txt')).toBe(true)
    expect(isTextPath('.openmind/manifest.json')).toBe(true)
    expect(isTextPath('资料/方案.pdf')).toBe(false)
    expect(isTextPath('音频/录音.mp3')).toBe(false)
    expect(isTextPath('README')).toBe(false)
  })
})
