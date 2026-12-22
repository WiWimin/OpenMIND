import { describe, expect, it } from 'vitest'

import { renderMarkdown } from '@/utils/markdown'
import { buildMinutesDocxBlob, htmlToDocxBlocks } from '@/utils/minutesDocx'

function blocksOf(html: string) {
  return htmlToDocxBlocks(html)
}

describe('minutesDocx', () => {
  it('converts plain paragraphs', () => {
    expect(blocksOf('<p>第一段</p><p>第二段</p>')).toHaveLength(2)
  })

  it('converts headings and lists', () => {
    const blocks = blocksOf(
      '<h1>标题</h1><h2>小节</h2><ul><li>要点一</li></ul><ol><li>步骤一</li></ol>',
    )
    expect(blocks.length).toBeGreaterThanOrEqual(4)
  })

  it('handles empty content without throwing', () => {
    expect(blocksOf('')).toHaveLength(1)
  })

  it('builds a docx blob', async () => {
    const blob = await buildMinutesDocxBlob('会议纪要', '<p>内容</p><ul><li>要点</li></ul>')
    expect(blob).toBeInstanceOf(Blob)
    expect(blob.size).toBeGreaterThan(0)
  })

  it('keeps markdown tables as real Word tables', () => {
    const html = renderMarkdown(
      ['## 待办', '', '| 任务 | 负责人 |', '| --- | --- |', '| 核对数据 | 李四 |'].join('\n'),
    )
    const table = blocksOf(html).find((block) => block.constructor.name === 'Table')

    expect(table).toBeTruthy()
    const xml = JSON.stringify(table)
    expect(xml).toContain('核对数据')
    expect(xml).toContain('负责人')
    // 表头行标记：Word 里跨页时会重复表头
    expect(xml).toContain('tblHeader')
  })

  it('uses the same ink colour and body size as the web preview', () => {
    const text = JSON.stringify(blocksOf('<p>正文段落</p><ul><li>要点</li></ul>'))

    // --color-foreground，正文 16px → 12pt（w:sz 以 half-point 计 24）
    expect(text).toContain('14202F')
    expect(text).toContain('"val":24')
    // 表格字号对齐 13px → 10pt（half-point 20）
    expect(JSON.stringify(blocksOf('<table><tr><td>甲</td></tr></table>'))).toContain('"val":20')
  })

  it('does not leave markdown source symbols in the document', () => {
    const markdown = [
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
    const text = JSON.stringify(blocksOf(renderMarkdown(markdown)))

    expect(text).not.toContain('##')
    expect(text).not.toContain('| --- |')
    expect(text).toContain('季度评审')
  })

  it('keeps nested lists, quotes, code blocks and rules in structure', () => {
    const text = JSON.stringify(
      blocksOf(
        [
          '<ul><li>一层<ul><li>二层</li></ul></li></ul>',
          '<blockquote>备注内容</blockquote>',
          '<pre class="md-pre"><code class="language-text">const a = 1</code></pre>',
          '<hr />',
          '<p>段落含 <code>行内代码</code> 与 <a href="https://example.com">链接</a></p>',
        ].join(''),
      ),
    )

    expect(text).toContain('二层')
    expect(text).toContain('备注内容')
    expect(text).toContain('const a = 1')
    expect(text).toContain('行内代码')
    // 分隔线落到段落下边框上
    expect(text).toContain('w:bottom')
  })
})
