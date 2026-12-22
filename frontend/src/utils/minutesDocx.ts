import {
  AlignmentType,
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
 * 输出是 docx 的块级元素列表：段落 + 表格。
 *
 * 排版口径与网页预览同源：颜色/字号照搬 `assets/main.css` 的设计 token，以及
 * `RichTextEditor`（document 变体，16px / 1.8 行高）与 `MarkdownView`（表格 13px、
 * 代码块深底浅字）的口径。否则 Word 会用内置 Heading 样式把标题渲染成主题蓝，
 * 正文回退到 Calibri/宋体，预览与下载就是两套观感。
 *
 * Word 的标题结构（大纲/导航窗格）依赖内置 Heading 样式，所以样式本身保留，
 * 只用 `styles.default.heading*` 覆盖字体/字号/颜色，而不是把标题降级成普通段落。
 */

/** 块级元素：段落或表格（Word 正文只接受这两类作为顶层子元素） */
export type DocxBlock = Paragraph | Table

/** 与 Web 端设计 token 对齐（`assets/main.css` L5–L28） */
const INK = '14202F' // --color-foreground
const MUTED = '5B6A80' // --color-muted-foreground
const PRIMARY = '155EEF' // --color-primary
const ACCENT = '0F4BD1' // --color-primary-strong
const LINE = 'E7EBF1' // --color-border
const HEAD_FILL = 'F2F5F9' // --color-surface-muted
const CODE_BG = '0F172A' // MarkdownView .md-pre 背景
const CODE_FG = 'E2E8F0' // MarkdownView .md-pre 文字

/** --font-sans：正文（Inter / system-ui / Segoe UI / 微软雅黑） */
const SANS = { ascii: 'Segoe UI', hAnsi: 'Segoe UI', eastAsia: '微软雅黑', cs: 'Segoe UI' }
/** --font-serif-doc：h1/h2 与引用用的系统宋体栈，承载「文件感」 */
const SERIF = {
  ascii: 'Times New Roman',
  hAnsi: 'Times New Roman',
  eastAsia: '宋体',
  cs: 'Times New Roman',
}
/** --font-mono：代码 */
const MONO = { ascii: 'Consolas', hAnsi: 'Consolas', eastAsia: '微软雅黑', cs: 'Consolas' }

/** px → docx 的 half-point（1px = 0.75pt，1pt = 2 half-point） */
const size = (px: number): number => Math.round(px * 0.75 * 2)

/** 行高倍数 → docx 的 line（240 = 单倍行距） */
const line = (ratio: number): number => Math.round(240 * ratio)

const BODY_PX = 16 // RichTextEditor document 变体：font-size 1rem
const TABLE_PX = 13 // 表格字号（MarkdownView .md-table / 编辑器表格）
const CODE_PX = 13 // MarkdownView .md-pre code

interface InlineStyle {
  bold?: boolean
  italics?: boolean
  strike?: boolean
  code?: boolean
  link?: boolean
  size?: number
  color?: string
  font?: typeof SANS
}

const HEADING_BY_TAG: Record<string, (typeof HeadingLevel)[keyof typeof HeadingLevel]> = {
  h1: HeadingLevel.HEADING_1,
  h2: HeadingLevel.HEADING_2,
  h3: HeadingLevel.HEADING_3,
  h4: HeadingLevel.HEADING_4,
  h5: HeadingLevel.HEADING_5,
  h6: HeadingLevel.HEADING_6,
}

/** h1/h2 用宋体栈、h3 起回到正文字体，与预览的字体分工一致 */
const HEADING_RUN: Record<string, InlineStyle> = {
  h1: { bold: true, size: size(20), color: INK, font: SERIF },
  h2: { bold: true, size: size(17), color: INK, font: SERIF },
  h3: { bold: true, size: size(15), color: INK, font: SANS },
  h4: { bold: true, size: size(14), color: INK, font: SANS },
  h5: { bold: true, size: size(14), color: INK, font: SANS },
  h6: { bold: true, size: size(14), color: INK, font: SANS },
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
        size: style.size,
        color: style.color,
        font: style.code ? MONO : style.font,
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
    next.color = ACCENT
  }

  const runs: TextRun[] = []
  for (const child of Array.from(element.childNodes)) {
    runs.push(...runsFromInline(child, next))
  }
  return runs
}

/** 表格单元格里的内容：块级拆成多段，避免把整张表压成一段 */
function cellBlocks(cell: HTMLTableCellElement | undefined, style: InlineStyle): Paragraph[] {
  const paragraphOf = (runs: TextRun[]): Paragraph =>
    new Paragraph({
      children: runs.length > 0 ? runs : [new TextRun({ text: '', ...style })],
      spacing: { before: 0, after: 0, line: line(1.45) },
    })

  if (!cell) {
    return [paragraphOf([])]
  }

  const blocks: Paragraph[] = []
  for (const child of Array.from(cell.childNodes)) {
    blocks.push(paragraphOf(runsFromInline(child, style)))
  }
  return blocks.length > 0 ? blocks : [paragraphOf([])]
}

/** 表格 → Word 表格：表头行加粗加底纹、列宽均分、细边框与预览一致 */
function tableBlock(table: HTMLTableElement): Table {
  const rows = Array.from(table.querySelectorAll('tr'))
  const columnCount = rows.reduce((max, row) => Math.max(max, row.cells.length), 1)
  const cellWidth = Math.floor(100 / Math.max(columnCount, 1))
  const bodyRows = rows.map((row) => {
    const cells = Array.from(row.cells)
    const hasHeaderCells = cells.length > 0 && cells.every((cell) => cell.tagName === 'TH')
    const isHeader = row.parentElement?.tagName === 'THEAD' || hasHeaderCells
    const cellStyle: InlineStyle = isHeader
      ? { size: size(TABLE_PX), color: MUTED, bold: true }
      : { size: size(TABLE_PX), color: INK }
    return new TableRow({
      tableHeader: isHeader,
      children: Array.from({ length: columnCount }, (_unused, index) =>
        new TableCell({
          children: cellBlocks(cells[index], cellStyle),
          margins: { top: 60, bottom: 60, left: 90, right: 90 },
          shading: isHeader
            ? { type: ShadingType.CLEAR, color: 'auto', fill: HEAD_FILL }
            : undefined,
          width: { size: cellWidth, type: WidthType.PERCENTAGE },
        }),
      ),
    })
  })
  return new Table({
    rows: bodyRows,
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: LINE },
      bottom: { style: BorderStyle.SINGLE, size: 4, color: LINE },
      left: { style: BorderStyle.SINGLE, size: 4, color: LINE },
      right: { style: BorderStyle.SINGLE, size: 4, color: LINE },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 4, color: LINE },
      insideVertical: { style: BorderStyle.SINGLE, size: 4, color: LINE },
    },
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
      runs.push(...runsFromInline(child, { size: size(BODY_PX), color: INK }))
    }
    blocks.push(
      new Paragraph({
        children: runs.length > 0 ? runs : [new TextRun({ text: '' })],
        ...(ordered
          ? { numbering: { reference: 'minutes-numbered', level } }
          : { bullet: { level } }),
        indent: level > 0 ? { left: 420 + level * 360 } : undefined,
        spacing: { before: 0, after: 60, line: line(1.75) },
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
    (text) =>
      new Paragraph({
        children: [
          new TextRun({ text: text || ' ', font: MONO, size: size(CODE_PX), color: CODE_FG }),
        ],
        shading: { type: ShadingType.CLEAR, color: 'auto', fill: CODE_BG },
        indent: { left: 120, right: 120 },
        spacing: { before: 0, after: 0, line: line(1.6) },
      }),
  )
}

/** 单个块级元素 → 若干 Word 块；容器的子元素递归展开（`.md-table-wrap` 之类） */
function blockFromElement(element: HTMLElement): DocxBlock[] {
  const tag = tagOf(element)

  const heading = HEADING_BY_TAG[tag]
  if (heading) {
    // 字体/字号/颜色由 styles.default.heading* 统一定义，这里不重复设置
    return [new Paragraph({ heading, children: runsFromInline(element) })]
  }
  if (tag === 'p') {
    return [
      new Paragraph({
        children: runsFromInline(element, { size: size(BODY_PX), color: INK }),
        spacing: { before: 0, after: 120, line: line(1.8) },
      }),
    ]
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
        children: runsFromInline(element, { size: size(BODY_PX), color: INK, font: SERIF }),
        indent: { left: 420 },
        border: {
          left: { style: BorderStyle.SINGLE, size: 18, color: PRIMARY, space: 8 },
        },
        spacing: { before: 160, after: 160, line: line(1.75) },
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
        border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: LINE, space: 1 } },
        spacing: { before: 120, after: 120 },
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
      blocks.push(
        new Paragraph({
          children: loose.flatMap((node) =>
            runsFromInline(node, { size: size(BODY_PX), color: INK }),
          ),
          spacing: { before: 0, after: 120, line: line(1.8) },
        }),
      )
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
        blocks.push(
          new Paragraph({
            children: [new TextRun({ text: text.trim(), size: size(BODY_PX), color: INK })],
            spacing: { before: 0, after: 120, line: line(1.8) },
          }),
        )
      }
    }
  }
  return blocks.length > 0 ? blocks : [new Paragraph({ children: [new TextRun({ text: '' })] })]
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
    styles: {
      default: {
        // 正文：SANS + 近黑，行高 1.8、段后 6pt（与 document 变体一致）
        document: {
          run: { font: SANS, size: size(BODY_PX), color: INK },
          paragraph: { spacing: { before: 0, after: 120, line: line(1.8) } },
        },
        // 标题：覆盖 Word 内置的主题蓝样式，改成宋体近黑（与预览同色系）
        title: {
          run: { font: SERIF, size: size(18), bold: true, color: INK },
          paragraph: { alignment: AlignmentType.CENTER, spacing: { after: 240 } },
        },
        heading1: {
          run: HEADING_RUN.h1,
          paragraph: { spacing: { before: 260, after: 120 } },
        },
        heading2: {
          run: HEADING_RUN.h2,
          paragraph: {
            spacing: { before: 240, after: 100 },
            border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: LINE, space: 4 } },
          },
        },
        heading3: { run: HEADING_RUN.h3, paragraph: { spacing: { before: 200, after: 80 } } },
        heading4: { run: HEADING_RUN.h4, paragraph: { spacing: { before: 180, after: 60 } } },
        heading5: { run: HEADING_RUN.h5, paragraph: { spacing: { before: 160, after: 60 } } },
        heading6: { run: HEADING_RUN.h6, paragraph: { spacing: { before: 160, after: 60 } } },
      },
    },
    sections: [
      {
        children: [
          new Paragraph({
            heading: HeadingLevel.TITLE,
            children: [new TextRun(title)],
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
