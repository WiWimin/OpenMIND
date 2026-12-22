/**
 * 纪要正文的格式口径（唯一约定：服务端存 Markdown）。
 *
 * 历史缺陷：后端按 Markdown 生成纪要（`## 小节`、`| 表头 |`），而右侧抽屉把正文直接
 * 塞进富文本编辑器（只认 HTML，非 HTML 一律转义成段落），于是编辑区显示的是
 * `## 会议信息`、`| 任务 | 负责人 |` 这样的源码；编辑一次保存后正文又变成 HTML 写回，
 * 聊天区 `MarkdownView` 再把 HTML 当文本转义输出。同一字段混存两种格式，
 * 导出 DOCX 时自然也是源码符号。
 *
 * 这里把「读写编辑器」和「导出/落盘」都收敛到同一对转换函数上：
 * - 进编辑器：Markdown → HTML（历史 HTML 数据原样透传）；
 * - 出编辑器：HTML → Markdown（统一回 Markdown 存储）；
 * - 导出/同步：Markdown → Markdown（历史 HTML 先规范化）。
 */
import { htmlToMarkdown, markdownToHtml } from '@/utils/minutesMarkdown'

/** 判断一段正文是不是 HTML（历史数据或旧版前端写回的富文本） */
export function looksLikeHtml(content: string): boolean {
  const trimmed = content.trim()
  if (!trimmed.startsWith('<')) {
    return false
  }
  return /<\/?[a-z][\w-]*(\s[^<>]*)?\/?>/i.test(trimmed)
}

/** 纪要正文 → 编辑器 HTML；空内容给一个空段落，避免编辑器空文档 */
export function minutesToEditorHtml(content: string): string {
  if (!content.trim()) {
    return '<p></p>'
  }
  return looksLikeHtml(content) ? content : markdownToHtml(content)
}

/** 编辑器 HTML → 纪要正文（Markdown，统一存储口径）；去掉尾部空行 */
export function minutesFromEditorHtml(html: string): string {
  if (!html.trim()) {
    return ''
  }
  return htmlToMarkdown(html).replace(/\s+$/, '')
}

/** 纪要正文 → 可写入本地 .md 的 Markdown（单行结尾、空内容返回空串） */
export function minutesToMarkdown(content: string): string {
  const trimmed = content.trim()
  if (!trimmed) {
    return ''
  }
  const markdown = looksLikeHtml(trimmed) ? htmlToMarkdown(trimmed) : trimmed
  return markdown ? `${markdown.replace(/\n+$/, '')}\n` : ''
}
