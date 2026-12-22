import {
  BorderStyle,
  Document,
  HeadingLevel,
  Packer,
  Paragraph,
  ShadingType,
  Table,
  TableCell,
  TableRow,
  TextRun,
  WidthType,
} from 'docx'

/**
 * 纪要 HTML → DOCX 结构转换。
 *
 * 输入统一是「已经渲染过的 HTML」（Markdown 由 `renderMarkdown` 负责转 HTML），
 * 输出是 docx 的块级元素列表：段落 + 表格。标题层级、列表、引用、代码块、
 * 分隔线与表格都要落到 Word 的真实结构上，否则导出的文件里会剩下 `##`、`|---|`
 * 这类 Markdown 源码符号（历史缺陷：表格被压成一段、单元格之间没有分隔）。
 */

/** 块级元素：段落或表格（Word 正文只接受这两类作为顶层子元素） */
export type DocxBlock = Paragraph | Table

interface InlineStyle {
  bold?: boolean
  italics?: boolean
  strike?: boolean
  code?: boolean
  link?: boolean
}

const HEADING_BY_TAG: Record<string, (typeof HeadingLevel)[keyof typeof HeadingLevel]> = {
  h1: HeadingLevel.HEADING_1,
  h2: HeadingLevel.HEADING_2,
  h3: HeadingLevel.HEADING_3,
  h4: HeadingLevel.HEADING_4,
  h5: HeadingLevel.HEADING_5,
  h6: HeadingLevel.HEADING_6,
}

const LIST_TAGS = new Set(['ul', 'ol'])
const BLOCK_TAGS = new Set([
  ...Object.keys(HEADING_BY_TAG),
  'p',
  'ul',
  'ol',
  'pre',
  'blockquote',
  'table',
  'hr',
  'div',
  'section',
  'article',
  'body',
  'thead',
  'tbody',
  'tfoot',
  'tr',
  'td',
  'th',
])

function tagOf(node: Node): string {
  return node.nodeType === Node.ELEMENT_NODE ? (node as HTMLElement).tagName.toLowerCase() : ''
}

/** 行内节点 → TextRun 列表：加粗/斜体/删除线/行内代码/链接都要落到字符样式上 */
function runsFromInline(node: Node, style: InlineStyle = {}): TextRun[] {
  if (node.nodeType === Node.TEXT_NODE) {
    // HTML 里的换行等价空格，段内换行只由 <br> 产生
    const text = (node.textContent ?? '').replace(/[\r\n]+/g, ' ')
    if (!text) {
      return []
    }
    return [
      new TextRun({
        text,
        bold: style.bold,
        italics: style.italics,
        strike: style.strike,
        font: style.code ? 'Consolas' : undefined,
        color: style.link ? '155EEF' : undefined,
        underline: style.link ? {} : undefined,
      }),
    ]
  }
  if (node.nodeType !== Node.ELEMENT_NODE) {
    return []
  }
  const element = node as HTMLElement
  const tag = element.tagName.toLowerCase()
  if (tag === 'br') {
    return [new TextRun({ break: 1 })]
  }
  const next: InlineStyle = { ...style }
  if (tag === 'strong' || tag === 'b') {
    next.bold = true
  } else if (tag === 'em' || tag === 'i') {
    next.italics = true
  } else if (tag === 'del' || tag === 's' || tag === 'strike') {
    next.strike = true
  } else if (tag === 'code' || tag === 'kbd' || tag === 'samp') {
    next.code = true
  } else if (tag === 'a') {
    next.link = true
  }

  const runs: TextRun[] = []
  for (const child of Array.from(element.childNodes)) {
    runs.push(...runsFromInline(child, next))
  }
  return runs
}

/** 表格单元格里的内容：块级拆成多段，避免把整张表压成一段 */
function cellBlocks(cell: HTMLTableCellElement): Paragraph[] {
  const blocks: Paragraph[] = []
  for (const child of Array.from(cell.childNodes)) {
    if (child.nodeType === Node.ELEMENT_NODE && tagOf(child) === 'p') {
      blocks.push(new Paragraph({ children: runsFromInline(child) }))
      continue
    }
    const runs = runsFromInline(child)
    if (runs.length > 0) {
      blocks.push(new Paragraph({ children: runs }))
    }
  }
  if (blocks.length === 0) {
    blocks.push(new Paragraph({ children: [new TextRun('')] }))
  }
  return blocks
}

/** 表格 → Word 表格：表头行加粗并加底纹，列宽按列数均分 */
function tableBlock(table: HTMLTableElement): Table {
  const rows = Array.from(table.querySelectorAll('tr'))
  const columnCount = rows.reduce((max, row) => Math.max(max, row.cells.length), 1)
  const cellWidth = Math.floor(100 / Math.max(columnCount, 1))
  const bodyRows = rows.map((row) => {
    const cells = Array.from(row.cells)
    const hasHeaderCells = cells.length > 0 && cells.every((cell) => cell.tagName === 'TH')
    const isHeader = row.parentElement?.tagName === 'THEAD' || hasHeaderCells
    return new TableRow({
      tableHeader: isHeader,
      children: Array.from({ length: columnCount }, (_unused, index) => {
        const cell = cells[index]
        const children = cell
          ? cellBlocks(cell)
          : [new Paragraph({ children: [new TextRun('')] })]
        return new TableCell({
          children,
          shading: isHeader
            ? { type: ShadingType.CLEAR, color: 'auto', fill: 'F1F5F9' }
            : undefined,
          width: { size: cellWidth, type: WidthType.PERCENTAGE },
        })
      }),
    })
  })
  return new Table({
    rows: bodyRows,
    width: { size: 100, type: WidthType.PERCENTAGE },
  })
}

/** 有序 / 无序列表：嵌套层级用 numbering level 与缩进表达，逐项成段 */
function listBlocks(list: HTMLElement, level: number, blocks: DocxBlock[]): void {
  const ordered = tagOf(list) === 'ol'
  for (const item of Array.from(list.children)) {
    if (tagOf(item) !== 'li') {
      continue
    }
    const runs: TextRun[] = []
    for (const child of Array.from(item.childNodes)) {
      if (child.nodeType === Node.ELEMENT_NODE && LIST_TAGS.has(tagOf(child))) {
        continue
      }
      runs.push(...runsFromInline(child))
    }
    blocks.push(
      new Paragraph({
        children: runs.length > 0 ? runs : [new TextRun('')],
        ...(ordered
          ? { numbering: { reference: 'minutes-numbered', level } }
          : { bullet: { level } }),
        indent: level > 0 ? { left: 360 + level * 360 } : undefined,
      }),
    )
    for (const nested of Array.from(item.children)) {
      if (LIST_TAGS.has(tagOf(nested))) {
        listBlocks(nested as HTMLElement, level + 1, blocks)
      }
    }
  }
}

function preBlocks(element: HTMLElement): Paragraph[] {
  const lines = (element.textContent ?? '').replace(/\r\n?/g, '\n').split('\n')
  return lines.map(
    (line) =>
      new Paragraph({
        children: [new TextRun({ text: line || ' ', font: 'Consolas', size: 20, color: '334155' })],
        shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'F8FAFC' },
        spacing: { before: 0, after: 0 },
      }),
  )
}

/** 单个块级元素 → 若干 Word 块；容器的子元素递归展开（`.md-table-wrap` 之类） */
function blockFromElement(element: HTMLElement): DocxBlock[] {
  const tag = tagOf(element)

  const heading = HEADING_BY_TAG[tag]
  if (heading) {
    return [new Paragraph({ heading, children: runsFromInline(element) })]
  }
  if (tag === 'p') {
    return [new Paragraph({ children: runsFromInline(element) })]
  }
  if (LIST_TAGS.has(tag)) {
    const blocks: DocxBlock[] = []
    listBlocks(element, 0, blocks)
    return blocks
  }
  if (tag === 'pre') {
    return preBlocks(element)
  }
  if (tag === 'blockquote') {
    return [
      new Paragraph({
        children: runsFromInline(element, { italics: true }),
        indent: { left: 420 },
        border: {
          left: { style: BorderStyle.SINGLE, size: 12, color: 'CBD5E1', space: 8 },
        },
        spacing: { before: 120, after: 120 },
      }),
    ]
  }
  if (tag === 'table') {
    return [tableBlock(element as HTMLTableElement)]
  }
  if (tag === 'hr') {
    return [
      new Paragraph({
        children: [],
        border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: 'E2E8F0', space: 1 } },
      }),
    ]
  }
  if (tag === 'br') {
    return [new Paragraph({ children: [] })]
  }
  // 容器（div / section / body 等）：拆开子节点，块级继续递归，零散文本按段落处理
  const blocks: DocxBlock[] = []
  let loose: Node[] = []
  const flushLoose = (): void => {
    const text = loose.map((node) => node.textContent ?? '').join('')
    if (text.trim()) {
      blocks.push(new Paragraph({ children: loose.flatMap((node) => runsFromInline(node)) }))
    }
    loose = []
  }
  for (const child of Array.from(element.childNodes)) {
    const childTag = tagOf(child)
    if (BLOCK_TAGS.has(childTag) && childTag !== 'td' && childTag !== 'th') {
      flushLoose()
      blocks.push(...blockFromElement(child as HTMLElement))
      continue
    }
    loose.push(child)
  }
  flushLoose()
  return blocks
}

/**
 * 把一段 HTML（通常来自 `renderMarkdown`）转成 docx 的正文块。
 * 空输入返回一个空段落，保证 Document 至少有一个子元素。
 */
export function htmlToDocxBlocks(html: string): DocxBlock[] {
  const parser = new DOMParser()
  const doc = parser.parseFromString(html || '<p></p>', 'text/html')
  const blocks: DocxBlock[] = []
  for (const node of Array.from(doc.body.childNodes)) {
    if (node.nodeType === Node.ELEMENT_NODE) {
      blocks.push(...blockFromElement(node as HTMLElement))
      continue
    }
    if (node.nodeType === Node.TEXT_NODE) {
      const text = node.textContent ?? ''
      if (text.trim()) {
        blocks.push(new Paragraph({ children: [new TextRun(text.trim())] }))
      }
    }
  }
  return blocks.length > 0 ? blocks : [new Paragraph({ children: [new TextRun('')] })]
}

export async function buildMinutesDocxBlob(title: string, contentHtml: string): Promise<Blob> {
  const document = new Document({
    numbering: {
      config: [
        {
          reference: 'minutes-numbered',
          levels: [
            { level: 0, format: 'decimal', text: '%1.', alignment: 'left' },
            { level: 1, format: 'lowerLetter', text: '%2)', alignment: 'left' },
            { level: 2, format: 'lowerRoman', text: '%3.', alignment: 'left' },
          ],
        },
      ],
    },
    sections: [
      {
        children: [
          new Paragraph({
            heading: HeadingLevel.TITLE,
            children: [new TextRun(title)],
            spacing: { after: 240 },
          }),
          ...htmlToDocxBlocks(contentHtml),
        ],
      },
    ],
  })
  return Packer.toBlob(document)
}

export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}
