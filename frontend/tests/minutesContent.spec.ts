import { describe, expect, it } from 'vitest'

import {
  looksLikeHtml,
  minutesFromEditorHtml,
  minutesToEditorHtml,
  minutesToMarkdown,
} from '@/utils/minutesContent'

const MARKDOWN = [
  '## 会议信息',
  '',
  '- 主题：季度评审',
  '',
  '## 待办',
  '',
  '| 任务 | 负责人 |',
  '| --- | --- |',
  '| 核对数据 | 李四 |',
].join('\n')

describe('minutesContent', () => {
  it('detects html bodies', () => {
    expect(looksLikeHtml('<h2>会议信息</h2>')).toBe(true)
    expect(looksLikeHtml('## 会议信息')).toBe(false)
    expect(looksLikeHtml('< 8 万的方案')).toBe(false)
  })

  it('renders markdown into editor html and keeps table structure', () => {
    const html = minutesToEditorHtml(MARKDOWN)

    expect(html).toContain('<h2>会议信息</h2>')
    expect(html).toContain('<table')
    expect(html).not.toContain('##')
  })

  it('passes legacy html through unchanged', () => {
    const html = '<h2>会议信息</h2><p>正文</p>'
    expect(minutesToEditorHtml(html)).toBe(html)
  })

  it('turns editor html back into markdown', () => {
    const content = minutesFromEditorHtml(
      '<h2>会议信息</h2><ul><li>主题：季度评审</li></ul>' +
        '<table><thead><tr><th>任务</th><th>负责人</th></tr></thead>' +
        '<tbody><tr><td>核对数据</td><td>李四</td></tr></tbody></table>',
    )

    expect(content).toContain('## 会议信息')
    expect(content).toContain('- 主题：季度评审')
    expect(content).toContain('| 任务 | 负责人 |')
    expect(content.endsWith('\n')).toBe(false)
  })

  it('keeps an empty editor as empty content', () => {
    expect(minutesToEditorHtml('')).toBe('<p></p>')
    expect(minutesFromEditorHtml('<p></p>')).toBe('')
  })

  it('round-trips markdown through the editor without losing structure', () => {
    const content = minutesFromEditorHtml(minutesToEditorHtml(MARKDOWN))

    expect(content).toBe(MARKDOWN)
  })

  it('normalises legacy html when exporting to markdown', () => {
    expect(minutesToMarkdown('<h2>会议信息</h2><p>正文</p>')).toBe('## 会议信息\n\n正文\n')
    expect(minutesToMarkdown(MARKDOWN)).toBe(`${MARKDOWN}\n`)
    expect(minutesToMarkdown('')).toBe('')
  })
})
