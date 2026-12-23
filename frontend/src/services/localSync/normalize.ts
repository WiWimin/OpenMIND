/**
 * 文本内容的规范化与文本类型判定（同步判重的统一口径）。
 *
 * 背景（数据噪音治理）：
 * - 同一份内容如果在磁盘上被 Windows 工具改成 CRLF、或带 BOM，按字节算哈希就会变，
 *   于是「用户根本没改」也会被判成「本地已修改」并弹回写确认；
 * - 派生文本（纪要/记录/行动项/问题）在服务端是字符串、在磁盘上是字节，
 *   只有两端走同一个规范化函数，哈希才可比。
 *
 * 约定：文本一律去 BOM、CRLF/CR 归一成 LF、去掉行尾空白与多余空行，
 * 非空内容以单个换行结尾；空内容保持空串。
 */

const TEXT_EXTENSIONS = new Set([
  'md',
  'markdown',
  'txt',
  'json',
  'csv',
  'tsv',
  'html',
  'htm',
  'log',
  'xml',
  'yml',
  'yaml',
])

/** 该相对路径是否按文本处理（决定用文本哈希还是字节哈希） */
export function isTextPath(relPath: string): boolean {
  const name = relPath.split('/').pop() ?? relPath
  const ext = (name.split('.').pop() ?? '').toLowerCase()
  return TEXT_EXTENSIONS.has(ext)
}

/** 文本规范化：去 BOM、CRLF→LF、去行尾空白、统一结尾换行 */
export function normalizeText(text: string): string {
  const withoutBom = text.replace(/^\uFEFF/, '')
  const unified = withoutBom.replace(/\r\n?/g, '\n')
  const trimmed = unified
    .split('\n')
    .map((line) => line.replace(/[ \t]+$/, ''))
    .join('\n')
    .replace(/\n+$/, '')
  return trimmed ? `${trimmed}\n` : ''
}
