/**
 * 写入本地目录的内容哈希：文本按规范化后的字符串算，二进制按字节算。
 *
 * 与远端快照（`runSync.buildRemoteSnapshot`）必须同口径，
 * 否则「刚写下去」的副本会被下一轮对账判成「本地已修改」或「内容不同」。
 */

import { isTextPath, normalizeText } from '@/services/localSync/normalize'
import { hashFile, hashText } from '@/utils/localFileSystem'

/** 本地文件（已存在）的哈希 */
export async function hashLocalFile(file: File, relPath: string): Promise<string | null> {
  if (!isTextPath(relPath)) {
    return hashFile(file)
  }
  try {
    return await hashText(normalizeText(await file.text()))
  } catch {
    return hashFile(file)
  }
}

/** 即将写入的内容的哈希（写盘前先算出，用于建立同步基线） */
export async function hashLocalContent(
  content: Blob | string,
  relPath: string,
): Promise<string | null> {
  if (typeof content === 'string') {
    return hashText(isTextPath(relPath) ? normalizeText(content) : content)
  }
  const name = relPath.split('/').pop() || 'blob'
  const file = content instanceof File ? content : new File([content], name)
  return hashLocalFile(file, relPath)
}
